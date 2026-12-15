# Quarto Report Protocol

**Read this whole file before you act.** Some hosts cut long files when they load them. If yours shows only part of this file, or says the output was truncated, read the missing lines before you continue.

Use this protocol to show Tidy3D results in a rendered Quarto report. When the editor report tools are available, the study dashboard (below) is the preferred output for a run of several simulations and for every chart, figure of merit, diagram, setup figure, and custom analysis the user asks to see. After one simulation, offer it. A long run gets a progress dashboard while it runs (see "Progress During a Long Run"). Build every dashboard with the dashboard kit, following `references/protocols/dashboard-style.md`. Use the sibling `flexagent` skill for the simulation and analysis content and for every cloud safeguard. A figure you draw only for your own checks needs no report.

## Source of Truth

The saved workspace `.qmd` file is the editable report source. Read it before editing and apply the smallest relevant change. Keep simulation inputs, analysis code, and provenance in the report or link them explicitly; do not replace the source with hand-written HTML, a standalone HTML or JavaScript dashboard, or a temporary web server.

A useful report normally contains:

1. purpose and simulation configuration;
2. geometry or setup figure;
3. solver settings and cost / run provenance;
4. result plots and quantitative metrics;
5. limitations and the next decision.

Use Python cells for reproducible analysis. Prefer exact saved Tidy3D results and local calculations over code that repeats cloud work.

## The Study Dashboard

A **study** is one working script and the results it saves. Each study has one dashboard: `<study>_dashboard.qmd` beside the script, named after it (`mmi.py` gets `mmi_dashboard.qmd`). It collects what the user sees about the study. Read it before you change it. Add a section for new work, or update the section of the work that the new work replaces. Never start a second dashboard for the same study. Another working script is another study, even for the same device: a sweep script beside a single-run script gets its own dashboard.

It gets content in three cases:

1. **One simulation finished.** The results viewer shows its result first (the sibling `flexagent` skill's "Results and Analysis"). End that turn with the offer of the dashboard as the closing question: a summary of the setup and the results, with the two or three analyses that suit the result type. Build it when the user accepts.
2. **Several simulations finished**: a sweep (also one inside a single simulation, such as an EME length sweep), a batch, separate jobs for one request (a comparison, a convergence check), or chained stages (a heat solve, then mode solves at its temperatures). Without asking, add their summary, render the dashboard, and open it. Do not also open the results viewer. The main chart shows the value of interest against what changes between the simulations: the swept parameter, the variant, the resolution, or the stage. Each simulation gets a step card, with an Open in Results Viewer button when it has its own saved result file ("Step-Wise Runs" in the dashboard style).
3. **The user asks for a chart, a figure of merit, a diagram, a setup figure, or another custom analysis.** Add it as a section, render the dashboard, and open it. Give the key numbers in the conversation too. Save a separate image file only when the user asks for a file.

The viewers still answer a request to look at a setup or a result itself: the setup viewer shows the simulation, and the results viewer shows a saved result. The dashboard holds the figures and numbers derived from them.

A page holds at most one timeline. It belongs to the newest run of several simulations. When a newer one arrives, replace the older run's timeline and step cards with a table: one row per simulation, with its value and its result file. Keep the older run's chart.

Without the editor report tools there is no study dashboard: the sibling `flexagent` skill's saved plots replace it, and a `.qmd` is written only when the user asks for a report.

## Editor Report Tools

Use only report tools advertised in the current session. Each is an independent capability.

- `render_report(path, open_after_render=...)` renders a saved workspace `.qmd`, preserves bounded command / working-directory / environment / output diagnostics, and can open or reload the rendered output.
- `open_report(path)` opens or focuses the rendered output for a saved `.qmd`; arbitrary HTML is unsupported.
- `get_report(path)` reads whether the report is open and returns its current timeline steps and selection.
- `set_report_step(path, step)` selects an actual step value in an open report, not a row index.

For timeline navigation, call `get_report` before `set_report_step` and choose only a value in the returned `steps`. A growing live report can expose a different list on each read.

## Safe Rendering

Rendering executes the report's code cells. Inspect every executable cell before rendering. If a cell can start cloud compute, return to the sibling FlexAgent cloud workflow for its estimate and explicit consent; otherwise freeze or remove that cell so the report renders from saved results.

When `render_report` is advertised:

1. save the `.qmd`;
2. read and inspect every changed executable cell;
3. render the exact saved source;
4. inspect the returned output path and bounded diagnostics, and read the page notes it returns (text printed into the page, such as a tidy3d warning): fix the cell that printed them and render again. To keep tidy3d log lines out of the page, set `td.config.logging.level = "ERROR"` (`td.config.logging_level` raises an error since tidy3d 2.12);
5. fix a reported failing cell in the `.qmd` and rerender rather than bypassing the source.

If a listed report tool fails, diagnose it. Do not silently substitute another route and claim the editor action succeeded.

## Progress During a Long Run

Use this for any run with several steps that takes minutes or more: an optimization loop, a slow local sweep, or a series of jobs. A sweep that finishes in seconds only needs its summary in the study dashboard. When the run belongs to a study that already has a dashboard, show its progress there instead of in a new file: the run gets its own section and the page's timeline, and the steps below apply to that dashboard.

An open report does not watch the data files its cells read, such as a CSV or a result file: a change to one does not render the report again. It renders again when its `.qmd` is saved, when you call `render_report`, or when its Quarto configuration or a style or image file it references changes. A loop that writes new rows to a data file therefore changes nothing on screen by itself. To show progress:

1. Before the first step, write a progress `.qmd` next to the run, for example `<run>_progress.qmd`, with the dashboard kit. Its cell reads the run's history file (one row per finished step: the step number, the metric, and the key parameters) and shows the metric against the step, with each point linked to its step, then a timeline with one step card per finished step (see "Step-Wise Runs" in `references/protocols/dashboard-style.md`). It reads saved files only, so a render never starts cloud work. Make the cell handle the start, when the history file does not exist yet or has no rows: show one line such as "No finished step yet" (`empty()`) instead of the chart, so the first render does not fail. Hide the code (`execute: echo: false` in the front matter), so the chart is the first thing the user sees.
2. Render and open it once before the first step, so the user sees the starting state.
3. Run the work in steps that each return control to you: one process per iteration or experiment, resuming from saved state. One process that runs the whole loop leaves no moment to refresh the view.
4. After each step finishes and its row is saved, call `render_report` on the same `.qmd` (an open panel reloads), and post one line in the conversation: the step number, the total, and the current metric. The panel keeps the step the user chose; when the newest step was shown, it moves to the new newest step. Keep the ids of steps already shown unchanged.
5. When the run ends, turn the same `.qmd` into the final summary instead of starting a new report. It is then the run's study dashboard: later analyses of the run go there.

**An optimization loop also shows the design of each step** (inverse design, autodesign, or any loop that changes a structure), so the user can see how the layout and the light in it evolve. Each step card shows two maps of its step, side by side in one row:

- the permittivity distribution of the current structure, on the plane of the field monitor (Tidy3D's `plot_eps` on the result's simulation);
- the electric-field intensity |E|² on the same plane (`plot_field(<field monitor>, "E", val="abs^2")`).

Give both maps the same axis limits, so a feature of the layout lines up with the field it shapes. Size the figure from the plotted region's aspect ratio, so the maps fill their space and each colorbar is as tall as its map. Title them with the step number and its figure of merit. When the region is more than about three times wider than tall, put the maps one above the other instead, so each keeps a readable size. Draw both from the step's own saved result, in the step's own process right after the result is saved, and save them as one PNG beside the history file, for example `maps/step-<n>.png`; never run a simulation only to draw them. The dashboard shows each step's PNG with `image_file()`, which also covers a step whose PNG is not saved yet. When the step's result has no field monitor, show the permittivity alone and say in the dashboard that the field is not recorded.

Each render executes the cells and takes about 5–15 seconds. Keep the cell light: read the history file and the saved PNGs, and load at most the newest step's result, never every step's. Embed the maps of the newest steps and the best step only (`steps_with_images()` in the dashboard kit): every embedded image adds to the page, and a page over 64 MiB does not open.

## Local Fallback

When editor report tools are absent and Quarto is already installed, render locally:

```bash
quarto render report.qmd --to html -M embed-resources:true
```

If Quarto is unavailable, leave a complete `.qmd` plus the render command. Do not install a new reporting stack or construct HTML to imitate the editor report surface unless the user asks. Never install Playwright, Chromium, or another browser into the user's Python environment to screenshot a page.

## Figures and Data

- Use tables for small scalar summaries.
- In a dashboard, draw the main chart with the kit's `line_chart()` and maps with matplotlib through `figure()`. Elsewhere, use matplotlib for plots. Label axes with units.
- Use Tidy3D plotting helpers when they match the result type.
- Save figures beside the report or embed them through Quarto according to the requested artifact layout.
- Do not claim a theme, stylesheet, or theme opt-out unless the active renderer exposes it.

## Completion

Report the `.qmd` source path, rendered artifact path when available, whether all cells executed successfully, and the selected timeline step when navigation was requested. If rendering was skipped or failed, state the blocker and leave the source usable.
