# Parameter Sweeps

## Plan

- Name the swept parameter, its range and number of points, and the value of interest (for example the transmission at 1.55 µm, `n_eff` of mode 0, or Q).
- Start coarse, then refine around the interesting region. Propose a smaller grid when the cost is high.
- A design length of an interference device (an MMI, a directional coupler): build and show the device at its default length first (a template's default, or a free closed-form estimate such as the MMI template's `analytic_length()`), with no extra billed step. In the follow-up suggestions, offer to fine-tune it. Only when the user wants that, list the options with their costs, each run after its own estimate and consent: a billed mode solve of the cross-section (the beat length L_π = λ / (2 Δn_eff) of its two lowest modes; one small mode run costs much less than a sweep), or a billed FDTD sweep around the length.
- Make the swept parameter a top-level variable in the working file.
- A **cloud sweep** is a `Batch` of FDTD, EME, or cloud mode tasks and goes through the cost gate. A **local sweep** solves each point on this machine (for example `ModeSolver.solve()` per value) and costs no FlexCredits; use it only when the user asks for local solves (`SKILL.md`, Building a Simulation).

## Variants

Build the variants as a module-level dict with string keys of the form `{param}_{value}`:

```python
widths = np.round(np.linspace(0.4, 0.5, 5), 3)  # readable values
sims = {f"width_{float(w)}": make_sim(w) for w in widths}
assert len(sims) == len(widths)
```

- Write the exact value with `float(w)` and never round inside the key: with `:.2f`, widths 0.401 and 0.402 both become `width_0.40` and one variant silently replaces the other.
- Parse a key back with `float(key.rsplit("_", 1)[1])`; the parameter name may contain `_`, the value does not.
- Keep the dict at module level with string keys. The editor's runtime scan (`scan_simulations`) runs the file and finds each member of such a dict, but not a dict written inside the `Batch(...)` call or keyed by floats.

### Members the editor can find without running the file

`list_simulations` and `validate_simulation` read the saved file without running it. They find only a top-level assignment whose right side is a direct call, such as `sim = td.Simulation(...)` or `sim_0p6: td.Simulation = make_sim(0.6)`. They find nothing in a dict comprehension, and nothing in a typed assignment whose right side is a subscript or an attribute:

```python
sims = {f"width_{float(w)}": make_sim(w) for w in widths}  # members not found
sim_0p6: td.Simulation = sims["width_0.6"]  # not found: subscript on the right
mode_sim: td.Simulation = solver.simulation  # not found: attribute on the right
```

When the user wants to see a member in the setup viewer, use `scan_simulations` when it is listed (editor-integration skill). Otherwise give that member its own top-level typed call, and build the dict from the same variables:

```python
sim_0p4: td.Simulation = make_sim(0.4)  # found
sim_0p6: td.Simulation = make_sim(0.6)  # found
sims = {"width_0.4": sim_0p4, "width_0.6": sim_0p6}
```

Never give up on the setup viewer because a scan found 0 setups: write the members in a form it finds, then validate again.

## Run

- **Cloud:** `batch = web.Batch(simulations=sims, ...)`. Do not create separate `Job`s, and do not create a second batch for the same sweep. Estimate with `batch.estimate_cost()`, save the estimated batch (`batch.to_file(...)`), report the total and the per-task values, and follow the Cloud Runs gate in `SKILL.md` before the run: an explicit yes to that total, or the user's run policy when the total is within its cap (a total of 0, or no estimate, is never covered). After the yes, load the saved batch (`web.Batch.from_file(...)`) and call its `run(...)`: it starts the tasks that were estimated, without a new upload.
- **Local:** solve each member, and save the value of interest for every member in one CSV next to the script (one column for the swept value, one per value of interest).

## Show the Completed Sweep

Show the result before anything else, without asking first. None of these steps starts cloud work.

1. **Study dashboard (when the report tools are listed):** add the sweep to the study dashboard, `<study>_dashboard.qmd` beside the script, then render and open it by following the editor-integration report protocol ("The Study Dashboard"). Do not also open the results viewer. Show a line plot of the value of interest against the swept parameter, with axis labels and units, a table, and one step card per member. The cell reads saved files only: never `BatchData.load()`, which contacts the server. Quarto runs the cell from the `.qmd` folder, so give paths relative to it. When the sweep is refined, update its section.

   ```python
   import tidy3d as td
   from tidy3d import web  # `import tidy3d` alone does not load tidy3d.web

   path_dir = "../results/width_sweep"  # the run's path_dir, seen from the .qmd folder
   batch = web.Batch.from_file(f"{path_dir}/batch.hdf5")  # local read: keys and task ids
   for key, job in batch.jobs.items():
       result = f"{path_dir}/{job.task_id}.hdf5"  # also this member's Open in Results Viewer path
       data = td.SimulationData.from_hdf5(result)  # use the matching *Data class
   ```

   A local sweep's section reads its CSV instead. Its step cards have no result button, because a local sweep saves no result file per member.
2. **Without the editor tools:** plot the value of interest against the swept parameter with matplotlib, save the PNG next to the results, give its path, and show a table. Put the plot code in the working file and run only that code on the saved results, never the whole file, which would submit the batch again.

Then point out the optimum, and offer a refined sweep or an overlay of a second metric.
