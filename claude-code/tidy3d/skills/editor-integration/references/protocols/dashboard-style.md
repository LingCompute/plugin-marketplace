# Dashboard Style Protocol

**Read this whole file before you act.** Some hosts cut long files when they load them. If yours shows only part of this file, or says the output was truncated, read the missing lines before you continue.

Use this protocol when a report is a dashboard: a study dashboard (a summary of a saved FDTD, mode solver, EME, Heat or HeatCharge result, a run of several simulations, and the user's own analyses; see "The Study Dashboard" in the report protocol) or the progress of a long run such as an optimization. The report protocol still applies: save the `.qmd`, inspect its cells, render it, and open it.

`assets/dashboard_style.py` in this skill is the dashboard kit. Its functions return HTML strings for one quiet reading page: a single column, sections set apart by space and thin rules instead of boxes, in the colours and chart line colours of the Tidy3D viewers. You choose the content; the kit draws it. Every dashboard built with it looks the same, including the autodesign progress dashboard, which uses an identical copy.

Two terms used below:

- **Step-wise run**: a result made of ordered steps, such as optimization iterations, sweep points, experiments, or the simulations of one request (a comparison, a convergence check, chained stages).
- **Timeline**: a row of step buttons with a slider under it. It shows one step card at a time and stays at the top of the page while the step below it is read. The report panel finds it, keeps the step the user chose when the report renders again, and lets you choose a step with `get_report` and `set_report_step`.

## Set Up

Copy `assets/dashboard_style.py` from this skill's folder (the folder that holds `SKILL.md`) into the report's folder. If the folder already has a copy, replace it with the skill's copy. Do not edit the copy: its functions keep their names and arguments from one version to the next. The report then renders anywhere, without this skill.

Start a new dashboard from `assets/dashboard_example.qmd`: copy it under the dashboard's name (for a study, `<study>_dashboard.qmd` beside the script) and replace its placeholder cell. It holds the front matter every dashboard needs (embedded resources, a custom page layout, hidden code and warnings) and a cell that imports the kit from the report's folder and prints one page with `page([...])`.

## Layout, Top to Bottom

1. **Header**: `header(eyebrow, title, stats)`.
   - `eyebrow`: what the page is, with parts split by ` · `, for example `Tidy3D mode solver result · modes.hdf5`. It shows as a breadcrumb under the title.
   - `title`: the device in a few words.
   - `stats`: 3 or 4 tuples `(value, label, accent, note)`. The first one is the key number, with `accent=True`. A value is one number with its unit (about 10 characters); a label is about 18 characters. Put ranges and qualifiers, such as the wavelength, in the note. A fifth item, a fraction from 0 to 1, draws a progress bar.
   - Optional: `status="Complete"` with `status_kind` set to `done`, `running`, `waiting` or `failed`, and `open_path` for a toolbar button that opens the main result.
2. **The main chart**: `card(title, caption, line_chart(series, x_label, ...), series)`. The chart answers the main question of the result: a spectrum, a profile, a sweep or a history. It must be visible without scrolling in a panel about 600 px tall, so keep the caption short. Series are dicts `{"name", "x", "y"}` with optional keys:
   - `fill=True` shades a series. Shade only the one series that answers the main question (the total transmission, the objective), never one port or one mode of several.
   - `color`, `dash="6 4"`, `width`, `dots=True`, `shape="hv"` (a step line), `line=False` (markers only), `legend=False`. Leave `color` out unless colours must match another figure: the kit uses the viewers' line colours in order.
   - Lists with one item per point: `steps` (step ids; a click on the point chooses that step in the timeline), `labels`, `tips` (hover text), `kinds` (`filled`, `open` or `best`).

   Chart options: `y_range=(low, high)` for quantities with a natural range, `y_label`, `x_range`, `marker={"x", "y", "label"}` to point at the design value, and `x_integer=True` for step or mode numbers. Put units in the axis labels. A line chart always takes the full width in its own `card`: `pair()` refuses one.
3. **The image panel**: `panel(eyebrow, title, figure(fig, alt), open_path)`. A matplotlib figure of the field, mode profile or temperature, drawn with the Tidy3D plotting helpers that match the result type. `open_path` is the result file path relative to the `.qmd`; it adds the **Open in Results Viewer** button. Use `strip(...)` for a row of small images and `card(title, caption, table(headers, rows))` for per-mode or per-port numbers.
4. **Setup and notes**: `pair(setup_card(rows), notes_card("What this shows", paragraphs))`. Setup rows are `(label, value)` pairs read from the saved simulation. Notes are 2 to 4 short sentences: what the result shows, one limit, and the next step. Notes may contain `<b>` tags.

Wrap everything with `page([...])` and print it.

**A study dashboard with several sections** keeps one header for the study, with the key numbers of the newest work. The sections follow, newest first, so the newest chart is visible without scrolling. Each section starts with the main chart of its work (item 2) and adds its image panel, table, setup, and notes as needed. A setup figure (`sim.plot` cross-sections, a layout diagram) goes in an image panel. The page's one timeline sits under the chart of the run it belongs to, with that run's step cards after it.

## Step-Wise Runs

Put a timeline under the main chart, and one step card per step:

```python
steps = [{"step": i, "label": f"{i:02d}", "value": f"{f:.3f}"} for i, f in zip(iters, objective)]
parts = [
    ds.header(...),
    ds.card("Objective by iteration", "Higher is better", ds.line_chart(
        [{"name": "Objective", "x": iters, "y": objective, "dots": True, "steps": iters}],
        "Iteration", x_integer=True, y_label="Objective")),
    ds.timeline(steps, "Iterations", "Choose one to see its design and field"),
]
shown = ds.steps_with_images(iters, best=iters[objective.index(max(objective))])
for i, f in zip(iters, objective):
    maps = (
        ds.image_file(f"maps/step-{i}.png", f"Iteration {i}: permittivity and |E|²")
        if i in shown
        else ds.empty_text("Maps are shown for the newest 30 iterations and the best one.")
    )
    result = Path(f"results/step-{i}.hdf5")  # this step's own saved result, if the run keeps one
    parts.append(ds.step_card(
        i, f"Iteration {i:02d}",
        ds.media(maps, result.as_posix() if result.exists() else None) + ds.notes([("Change", "...")]),
        value=f"{f:.4f}", value_label="Objective", selected=(i == iters[-1])))
```

- Before the first step finishes there are no steps: show `empty("No finished step yet")` in place of the chart and the timeline. `timeline()` refuses an empty list.
- A step without a value (`None` or not finite) is a failed step: in a series with `steps` or `kinds` it shows as a red cross on the x axis. While no step has a value yet, `line_chart()` returns a short note instead of the chart.
- Step ids are integers or short strings. They are unique, and the same in `timeline()`, `step_card()` and the chart's `steps` list. Never renumber steps that are already shown.
- Set `selected=True` on the newest step card only.
- Give a step card its own **Open in Results Viewer** button (`media(image, path)`) only when that step has its own saved result file. The path is relative to the `.qmd` and stays inside the workspace folder, for example `../results/step-3.hdf5`. When only the final result is saved, put the button in the header (`open_path`) or in a panel.
- **Several simulations** (a parameter sweep, a comparison, a convergence check, chained stages): the main chart shows the value against what changes between them, one point per simulation, linked with `steps`. For a sweep, x is the parameter value, not the run index. For variants or stages, x is the simulation number (`x_integer=True`) and `labels` holds each one's name. Add one step card per simulation, each with its own result button. If another parameter also changes between simulations, say so in the notes.
- **Long runs**: follow "Progress During a Long Run" in the report protocol. Each step saves its maps as a PNG when it finishes. The step cards show those PNGs with `image_file()`; the report never loads every step's result. Only the cards that `steps_with_images()` names show their maps (the newest 30 steps and the best one): every embedded image adds to the page, and the report panel opens a page of at most 64 MiB.

## Rules

- Read every number from a saved file. A dashboard never starts cloud work.
- `figure()` refuses a plot whose images, colour maps and lines show no finite value, and `line_chart()` refuses a chart without finite points (except a step-wise chart whose steps all failed, above). A map with no finite value usually means a wrong monitor, mode, port or frequency selection: fix the selection, and do not remove the check. Constant data passes, zero included, such as a uniform temperature, a flat spectrum, or the difference of two identical results. Guide lines (`axhline`, `axvline`) do not count as data. A plot of shapes only, such as bars, scatter markers or a structure plot (`sim.plot`), passes when its shapes are finite.
- `y_range`, `x_range` and `marker` take finite numbers, with low below high; anything else raises a `ValueError`.
- After rendering, read back the numbers you quote. If a viewer capture tool is available, check that each image shows what its title says.
- Images are data URIs (`figure()`, `image_file()`, `png_uri()` and `image()` make them). The report panel blocks image files, web fonts and external scripts.
- Units on every number. Short sentences in captions and notes.
- Do not restyle the kit's classes in the `.qmd`. If something is missing, add it as page content, not as CSS.
