---
name: editor-integration
description: "ONLY when open_simulation exists (look up on demand): validate/show setups, results, charts there, not HTML pages."
---

# Tidy3D Editor Integration

**Read this whole file before you act.** Some hosts cut long files when they load them. If yours shows only part of this file, or says the output was truncated, read the missing lines before you continue.

Use the editor capabilities that are actually advertised in the current session. This skill owns the editor boundary; it does not own simulation physics or cloud execution.

## Scope Boundary

- Use the sibling `flexagent` skill for Tidy3D API verification, simulation construction, physics validation, local geometry inspection, result analysis, and cloud estimate / consent / execution.
- Use this skill for saved-source validation, setup and results viewer identity, editor controls, captures, annotations, artifact receipts, Quarto report editing or rendering, and showing results to the user in the editor.
- Editor validation and captures complement the FlexAgent workflow. They do not prove that a geometry or result is physically correct and do not replace FlexAgent's local plots and inspection.
- An editor capability never authorizes a cloud run, overwrite, or other risky action. Return to FlexAgent's applicable gate whenever the requested editor workflow could execute one.
- Maintainer of this skill and its dashboard kit: the Flexcompute Tidy3D team. The installed Tidy3D package, the editor's advertised tools, and their documentation are authoritative for product behavior.

## Standard Workflows

Use these handoffs only when this skill is invocable and the named capabilities are advertised.

| Situation | Editor handoff |
|---|---|
| Source was built or changed | After FlexAgent's local physics audit, validate the saved source and open the exact setup artifact receipt returned for the intended simulation. |
| The user asks to see a saved setup | Validate the saved source first, then open the exact setup artifact receipt returned for the intended simulation. |
| A visible setup is being debugged | Capture the applicable setup viewer before diagnosis; use its explicit viewer ID when known. |
| A saved result is being inspected | Open the exact result, list its reported datasets, and select only the monitor and dataset relevant to the question. |
| A mesher run saved a heat or charge setup's mesh file, named after the source file (`device.py` → `device.mesh.hdf5`) | Without asking, open the setup in the setup viewer, draw the mesh on its cut with `viewer_cross_section(mesh=true)` (a 2D device's cut is its design plane), and capture it. Report the cells and nodes from the answer's mesh-card note. |
| One simulation finished | Open its result in the results viewer on the dataset that answers the main question. End the turn with the offer of the study dashboard, a summary of the setup and the results, as the closing question. |
| Several simulations finished (a sweep, also one inside a single simulation, a batch, a comparison, a convergence check, chained stages) | Without asking, add their summary to the study dashboard, render it, and open it. Do not also open the results viewer: the step card of each simulation with its own saved result file has an Open in Results Viewer button. |
| The user asks for a chart, a figure of merit, a diagram, a setup figure, or another custom analysis | Add it to the study dashboard, render it, and open it. |
| The user asks you to run, or to watch, a run of several steps that takes minutes or more (an optimization loop, a step-wise script, a slow local sweep, a series of jobs), for example "keep me posted" | Before the first step, write and render a progress dashboard. Run one step per process, and render it again after each finished step, by following the report protocol's "Progress During a Long Run". |

The study dashboard is one rendered `.qmd` per study that collects what the user sees about it; the report protocol's "The Study Dashboard" defines it. Setup and results viewers are separate surfaces with separate viewer IDs and tool families. Reports are changed by editing their `.qmd` source and rendering again: `render_report` executes cells and writes the output. Annotation is the user's toolbar action: they draw, copy, and paste the image into the conversation; no tool opens or reads it.

## Required Protocol

Read `references/protocols/ide-integration.md` before any editor validation, viewer, capture, annotation, or receipt-backed action.

Also read `references/protocols/report.md` when the task creates, edits, opens, renders, or navigates a Quarto report. When that report is a dashboard (a study dashboard or the progress of a long run), also read `references/protocols/dashboard-style.md`.

## Advertised Capabilities

Treat every listed tool as an independent capability. Use only tools present in the current session; one tool never implies another.

| Area | Tools |
|---|---|
| Environment and source | `detect_python`, `list_simulations`, `validate_simulation` |
| Runtime source scan | `scan_simulations`, `open_scanned_simulation` |
| Setup open and capture | `open_simulation`, `rotate_viewer`, `capture_viewer`, `set_structure_visibility` |
| Setup controls | `viewer_cross_section`, `viewer_set_view`, `viewer_zoom`, `viewer_pan`, `viewer_visibility`, `viewer_layer`, `viewer_display`, `viewer_measure` |
| Results | `viewer_results_open`, `viewer_results_list`, `viewer_results_select`, `viewer_results_view`, `viewer_results_coordinate` |
| Result collections | `viewer_results_members`, `viewer_results_select_member`, `viewer_results_materialize` |
| Provider-dependent results | `viewer_results_colormap`, `viewer_results_animate` |
| Beside a charge map | `viewer_results_line_cut`, `viewer_results_bias_point` |
| Reports | `render_report`, `open_report`, `get_report`, `set_report_step` |

The tool list is authoritative even if another document describes a broader surface.

## Non-Negotiables

- Do not install, launch, authenticate, bootstrap, or reconfigure an editor or extension to make a missing tool appear.
- Keep setup viewers and results viewers separate. Carry the exact viewer ID returned by the matching open operation.
- Treat artifact IDs and artifact paths as session-scoped receipts. Use only an exact receipt returned for the current task and expected artifact kind.
- Leave editor-owned pickers, dropdowns, annotation dialogs, and confirmations to the user. Do not choose on their behalf or claim completion before the tool returns it.
- A setup control's answer means the viewer applied it; a refusal says why. Its notes say what a capture does not show, such as the colour scale, the mesh card, or the doping along a Line Cut. Capture afterward when the visible outcome matters.
- If a listed tool fails, preserve and diagnose that failure. Do not silently act as though the tool was absent.
- If a tool is absent, use the documented local fallback only when it satisfies the request. Otherwise state which editor-only outcome is unavailable.
- Show results only through the viewers and rendered reports. Never write a standalone HTML or JavaScript page or start a web server to show them, and never install Playwright, Chromium, or another browser to screenshot a page. This is not a generic charting task: no general-purpose visualization guidance replaces this skill.

## Completion

Report the exact saved source or artifact and what was validated or visibly inspected. Keep each viewer ID for your own later tool calls; give it to the user only when several viewers are open and the ID is what tells them apart. For reports, include the `.qmd` path, rendered output when available, and whether all executable cells completed.

End the turn with one concrete next step the user can take, as in the sibling `flexagent` skill's Proactive Guidance. A turn that only drives a viewer, captures a view, or renders a report needs one too.
