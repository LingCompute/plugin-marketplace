---
name: active-devices
description: "Tidy3D HEAT/CHARGE: heaters, PN/PIN/MOS/ring/Pockels modulators, detectors, thermal/voltage index change. Not passive/invdes."
---

# Tidy3D active devices

**Read this whole file before you act.** Some hosts cut long files when they load them. If yours shows only part of this file, or says the output was truncated, read the missing lines before you continue.

An **active device** changes its optical behavior when you supply energy: heat, a voltage, or a current. Examples: a heater that shifts a phase, a PN junction that modulates light, a germanium photodiode that turns light into current.

Tidy3D models these devices with a **chain of solvers**:

1. A **heat or charge simulation** (`td.HeatChargeSimulation`) of the device cross-section gives the temperature, or the electron and hole densities.
2. A **perturbation medium** (`td.PerturbationMedium`) turns those fields into a change of the optical index. `perturbed_mediums_copy(...)` applies it.
3. An **optical solve** (mode solver, FDTD, or EME) of the changed structure gives the new effective index and loss.
4. **Figures of merit** follow: P_pi, V_pi*L, loss, capacitance, bandwidth, responsivity.

A photodetector runs the chain in the other direction: optical absorption, then carrier generation, then a charge simulation.

## What Tidy3D can do

This skill describes tidy3d 2.13.0. Check `td.__version__`: on 2.12, read `references/limits.md`, "On 2.12", before you use a feature, setting or result that this skill describes.

Status codes: **DIRECT** means a Tidy3D feature computes it. **WORKAROUND** means Tidy3D features plus a documented manual step. **NOT SUPPORTED** means: say so plainly and offer an estimate.

| Device | Status | Chain |
|---|---|---|
| Thermo-optic heater: steady, transient, crosstalk | DIRECT | Heat -> temperature -> perturbation -> mode solver |
| Depletion PN modulator (MZM) | DIRECT: delta n_eff, loss, C(V), V_pi*L, small-signal admittance and capacitance per bias. RC bandwidth: WORKAROUND (circuit fit) | Charge -> carriers -> free-carrier model -> mode solver. Small-signal AC -> R, C |
| Injection PIN phase shifter, VOA | DIRECT for DC, also with self-heating. Speed: WORKAROUND (lifetime estimate) | Charge (forward bias) -> carriers -> mode solver |
| MOS capacitor (SISCAP) | DIRECT: a silicon-insulator-silicon layout, or a metal gate referenced to its work function | Charge (accumulation) -> carriers -> mode solver |
| Ring modulator, ring tuning | WORKAROUND | Cross-section delta n_eff with bend radius -> analytic ring response |
| Ge photodetector, avalanche photodiode | Absorption, optical generation, dark and bright current, avalanche gain: DIRECT. Frequency response: DIRECT by small-signal AC with a generation, which includes carrier transit and the device's own RC. A load resistance is added with one formula (`references/metrics.md`) | Optics -> optical generation -> Charge |
| Electro-absorption (Franz-Keldysh) | WORKAROUND (user absorption model) | Charge -> electric field -> absorption map -> mode solver |
| Pockels and DC Kerr (thin-film LN, BTO) | DIRECT through `ElectroOpticPerturbation` when the cross-section already holds a semiconductor, such as the silicon handle under the film: a charge run without one is rejected. Do not add one the device lacks. No template. With no semiconductor: WORKAROUND with RF electrode tools or an analytic estimate | Charge -> static electric field -> electro-optic perturbation -> mode solver |
| Optical Kerr, two-photon and free-carrier absorption at high power | DIRECT in FDTD only | `NonlinearSpec` |
| Quantum-well effects (QCSE), lasers, gain, SOAs, time-domain (transient) charge | NOT SUPPORTED | Analytic estimates only |

Details per device: `references/devices/`. Limits, workarounds and the 2.12 differences: `references/limits.md`.

## Talk to the user at their level

- When the request has no numbers, or asks how something works, start with the idea in brief (the mechanism in a few plain sentences), then offer the simulation.
- When the request is specific (a geometry, a target V_pi*L, a bias range), go straight to numbers, trade-offs and design rules.
- Always state your assumptions: wavelength, temperature, bias, length, doping, materials.
- Before you quote a typical value (P_pi, time constant, V_pi*L, loss, capacitance, responsivity), read the typical-range table in the device file and give its value with the source. Never quote a typical value from memory.
- Check every result against an analytic estimate and the typical ranges in the device file. A result far outside the range is a bug until you explain it.

## Workflow

1. **Understand the request.** Device class, target metrics, wavelength, platform (SOI thickness, cladding), and bias or power range. Ask only for facts that change the device.
2. **Template first.** When the `device-template-library` skill is available, read its catalog (`active_devices/*`) and start from the closest template (list in "Templates" below).
3. **Build the chain.** Use `references/coupling.md` for the code and `references/api.md` for classes and units. Use a 2D cross-section unless the device needs 3D. When the editor tools are listed, show each heat or charge setup in the setup viewer (editor-integration skill) and check it there before you offer the mesh or a solve: the electrodes and their voltage tags, the boundary conditions, and the Doping view (`viewer_cross_section` with `colour="doping"`). Draw a Line Cut across the junction (`line_cut`) and read the junction position and the highest doping from the answer's notes. Capture what you check.
4. **Make an existing simulation active** (the user's own FDTD or mode simulation, or a passive template such as `rib_waveguide_mode`, `strip_waveguide_mode`, `ring_resonator`, `mzi_fdtd`):
   - Check that the heat or charge cross-section uses the same coordinates and the same plane as the optical one.
   - Swap each index-changing material for a **bare** `PerturbationMedium`.
   - Pin the optical grid, so the reference and the perturbed runs share it.
   - `Simulation` and `Scene` have `perturbed_mediums_copy`. For `ModeSimulation` and `EMESimulation` use `sim.scene.perturbed_mediums_copy(...)`, then `sim.updated_copy(structures=...)`.
5. **Offer the mesh.** The cloud meshes a heat or charge setup before it solves it. Offer a mesh run (`references/mesh.md`) when the setup is finished, when the user asks what the solve will cost (a solve cannot be estimated before its mesh exists), and when the user wants to see the mesh. The run is billed (0.025 FC for a 2D cross-section). It saves `<setup name>.mesh.hdf5` next to the setup, and the solve reuses that mesh through `parent_tasks`. When the run returns, show the mesh in the setup viewer without being asked (`references/mesh.md`, "Show and report it"). After any change to a setup that has a mesh file, check whether the mesh still fits and tell the user when it is out of date.
6. **Cost gate.** Every solve is billed: estimate it, then run it only after the user's yes or their own run policy (flexagent skill, Cloud Runs). A heat or charge solve can be estimated only after its mesh exists (step 5), with `parent_tasks`. A charge estimate has a **typical** and a **maximum** cost: both go in the consent question (flexagent skill, Cloud Runs). The maximum is a ceiling: it assumes that every DC solve runs to its nonlinear iteration limit (`max_pseudo_steps`), and with `linear_solver="iterative"` that every linear solve also runs to its limits (`preconditioner_iterations` and `max_iters`). The bill follows the work the solver actually does: it stays below the maximum and can land on either side of the typical (measured from 0.23 to 1.0 times the typical with the default direct solver, and from 1.05 to 2.4 times with `linear_solver="iterative"`). Never lower solver limits to shrink the maximum: that starves the solver and costs convergence. `estimate_cost()` returns only the maximum, and its log prints both. Send the mode simulations of one optical stage as one `td.web.Batch`, with one estimate and one consent. After the yes, start the estimated job or batch by its task id, never a new upload, and wait for it as the flexagent skill says. After the run, report `web.real_cost(...)`: a billed 0.0 means "not recorded yet", not "free". Details: `references/api.md`.
7. **Solve and compute metrics.** Read `dc_convergence` at every bias first (rule 9), then use `references/metrics.md`. When the editor tools are listed, follow the editor-integration skill. An active-device run is a run of chained stages, so put its figures of merit in the study dashboard without asking: each with its conditions and its check (step 8), plus its main curve (for example delta n_eff or phase against bias or power, C-V, I-V). Plot an I-V as abs(I) on a log axis, a C-V also as 1/C^2, and a C(f) on a y range that shows a flat curve as flat (`references/metrics.md`). Give the key numbers in the conversation too.
8. **Check.** Compare with the analytic estimate, the typical range, and the validation targets in `references/examples.md`. Compare with a target only at the same wavelength, doping, bias range and geometry: the free-carrier index change depends on wavelength, so a V_pi*L at 1310 nm is not the 1550 nm value. Report each metric with its conditions.

## Rules

1. Never wrap a `PerturbationMedium` in a `MultiPhysicsMedium` when you call `perturbed_mediums_copy`. The wrapped medium is silently left unchanged (tidy3d 2.11.2 to 2.13). Unwrap first: `structure.updated_copy(medium=structure.medium.optical)`. Then check that the permittivity changed.
2. Germanium at 1550 nm: the default library variant and `Palik_LowLoss` are almost lossless there, and `Palik_Lossy` is outside its valid range. Use `td.material_library["Ge"]["Nunley"]` (about 2100 /cm) or measured Ge-on-Si data. No built-in fit includes the strain of Ge grown on Si.
3. Reverse bias means the N side is positive relative to the P side. A depletion modulator works in reverse bias, an injection (PIN) device in forward bias.
4. Units: doping and carrier densities in cm^-3, lengths in um, thermal conductivity in W/(um*K) (use `SolidMedium.from_si_units`), `HeatSource.rate` in W/um^3, generation rate in 1/(cm^3*s) (use `DistributedGeneration.from_rate_um3`). 2D results are per um of device length.
5. Pin the optical grid when you compare a perturbed and a reference solve, and build the reference through the same perturbation path. An automatic grid can fake a delta n_eff larger than the real one.
6. Select one bias or one power before perturbing: `.sel(voltage=v)`. Unstructured monitor data uses the coordinate `voltage`, device characteristics use `v`.
7. A capacitance monitor needs at least two bias points. The DC capacitance at a bias is the central difference of the charge over its two neighbours in the bias list (the first and last bias use their one neighbour), so give a C-V a uniform bias grid with one extra step beyond each end of the window you report. Small-signal AC runs only at the last DC bias unless you set `at_voltages`, and every `at_voltages` entry must be a bias of the DC sweep. On the direct solver a small-signal solve that does not fit in memory is skipped with a warning: check `device_characteristics.ac_analysis_skipped` before reading any `ac_*` field (`references/api.md`, "Monitors and results"). On heterojunction devices take the capacitance from small-signal AC (`references/metrics.md`).
8. Fine charge meshes need `relative_min_dl=0`, otherwise the smallest cell is clamped to a fraction of the domain size. Resolve junctions, heterointerfaces, depletion edges and gate oxides at the nm scale. In a 2D setup keep every refinement no finer than about `dl_interface`/25 (`references/mesh.md`).
9. Charge convergence. `ChargeToleranceSpec.rel_tol` (default 1e-10) is the convergence test: never loosen it. `max_pseudo_steps` (default 60) is the nonlinear iteration budget of each bias. A charge run uses the direct linear solver by default (`linear_solver` on the `HeatChargeSimulation`). `max_iters`, `preconditioner_iterations` and `linear_rel_tol` apply only to the DC solve with `linear_solver="iterative"`, the option for a run that is rejected as too large for the direct solver. Read `device_characteristics.dc_convergence` at every bias (`converged`, `n_iters`, `residual_history`): a bias that did not converge is not a result, and small-signal and C-V values at or next to it must not be used. A missing `dc_convergence` means unknown, not converged. When a current is small, offer a rerun of the biases that matter at `rel_tol` two decades tighter (a new billed solve: estimate it and ask): a dark or reverse current that is not zero at 0 V, or that changes sign between biases, is solver noise. When a bias fails, use a finer bias list and an nm mesh at junctions and heterointerfaces. When the first bias, or a single bias, fails, lower `convergence_dv`, the step by which the solver ramps up to it from 0 V. A run set to `linear_solver="iterative"` by choice can also return to the direct solver. A run that the direct solver rejected as too large stays on the iterative solver: tighten `linear_rel_tol`, raise `max_iters` or `preconditioner_iterations`, or reduce the mesh. Raise `max_pseudo_steps` only for a bias whose `residual_history` was still decreasing at its last iteration. A bias whose residual stopped decreasing above `rel_tol` needs a finer bias list or a finer mesh. Each of these is a new billed run, and raising a limit raises its maximum estimate. Never prescribe CFL or ramp settings (`cfl_number`, `cfl_min`, `ramp_up_iters`): tidy3d warns when `max_pseudo_steps`, `cfl_number`, `cfl_min` or `preconditioner_iterations` differ from their defaults. These settings, `linear_solver` and `dc_convergence` belong to the accelerated solver, the default: keep `use_accelerated_solver` at its default. Details: `references/api.md`, "Convergence".
10. Heat boundary conditions belong on solid faces. Anchor the steady problem with a `TemperatureBC` at the heat sink (usually the bottom of the Si wafer). The heat equation is not solved in fluid regions, and the side walls are insulating by default, so make the domain wide enough.
11. Perturbing with unstructured heat or charge data needs the `vtk` package (`pip install "tidy3d[vtk]"`).
12. Use free-carrier coefficients for the operating wavelength: `td.NedeljkovicSorefMashanovich(ref_freq=f0)` (silicon, 1.3-14 um).
13. Report differences, not absolute values: delta n_eff = n_eff(V) - n_eff(V_ref), both from the same path and grid. State the bias, wavelength, length and temperature with every metric.
14. Mesh, estimate and solve commands reach the Tidy3D cloud and need network access. When your host says network access is restricted (Codex's default on a local install), request to run each such command outside the sandbox from the start: a first attempt inside the sandbox only fails. If Codex refuses that request (its approval policy rejects it), stop and tell the user: run `/permissions`, choose "Ask for approval", then say continue.
15. Put every charge contact on its metal structure with `StructureBoundary`, never with `StructureStructureInterface`. Contacts are ideal (no contact resistance: add it analytically). Set `electron_affinity` on every semiconductor whenever a second semiconductor material, a metal gate on an insulator, or a contact on a metal with a `work_function` (every library metal) is present. Media of one material (split n and p silicon, a polysilicon gate over silicon) may leave it unset together when no metal sets a `work_function`: they share one reference. A metal that touches a semiconductor needs a contact or an `InsulatingBC`. More setup rules: `references/api.md`, "Setup rules".

## Templates

The `device-template-library` skill lists these templates in its catalog, category "Active Devices":
`metal_heater_phase_shifter`, `heater_thermal_crosstalk`, `transient_heater_response`, `thermo_optic_ring_tuning`, `doped_si_heater_phase_shifter`, `pn_junction_modulator`, `pin_phase_shifter`, `depletion_ring_modulator`, `moscap_phase_shifter`, `pn_small_signal_bandwidth`, `ge_waveguide_photodetector` (optics, then charge: a lateral PIN inside the Ge, and `references/devices/photodetectors.md` says why).

How to use their contract (read each template's docstrings for the exact arguments):

- `build(**params)` returns the first stage, a `HeatChargeSimulation` (the Ge photodetector: an FDTD `Simulation`). It is billed when run.
- `optical_stage(tcad_data=None, optical_sim=None, **params)` returns `{bias_or_power: ModeSimulation}` with perturbed media on a pinned grid. With `tcad_data=None` it returns the unperturbed reference: inspect it before any paid run. Pass `optical_sim=` to make your own simulation active (workflow step 4). Solve the entries in the cloud as one `td.web.Batch` after a batch estimate and consent (billed, with subpixel averaging). Use `run_local()` only when the user asks for a local solve.
- `figures_of_merit(...)` returns named metrics with units.
- `VALIDATION` lists expected values (numbers), tolerances and sources. Each entry's `params` override the defaults: build with `build(**entry["params"])`, and pass the same `params` to the later stages, before you compare.
- Three templates have no `optical_stage`: `ge_waveguide_photodetector` (optics first, then `charge_stage`, with the run recipe in its notes), `transient_heater_response` (one heat stage) and `pn_small_signal_bandwidth` (one charge stage). The device-template-library Template Contract lists these exceptions.

## References

- `references/coupling.md`: both chains with verified code, grid pinning, per-bias selection, the ModeSimulation route.
- `references/api.md`: classes, fields, units, boundary placement, grids, monitors, analyses, version notes.
- `references/mesh.md`: when to offer the mesh run, the mesher code, the mesh file, whether a mesh still fits, reuse in the solve.
- `references/metrics.md`: each figure of merit, its formula, and the Tidy3D data that gives it.
- `references/materials.md`: constants with sources and conditions.
- `references/examples.md`: official notebooks, their published numbers, outdated patterns to avoid.
- `references/devices/thermo-optic.md`, `carrier-modulators.md`, `ring-modulators.md`, `photodetectors.md`, `electro-absorption.md`, `electro-optic.md`, `nonlinear-parasitics.md`.
- `references/limits.md`: what is not supported, the workarounds, and what differs on 2.12.

## Boundaries

- Use the flexagent skill for general simulation building and debugging, and for every cloud action.
- Use the editor-integration skill to show setups, results and dashboards.
- Inverse design and autonomous design loops are out of scope: use the `inversedesign` or `autodesign` skills.
- The installed Tidy3D package and its documentation are authoritative for API behavior. Verify code against them.
- Maintainer of this skill: the Flexcompute Tidy3D team.
