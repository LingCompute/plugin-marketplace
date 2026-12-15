# Editor Integration Protocol

**Read this whole file before you act.** Some hosts cut long files when they load them. If yours shows only part of this file, or says the output was truncated, read the missing lines before you continue.

Use this protocol only for editor capabilities visible in the current tool list. The sibling `flexagent` skill remains responsible for simulation physics, API correctness, local plotting, result interpretation, and cloud execution safeguards.

## Capability Discovery

Treat every advertised tool as a separate capability. Never infer a complete editor installation from one tool.

- Environment and source: `detect_python`, `list_simulations`, `validate_simulation`
- Runtime source scan: `scan_simulations`, `open_scanned_simulation`
- Setup open and capture: `open_simulation`, `rotate_viewer`, `capture_viewer`, `set_structure_visibility`
- Generic setup controls: `viewer_cross_section`, `viewer_set_view`, `viewer_zoom`, `viewer_pan`, `viewer_visibility`, `viewer_layer`, `viewer_display`, `viewer_measure`
- Results: `viewer_results_open`, `viewer_results_list`, `viewer_results_select`, `viewer_results_view`, `viewer_results_coordinate`
- Result collections: `viewer_results_members`, `viewer_results_select_member`, `viewer_results_materialize`
- Provider-dependent results: `viewer_results_colormap`, `viewer_results_animate`
- Beside a charge map: `viewer_results_line_cut`, `viewer_results_bias_point`
- Reports: `render_report`, `open_report`, `get_report`, `set_report_step`

Do not search for, install, launch, authenticate, bootstrap, or reconfigure an editor extension merely to discover capabilities. Unsupported protocols, malformed registrations, failed authentication, and unavailable bridges intentionally expose no editor tools.

## Saved Source and Validation

Editor source operations accept saved local `.py` or `.ipynb` paths, not inline or base64 source.

1. Save the simulation in the user's chosen file. Validation finds only module-level assignments, not code inside a function or under `if __name__ == "__main__":`; a function that is never called gives nothing to validate. Assign a builder's result with its type, for example `sim: td.Simulation = build()`: a plain `sim = build()` is found only with a language server's help.
2. For local command execution, follow the canonical saved-source interpreter rule in the sibling `flexagent` skill: when `detect_python` is advertised, call it with the saved source as `resource` and use its exact `pythonExec`. Viewer-only actions do not require detection, and `validate_simulation` already uses the selected editor environment.
3. Use `list_simulations` when the file can contain multiple simulations. Each entry's `variable_name` and zero-based `index` identify a simulation; the response-level `source_revision` identifies the saved source. Pass `variable_name` as the `symbol` argument, or pair an `index` with the response's `source_revision`.
4. Run `validate_simulation`. Omit `symbol` and `index` to validate every simulation unless the user deliberately scoped the task to one. When selecting by `index`, pass the response-level `source_revision`. Relist after the source changes or when a revision is rejected.
5. Inspect every warning and error under FlexAgent's warning-classification rule. Errors and explicit tool refusals block. An aggregate `ok=false` may include warnings, so do not call the simulation clean without classifying them, and do not bypass an explicit refusal.
6. A heat or charge setup's entry also carries `mesh`, the setup viewer's Mesh-button check of its mesher run (the mesh file next to the source, named after it: `device.py` → `device.mesh.hdf5`): `current`, `outdated` with what `changed`, `none`, or `unavailable` with a `reason`. The text shows it on its own line, `Mesh (not a warning): ...`: it is not a warning to classify. After changing such a setup, report an `outdated` mesh to the user; do not treat its mesh as describing the changed setup.
7. Validation does not open a viewer. After a successful validation, a setup viewer that is already open on the same simulation redraws in place, and the response lists it in `refreshed_viewer_ids`: do not open it again. A change to the source file, by a save or any other write (an edit tool, git), also redraws the setup viewers open on it. Preserve the per-simulation `artifact_id` and `output_file_uri` returned for the current task, then use the exact receipt for the simulation the user intends. Do not manufacture, shorten, or reuse receipts from another task.

If validation is absent, return to FlexAgent's narrow local construction and validation path. Do not execute an entire script when it could start cloud work, overwrite files, or cause unrelated side effects.

## Setup Viewer

`open_simulation` is for simulation setup, never completed result data.

1. Pass exactly one source or setup artifact route:
   - a saved `.py` / `.ipynb`, with `symbol` from `variable_name` or `index` from `list_simulations` when selecting one simulation; index addressing also requires the matching `source_revision`;
   - `open_all=True` when the user wants the editor-owned picker to choose and open one simulation; or
   - the exact setup `artifact_id` or HDF5 artifact path returned by validation.
2. Record the returned setup `viewer_id`. The user owns the `open_all=True` picker; do not choose or claim completion before the tool returns the selected simulation.
3. Pass the exact setup viewer ID to later controls whenever it is known or ambiguity is possible. With no ID, the bridge may use an applicable setup viewer remembered for the session or discover a single setup viewer opened by the user. If several setup viewers are available, supply an explicit ID instead of guessing. This implicit route never targets a results viewer.

`list_simulations` reads the saved source without running it, so it misses setups built in a loop, a comprehension, or a factory, such as the members of a parameter sweep. When the setup the user means is not listed and `scan_simulations` is advertised:

1. Call `scan_simulations` with the saved source. It runs the file in the editor's sandbox, with network requests and workspace writes blocked, for up to 120 seconds, and lists every captured setup with an `id`, `label`, `type`, and `line`. A `partial` status means execution stopped early; report its `issues`.
2. Choose the capture by its `label`, such as `sims["width_0.40"]`. When `open_scanned_simulation` is advertised, call it with the same `path`, the returned `session_id`, and that capture's `id`; each member opens in its own setup viewer and returns a `viewer_id`. Otherwise report the captured labels and state that the editor cannot open them.
3. Scan again after the source changes; a session does not follow edits.

When `open_simulation` is absent, use FlexAgent's Tidy3D / matplotlib cross-section inspection. State that an interactive editor setup view is unavailable only if that changes the requested outcome.

## Setup Controls and Visual Verification

Use only advertised controls and their documented inputs:

- `rotate_viewer`: align the camera to a named direction.
- `capture_viewer`: return the current setup frame as an image, with its overlays and, in Section, the Line Cut chart. A 2D heat or charge setup opens in Section on its design plane. Its first capture can be refused for 10–20 s while the cut computes its colours: capture again.
- `set_structure_visibility`: pass one boolean per structure in viewer order.
- `viewer_cross_section`: open (Section), move, configure, or close (Solid) an axis-aligned cut; pass either an absolute position in micrometers or a 0–1 fraction, never both. `colour` paints the cut by `permittivity` (at `wavelength_um`, from 0.01 to 1000 µm: 1550 nm is 1.55; omitted, the cut keeps the wavelength it shows, which the user or an earlier call may have chosen, and the answer names the wavelength in use and the setup's own: pass that number to go back to the setup's own), `staticPermittivity`, `thermalConductivity`, `doping` (an Active Device setup's Doping view), or `none`; the viewer refuses a property the setup has no values for and names the ones it has. `mesh` draws the mesh of a heat or charge setup's mesher run. A 2D device's cut stays on its design plane; another axis is refused. `line_cut` = `[u0, v0, u1, v1]` draws a Line Cut on the cut, as the Section toolbar does: from (u0, v0) to (u1, v1) in micrometers, on the cut's two in-plane axes (y then z on an x cut, x then z on a y cut, x then y on a z cut). It colours the cut by doping; `[]` puts Line Cut away. To say where a junction is, or how the doping changes along a direction, draw a Line Cut and read its notes: a capture of the Doping view shows the regions, not the positions in numbers. The answer's notes say what a capture does not show: the colour scale, structures left without colour, the mesh card, an out-of-date mesh, and along a Line Cut its length, junctions, highest doping and the net doping at 21 points.
- `viewer_set_view`: use a supported named camera preset.
- `viewer_zoom`: zoom in, out, or fit; a factor applies only to in or out.
- `viewer_pan`: pass either a direction or a three-coordinate `[x, y, z]` target in micrometers.
- `viewer_visibility`: show or hide structures, sources, or monitors by supported group and optional item. An Active Device setup also has `electrodes` (outlines and voltage tags) and `dopingRegions`, each shown or hidden as a whole, and `conditions`, one by its zero-based place in `boundary_spec` or its View-menu name, or all. They show in Solid and in Section, and captures include them.
- `viewer_layer`: toggle the supported boundary, source, or monitor scene layer.
- `viewer_display`: toggle a supported display option: the ruler, objects beyond the domain, or domain edges; for a mode setup also its mode plane, and for an EME setup its ports and cells. A setup without that overlay refuses it.
- `viewer_measure`: pass two finite three-coordinate points on the open cut plane, or clear existing measurements.

A setup control answers once the viewer has applied it, or refuses with the reason. Read its notes before you capture. Call `capture_viewer` afterward whenever the visible outcome matters, then inspect the returned image. A capture failure is evidence to diagnose, not permission to guess the visible state.

## Annotation

Annotation belongs to the user: they draw on a setup or results viewer from its toolbar, copy the marked-up image, and paste it into the conversation. There is no annotation tool. Do not claim to open, read, or save an annotation; work from the pasted image.

## Results Viewer

Results have their own identity and tools. Never send result data to `open_simulation`, use a setup viewer ID for a results operation, or guess among multiple result files.

1. Identify one specific, contained `.hdf5` / `.h5` result path or exact result artifact receipt: a `SimulationData`, `ModeSimulationData`, `EMESimulationData`, `HeatSimulationData`, or `HeatChargeSimulationData` file, or a `Batch` / `BatchData` sweep.
2. Call `viewer_results_open` with exactly one of `path` or `artifact_id` and record its distinct results `viewer_id`.
3. Call `viewer_results_list` before navigating. It is the authority for monitor names, dataset keys, value operations, coordinates, supported views, and current selection. A dataset also reports its plain `label` and `unit` when the viewer knows them, and a bias axis (`voltage`, `v`) its `values` and `unit`.
4. Use only reported values:
   - `viewer_results_select` chooses a reported monitor and dataset, plus a supported complex-value operation when needed;
   - `viewer_results_coordinate` fixes a reported dimension to a reported non-negative index, or a bias axis to one of its reported `values` with `value`;
   - `viewer_results_view` selects a supported plot mode or line-plot axis.
5. Call `viewer_results_list` again when confirmation of the updated state matters.
6. Call `capture_viewer` with the results `viewer_id` to see the view. Beside a charge map, the capture shows the side panel too: the device curve, the values along a Line Cut, or the band diagram.

A `HeatChargeSimulationData` file with a charge solve (an active device) lists `Device characteristics` first: the current, capacitance and resistance against the bias (dimension `v`), the small-signal current against frequency, and the solver's steps and residual history. Each monitor follows. Its fields show one bias point at a time: fix the bias with `viewer_results_coordinate` on the `voltage` dimension, by a `value` the list reports (for example `-2` for -2 V) or by index in the sweep's order. A vector field (`E`, `J`) also has `axis`: x, y, z, then the magnitude. Dataset keys are Tidy3D's field names (`electrons`, `Ec`, `steady_dc_hole_capacitance`); the list gives their plain names and units, and the notes on the dataset on screen, such as the bias points where the charge solve did not converge: tell the user before reading values at those points.

Beside a charge map, a side panel shows the device curve: the C-V when the result has a capacitance monitor, else the I-V, with a red ring at the map's bias. On a map of the energy-band monitor, it shows the band diagram (Ec, Ev, Efn, Efp) along a line through the widest semiconductor layer. `viewer_results_list` reports the map's axes and extent and what the side panel shows. Two tools do what a person does there:

- `viewer_results_line_cut` draws a Line Cut from `start` to `end`, each `[horizontal, vertical]` in the map's length unit. The side panel then plots the values along the line; on a band-energy map, the band diagram along it. The answer gives those values at up to 41 points. `clear=True` leaves Line Cut, and the device curve or the automatic band-diagram line comes back.
- `viewer_results_bias_point` clicks a bias point on the device curve: the map moves to that bias. It needs the device curve on the side panel: leave Line Cut first, and on a band-energy map select another dataset, because there the side panel shows the band diagram, with Line Cut or without it. `viewer_results_coordinate` with a `value` on `voltage` moves the map the same way.

A `Batch` or `BatchData` file opens one member at a time. `viewer_results_members` lists its members with opaque `member_id` receipts and the active member; `viewer_results_select_member` switches the open viewer to one of them. Pick members only by the returned receipts, never by path or position. Call `viewer_results_materialize` only when the user asks to download members whose results are missing.

`viewer_results_colormap` and `viewer_results_animate` are provider-dependent. Use either only when the tool itself is advertised for the active results viewer. Each operation must read back the requested state; failure is not a successful best-effort request.

If the results viewer is absent, return to FlexAgent's exact saved-result analysis and Tidy3D / matplotlib plot. This fallback is not an interactive editor results view.

## Receipts and Identity

- Setup artifact receipts open only setup artifacts; result receipts open only results.
- Viewer IDs belong to either the setup or results surface that returned them.
- Receipts and implicit current-viewer identities are session-scoped. Do not persist them in reusable code or documentation.
- When identity is ambiguous, reopen the exact saved source or artifact instead of guessing.

## Failure and Ownership

- **Capability absent:** use the documented local FlexAgent path when it meets the outcome; otherwise report the unavailable editor-only action.
- **Capability present but errors:** preserve the failure details, diagnose the contract or source issue, and retry only after addressing it. Do not silently downgrade.
- **User-owned picker or dialog:** wait for the user's choice or the tool's completed / cancelled response.
- **Cloud or destructive effect:** return to FlexAgent's applicable estimate, consent, or overwrite gate before continuing.
