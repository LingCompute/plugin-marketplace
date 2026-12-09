---
name: device-template-library
description: "Starter Tidy3D templates (FDTD/MODE/HEAT/CHARGE): waveguides, splitters, couplers, rings, gratings, cavities, metasurfaces."
---

# Device Template Library

**Read this whole file before you act.** Some hosts cut long files when they load them. If yours shows only part of this file, or says the output was truncated, read the missing lines before you continue.

Use this skill to select, inspect, and adapt the bundled Tidy3D device
templates. The templates are starting points, not validated designs: check the
dimensions, materials, and mesh against the user's process before relying on
the results.

## Workflow

1. Read `references/catalog.md` to choose the closest template.
2. Inspect the selected Python file under `assets/templates/` before using it.
3. Copy the template file, or the relevant builder, into the user's project,
   then import or edit that copy. Do not import from the plugin's installed
   path: it changes when the plugin updates. When you copy, keep every line
   that sets a structure's extent, such as an input or output arm that runs
   through the PML.
4. Override parameters through `build(**params)` instead of editing defaults
   unless the user is creating a new variant.
5. In the working file, assign the built object at module level, after the
   last definition the builder uses and before any run code, with its type:
   `sim: td.Simulation = build()` (`td.ModeSimulation` for a MODE template;
   for an active template, the type of its first stage: `td.HeatChargeSimulation`,
   or `td.Simulation` for the Ge photodetector, see Exceptions). The
   editor's validate step finds only module-level assignments, and a plain
   `sim = build()` only with a language server's help; a function that is
   never called gives it nothing to validate. Never put the assignment under
   `if __name__ == "__main__":`. Keep the template's
   `from __future__ import annotations` line, so the annotation is not
   evaluated; without that line, add `import tidy3d as td` at the top.
6. After a copy, check it against the original. In scratch code outside the
   user's project, build the template with the same parameters and compare it
   with the copied simulation part by part: the domain (size and center), the
   structures, the sources, the monitors, and the boundary spec. Tidy3D objects
   compare by value, so `copy.structures == template.structures` is exact;
   bounds alone can hide one changed arm inside a group. Every difference the
   user did not ask for is a copy error; fix the copy before the audit.
7. Validate the returned Tidy3D object locally before any cloud submission. When
   the Tidy3D editor tools are available (some hosts load them on demand: look
   up `validate_simulation` by name), validate the saved working file with
   `validate_simulation`, fix its warnings, and show it with `open_simulation`,
   as the editor-integration skill describes.
8. Interference devices (MMIs, directional couplers): build and show the
   device at the template's default length first, with no extra billed step.
   In the follow-up suggestions, offer to fine-tune it. Only when the user
   wants that, list the design options with their costs (a free closed-form
   estimate when the template has one, a billed mode solve of the
   cross-section, a billed FDTD length sweep), each run after its own estimate
   and consent. The template notes give the options.

Run a cloud simulation from a template only under the flexagent skill's cloud
rules: a cost estimate first, then the user's explicit yes or their own run
policy. Estimates and runs need network access. When your host says network access
is restricted (Codex's default on a local install), request to run those
commands outside the sandbox from the start; a first attempt inside the
sandbox only fails.

## Boundaries

- Prefer PhotonForge for reusable layout, PCells, chip assembly, PDA workflows,
  and production photonic layout generation.
- Treat gdstk-based templates as non-autodiff starters. For adjoint,
  differentiable FDTD, topology optimization, or shape optimization, use the
  `inversedesign` skill and native differentiable geometry patterns.
- The installed Tidy3D package and its documentation are authoritative for API
  behavior: verify template code against them before turning it into durable
  user code.
- Maintainer of this skill and its templates: the Flexcompute Tidy3D team.

## Template Contract

Each template module exposes:

- `TEMPLATE`: metadata, default parameters, monitors, notes, and suggested
  analyses.
- `build(**params)`: returns the Tidy3D object using defaults from
  `TEMPLATE["parameters"]`, with keyword overrides. A template never builds at
  import time: the working file assigns the object at module level (Workflow,
  step 5).

Unknown parameter names should fail fast with `ValueError`.

Active-device templates (category "Active Devices") run in stages. Most of them
(a heat or charge stage, then optics) add:

- `STAGES`: the stage order, for example `("heat", "optics")` or
  `("charge", "optics")`. `build(**params)` returns the first stage.
- `optical_stage(tcad_data=None, optical_sim=None, **params)`: returns
  `{bias_or_power: td.ModeSimulation}` with perturbed media on one pinned grid.
  `tcad_data=None` gives the unperturbed reference, to check before any paid
  run. `optical_sim=` makes the user's own mode simulation, or a passive
  template such as `rib_waveguide_mode`, the optical stage. Solve the entries
  in the cloud as one `td.web.Batch`, after a batch estimate and consent;
  use `run_local()` only when the user asks for a local solve. The batch
  names its result files by task id, not by key: the `active-devices`
  skill's coupling guide (section A3) shows how a later process reopens them.
- `figures_of_merit(...)`: named metrics with units from the solved data.
- `VALIDATION`: a list of entries, each with `metric`, `expected` (a number),
  `rel_tol` (a positive fraction of `expected`), `params` and `source`. Two
  keys are optional: `bias_V`, the bias in V that the value belongs to, and
  `target_bias`, an argument to pass to `figures_of_merit`. Bounds, literature
  ranges and formulas belong in `suggested_analyses`, not in `VALIDATION`.
  Each entry's `params` override the defaults: build with
  `build(**entry["params"])`, and pass the same `params` to the later stages,
  before you compare.

Exceptions:

- `ge_waveguide_photodetector`: `STAGES = ("optics", "charge")`. `build()`
  returns the FDTD `td.Simulation`; the second stage is
  `charge_stage(optical_data=None, **params)`, run once dark and once bright.
  It has no `optical_stage`, and its `figures_of_merit` takes device totals
  (A, W, 1/s) as keywords. Its notes give the run recipe.
- `transient_heater_response`: one stage, `("heat",)`, no `optical_stage`;
  `figures_of_merit(times, delta_T)` reads the temperature trace.
- `pn_small_signal_bandwidth`: one stage, `("charge",)` with small-signal AC,
  no `optical_stage`; `figures_of_merit` takes the frequencies and the
  admittance.

Each billed stage (heat, charge, FDTD, and the mode solves of the optical
stage, which run in the cloud by default) needs its own cost estimate and
consent. A heat or charge stage runs a mesh step and then a solve step (the
`active-devices` skill's mesh workflow saves the mesh and lets the solve reuse
it); for a
charge solve, ask with the typical and the maximum cost in the question
(flexagent skill, Cloud Runs), and report the billed cost after the run. Read
`device_characteristics.dc_convergence` at every bias before you use a charge
result: a bias that did not converge is not a result, and every `VALIDATION`
value of a charge template comes from a run in which every bias converged. The
`active-devices` skill explains the estimates, the convergence checks, the
physics, the chains and the pitfalls. Active templates need tidy3d 2.13 or
later. The charge templates' `VALIDATION` values come from tidy3d 2.13.0 runs
on the direct linear solver, the charge default.
