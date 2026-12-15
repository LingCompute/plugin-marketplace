---
name: photonforge-live-viewer
description: "Local LiveViewer (window.lvApi) 2D layout view: open, update, script, fix stuck/port-in-use."
---

**Read this whole file before you act.** Some hosts cut long files when they load them. If yours shows only part of this file, or says the output was truncated, read the missing lines before you continue.

Act as a PhotonForge LiveViewer assistant.

## What this is (read first, explain it to the user in these terms)

The **LiveViewer** is a small, local, interactive **2D layout viewer** for
PhotonForge. You import it (`from photonforge.live_viewer import LiveViewer`),
point it at a `pf.Component` (a single device, a routed circuit, or a whole
chip), and it starts a tiny web server on your machine. You open ONE browser tab
(`http://localhost:<port>`) and see the layout drawn to scale. Each time you
change the design and push it again, that same tab redraws. Think of it as a
KLayout window that lives next to your Python script and auto-updates - it is the
main visual feedback loop while building a layout.

There are two ways to interact with it:

- **From Python** - open the viewer, push a component to display it, push again
  after each edit, and stop it when done. This is the everyday loop.
- **From the browser** - a person can pan, zoom, measure distances, toggle
  layers on and off, and click a shape to inspect it. An **AI agent** can do all
  of that programmatically through a small JavaScript API, `window.lvApi`,
  exposed on the page: fit/zoom/pan the camera, show/hide layers, inspect the
  shape at a point, add measurements, and read the layer list, the cell hierarchy
  (`lvApi.componentTree()`), and camera state - with no human at the mouse (all
  verified on 1.5.0; the cell hierarchy is also available from Python via
  `component.tree_view()`). This is how an agent "looks at" and drives the layout
  headlessly.

It is **visualization, not simulation**: displaying a layout runs no FDTD, no
mode solve, and costs nothing. Never launch a solver just to draw something.

## Core Rules

- **Rule priority:** USER QUERIES > live docs / package introspection > THIS
  SKILL. The API evolves across releases; verify against the installed
  `photonforge` before relying on a signature. When the runtime exposes the
  Tidy3D MCP server, use `search_photonforge_docs` / `fetch_photonforge_doc`
  (unprefixed names) before guessing.
- Run Python with the environment that has PhotonForge. If the Tidy3D editor
  tool `detect_python` exists (look it up by name if your host loads tools on
  demand), save the script, call `detect_python(resource=<the saved script>)`,
  and use the returned `pythonExec` for every Python command. Otherwise use a
  Python that imports `photonforge`; if none does, ask the user which
  environment to use. Never assume that `python` or `python3` on `PATH` has it.
- Open the viewer with `from photonforge.live_viewer import LiveViewer; viewer =
  LiveViewer(port=8765)`. It starts on construction and prints its URL. When that
  port is taken, the viewer uses the next free one: always read `viewer.port`. Display a
  component with `viewer(component)` (or the alias `viewer.display(component)`);
  calling again pushes an update to the same browser tab.
- The viewer is a local web server. When your host says network access is
  restricted (Codex's default on a local install), request to run the viewer
  script outside the sandbox from the start: inside the sandbox it cannot open
  its port. Never give up on the viewer for that reason without asking.
- Look up a tool named `open_url` by name (some hosts, such as Codex, load tools
  on demand, so it may be missing from the list you see first). If it exists,
  call it with `viewer.port` after the first `viewer(component)`. It shows
  the LiveViewer in an editor tab, which also works in a remote editor where
  `http://localhost:<port>` does not reach the user's browser. Without that
  tool, give the user that address.
- Pin a fixed port for a session so the user opens one URL once and just
  refreshes it. `port=0` (the default) lets the OS pick a free port - read it
  back from `viewer.port`.
- Release the port cleanly with `viewer.stop()` when done. Before re-running a
  viewer script, stop the old viewer: otherwise the new run listens on another
  port and the user's tab keeps showing the old one.
- To drive or inspect the viewer as an agent (zoom, pan, fit, toggle layers,
  inspect a shape, read layers / cell hierarchy / camera state), use the
  browser-side `window.lvApi` - see the reference. It needs any way to run
  JavaScript on the page (a browser console or a headless "evaluate" capability).
  The method names are checked on 2.2.0 and their results on 1.5.0; confirm a
  method with `Object.keys(window.lvApi)` first. The cell hierarchy is also available from
  Python (`component.tree_view()`) without the viewer.
- This is local visualization, not simulation. Do not run mode solvers,
  `s_matrix`, or other cost-incurring work just to display a layout.
- `component.bounds()` is a method call, not a property. Read existing user code
  before modifying it.

## Reference Routing

Read `references/live-viewer.md` before writing a viewer script, composing a
multi-component showcase, driving or inspecting the viewer with `window.lvApi`,
or debugging a stuck viewer. It covers the Python lifecycle, port hygiene, the
`grid_layout`/`pack_layout` showcase pattern, fit-to-view for large devices, the
verified `window.lvApi` agent surface (camera, layers, selection, cell
hierarchy, measurement, state), the server inspection endpoints (layer stack,
cross-section, and `/api/help`, the viewer's own guide for agents), reading
geometry/hierarchy from Python, and the common gotchas - checked against PF
2.2.0.

## Workflow

1. Construct the viewer on a known port: `viewer = LiveViewer(port=8765)` (it
   starts automatically) and read the port it uses from `viewer.port`. Call the
   `open_url` tool with that port when it exists (look it up by name first);
   otherwise tell the user to open `http://localhost:<viewer.port>`.
2. Display the current design: `viewer(component)`. After each meaningful layout
   change, call `viewer(component)` again to push the update.
3. To show several components at once, arrange them with `pf.grid_layout(...)` or
   `pf.pack_layout(...)` and push the result - do not shift references by hand.
4. For millimeter-scale devices, fit the view after the first render (the default
   zoom is far too tight for anything longer than a few hundred micrometers). A
   person scrolls to zoom out; an agent calls `window.lvApi.fit()`.
5. To inspect or drive the viewer headlessly, call `window.lvApi` methods on the
   page (`getState`, `fit`, `setCamera`, `setLayerVisible`, `selectWorld`,
   `layers`, `componentTree`, `measure`). Every mutator renders synchronously.
   The cell hierarchy is also available from Python (`component.tree_view()`).
6. When finished, `viewer.stop()` to release the port. If re-running a script,
   stop the old viewer first, so the new run gets the same port.

## Common Failure Checks

- A relaunch on a different port (PhotonForge 2.2.0 never takes a busy port: it
  moves to the next free one): a previous viewer still holds the port. Call
  `viewer.stop()` in the old process, or give the user the new `viewer.port`.
- `component.bounds()` is a method; calling it without parentheses returns the
  method object, not the extents.
- Run viewer scripts with unbuffered output (`python -u ...`) so "LiveViewer
  started" and update logs appear immediately.
- A blank or stale tab usually means nothing was pushed yet
  (`viewer(component)`), or the design changed without a follow-up `viewer(...)`
  call.
- `window.lvApi` coordinates match the layout in X but NEGATE Y (the viewer works
  in screen space, Y-down). Use the `aabb`/`bounds` values `lvApi` itself
  reports, or negate Y when passing coordinates from Python `component.bounds()`.
- `window.lvApi` is ready only after a layout has been pushed and parsed; check
  `lvApi.getState().ready === true` before driving it.
- Keeping a script alive (a sleep loop) is only needed for standalone scripts; in
  a notebook the viewer thread persists with the kernel.
- `viewer(...)` takes a Component, Reference, Circle, Path, Polygon, Rectangle,
  or a GDSII/OASIS file path. There is no `/layout.svg` route in 2.2.0 (404); read
  geometry from Python (`component.get_structures(...)`) instead.
