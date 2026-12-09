# Limits, workarounds, and the 2.12 differences

Never promise what Tidy3D cannot do. When a request falls here, say so plainly, explain why in one or two sentences, and offer the closest valid alternative: a workaround chain, a passive simulation plus an analytic estimate, or a measurement-based value.

This file describes tidy3d 2.13.0. Check `td.__version__`. On 2.12, read "On 2.12" at the end of this file before you use a feature, setting or result that this skill describes: that section holds every 2.12 difference of the skill.

## Not supported

| Request | Why | Offer instead |
|---|---|---|
| Quantum-well modulators (QCSE), quantum-well lasers | No subband or exciton physics. | Franz-Keldysh workaround for bulk GeSi (`devices/electro-absorption.md`). Analytic estimates. |
| Lasers, optical gain, SOAs as active devices | No gain-carrier coupling, rate equations or spontaneous emission. A fixed gain (`allow_gain=True`) exists, but gain simulations are unstable, are likely to diverge, and are billed even when they diverge. | Passive cavity design: modes, Q, confinement factor, mirror loss. Analytic threshold g_th Gamma = alpha_i + alpha_m. |
| Time-domain drift-diffusion: eye diagrams, large-signal switching, carrier lifetime dynamics, a photodetector's impulse response | Only steady DC and small-signal AC charge analyses exist. | Small-signal AC for C(V), G and RC bandwidth. The small-signal photocurrent against frequency (`ac_photocurrent_voltage`). Lifetime estimates (f about 1/(2 pi tau)). |
| Self-consistent optics <-> heat/charge | Coupling is one-way. | Iterate by hand (optics -> heat source -> heat -> perturbation -> optics) and check convergence. |
| A built-in electro-absorption medium | `PerturbationMedium` has no field-dependent absorption model. | The workaround chain in `devices/electro-absorption.md`. |
| Interface traps | No interface-trap class. `SurfaceRecombinationBC` adds a recombination flux and a fixed charge `Q_f`, with no trap charge that follows the bias and no interface-trap capacitance in small-signal AC. | Say so. Fit lifetimes, recombination velocities or `Q_f` to measurements. |
| Contact resistance | Contacts are ideal ohmic or Schottky contacts. | Add the contact resistance analytically in series. |
| Tunneling through a heterojunction barrier | A heterojunction carries thermionic emission only. | Say so. A layout that does not rely on carriers crossing the barrier (for Ge on Si, see `devices/photodetectors.md`). |
| An all-insulator electrostatics problem as a charge run (for example metal electrodes on thin-film LN only) | A charge simulation needs at least one `SemiconductorMedium` and at least one `VoltageBC`. | When the device has a semiconductor, such as the silicon handle under a thin film, include it with its own contact. Electrodes on an insulator are then gates: set `work_function` on the metal and `electron_affinity` on every semiconductor. A device with no semiconductor at all: the RF electrode route or an analytic estimate (`devices/electro-optic.md`). Do not add a semiconductor the device does not have. |

## Workarounds (Tidy3D features plus a manual step)

| Device | Manual step |
|---|---|
| Ring modulator, ring tuning | Cross-section delta n_eff (bend radius) + analytic ring response. A 3D ring with a carrier map needs a hand-built custom medium in ring coordinates and is costly. |
| RC bandwidth | Small-signal admittance (`ac_admittance_voltage`) + circuit fit (R_s, C_j), `references/metrics.md` |
| Franz-Keldysh EAM | Charge field -> user absorption model -> `CustomMedium` |
| Graphene modulators | `td.Graphene(gamma, mu_c, temp, scaling).medium` on a zero-thickness sheet in FDTD for a given chemical potential. Gate voltage -> chemical potential from an analytic capacitor model. Graphene is not a charge-solver material. |
| Traveling-wave electrode response | Junction R and C from charge runs feed an RF or analytic transmission-line model. A full electro-optic S21 is not one simulation. |
| Free-carrier effects in materials other than Si | `CustomChargePerturbation` or `LinearChargePerturbation` tables from published coefficients |

## Cost reminders

- Prefer 2D cross-sections and mode solves over 3D FDTD: the mode route gives V_pi*L for a fraction of the cost (the full-MZI FDTD section of the official MachZehnderModulator notebook costs over 15 FlexCredits by its own statement, and the official ring-heater notebook more than 10 FlexCredits).
- A charge solve's bill follows the work the solver does. It stays below the maximum estimate and can land on either side of the typical one. The maximum is a ceiling over every iteration limit at every DC solve. Do not lower solver limits to shrink it.
- Every billed run needs an estimate and consent (flexagent Cloud Runs rules).

## On 2.12

The other files of this skill describe 2.13.0 and do not mark what differs on 2.12. This section holds every difference. On 2.12, read all of it before you use a feature, setting or result from those files.

### Not on 2.12

These names do not exist on 2.12. Do not use them there, and do not promise what they compute.

- Solver settings: `linear_solver` on the `HeatChargeSimulation` (the accelerated DC solve is always iterative, and the small-signal solve direct) and `ChargeToleranceSpec.linear_rel_tol` (the linear tolerance is fixed at 1e-2).
- Analyses: a `SpatialDataArray` as the `temperature` of `SteadyChargeDCAnalysis`, which prescribes a lattice temperature field (2.12 solves only self-heating), and as the `initial_temperature` of `UnsteadyHeatAnalysis` (2.12 takes only a scalar). For a turn-off curve use the superposition in `devices/thermo-optic.md`, "Pitfalls".
- Media and models: `AnisotropicPermittivity`, `AlloyMobility`, velocity saturation (`field_dependence` with `CanaliFieldDependence` or `TransferredElectronFieldDependence`), surface mobility (`surface_dependence` with `LombardiSurfaceDependence`), the quasi-Fermi-gradient driving forces (`driving_force="quasi_fermi_gradient"` and the impact-ionization `formulation="GradQuasiFermi"`), incomplete ionization (`donor_ionization` and `acceptor_ionization` with `PearsonBardeenIonization`, `AltermattSchenkIonization` or `MultiSiteIonization`), and `td.charge_material_library`.
- Trap-assisted tunneling (`HurkxTrapAssistedTunneling` as the `field_enhancement` of SRH). A Ge photodetector or the GeSiElectroAbsorptionModulator setup on 2.12 has none of trap-assisted tunneling, velocity saturation or the quasi-Fermi forces: say so, and note that the dark current then lacks its trap-assisted tunneling part. Electron affinities exist on 2.12: keep them on both semiconductors.
- Perturbations: `ElectroOpticPerturbation` (the `electro_optic_spec` of a perturbation medium, for Pockels and DC Kerr), and the `electric_field=` and `downsample_dl=` arguments of `perturbed_mediums_copy`.
- Boundary conditions: `CurrentBC` in a charge run (2.12 takes it in Conduction only) and `HeterojunctionSurfaceShockleyReedHallRecombination`.
- Grids: `AutoUnstructuredGrid`.
- Monitors: `SteadyGenerationRecombinationMonitor`, `SteadyDopingMonitor` (check the doping with `scene.plot_structures_property(z=0, property="doping")` instead) and `SelfHeatingMonitor`.
- Results: `dc_convergence.cfl_history`, `ac_admittance_voltage`, `ac_capacitance_voltage`, `ac_photocurrent_voltage` (2.12 returns no optical small-signal current), `DeviceCharacteristics.ac_analysis_skipped` with the skipped small-signal solve it reports, and the built-in optical generation (`FieldStructureMonitor` with `SimulationData.optical_generation`, `ModeStructureMonitor` with `ModeSimulationData.optical_generation`, whose `.distributed_generation` feeds the charge run).

### What needs a workaround on 2.12

| Device or task | 2.13 | On 2.12 |
|---|---|---|
| Photogeneration | `FieldStructureMonitor` + `SimulationData.optical_generation(...)`, or `ModeStructureMonitor` + `ModeSimulationData.optical_generation(...)`. Its `.distributed_generation` goes into the charge media. | p_abs from the mode fields -> g -> `DistributedGeneration`: the route by hand at the end of `coupling.md`, chain C. |
| Photodiode frequency response | An SSAC run with a `DistributedGeneration` returns `ac_photocurrent_voltage`, the short-circuit response with carrier transit and the device's own RC (`references/api.md`). A load is added with one formula (`references/metrics.md`) | Not available. Only an analytic estimate of f_T and f_RC (`references/metrics.md`, "Photodetectors"). |
| Small-signal admittance and capacitance | `ac_admittance_voltage` and `ac_capacitance_voltage`. `ac_current_voltage` has the documented passive terminal convention (`references/api.md`, "Monitors and results") | By hand: Y = `ac_current_voltage` / amplitude, G = Re(Y) and C = Im(Y) / (2 pi f). The current has the same sign convention as on 2.13, which 2.12 does not document. |
| Library charge materials | `td.charge_material_library`: Si, Ge, GaAs and InP with `electron_affinity`, insulators, and metals with a `work_function` (`references/materials.md`) | `td.material_library["cSi"].variants["Si_MultiPhysics"].medium.charge` is the only library material with a charge model. Build Ge, InP and every other semiconductor as a `SemiconductorMedium` by hand from sourced values, and state the source of each value. For Ge take the values of `materials.md`, "Germanium", which the 2.13 library's `LowField` variant also holds. |
| Pockels and DC Kerr (LN, BTO, organic) | With a semiconductor in the cross-section (see "Not supported"): charge run for the static field (`SteadyElectricFieldMonitor`) -> `PerturbationMedium(electro_optic_spec=ElectroOpticPerturbation(...))` -> `perturbed_mediums_copy(electric_field=...)` -> mode solver. An anisotropic film takes `AnisotropicPermittivity` in its charge medium: keep the default direct linear solver for it. No template. Details: `devices/electro-optic.md`. | RF field per volt -> delta n -> `CustomAnisotropicMedium` -> optical mode: the RF route of `devices/electro-optic.md` and of the TFLNTidy3d and SiliconOrganicHybrid notebooks. Needs RF tools that are not installed by default and may need an RF license. BTO's dominant coefficient (r42) is off-diagonal, so a diagonal `CustomAnisotropicMedium` only approximates it. |
| Metal gate on oxide (MOS) | Referenced to the metal's `work_function` | The flat-band voltage is shifted: use a silicon-insulator-silicon layout, or correct the bias axis and say so. |

### Known issues fixed in 2.13

2.12 has each of these issues. They are fixed in 2.13.0. Each item says what to do on 2.12.

- A spatially varying `HeatSource.rate` may be ignored. Check it against a uniform source with the same total power.
- Doping can be dropped on layer faces that are not exact in single precision (for example +-0.11 um of a 220 nm layer), and on a contact or a semiconductor boundary, which can turn an ohmic contact into a barrier. Extend doping boxes beyond the faces.
- A heat boundary condition placed where no solid exists is silently dropped. An unanchored steady solve can return non-physical values with a successful status.
- Metals take no part in the heat solve: their faces with other solids are adiabatic. Put a `TemperatureBC` or `ConvectionBC` on a metal face where heat should leave.
- In a self-heating charge run, a solid without a charge medium is not rejected at validation: the run fails in the cloud with an internal solver error. Give every solid a charge medium.
- The coupled heat step of a self-heating run uses the Joule heat of unconverged drift-diffusion iterates: a zero-bias test ended unconverged at 599 to 898 K (measured). A temperature at an unconverged bias is not a result.
- Field-driven impact ionization often fails to converge at heavily doped junctions, so avalanche sweeps do not converge in practice: the 2.12 AvalanchePhotodiode notebook converged 0 of 15 biases (measured). Use 2.13 for an avalanche photodiode.
- DC sweeps into strong inversion, where the minority carriers have no contact of their own, can stop short of thermal equilibrium while reporting convergence, and an inversion bias can report converged with a wrong surface potential (106 mV high in one measured MOS case). A reproduced SISCAP gave a deep-depletion C-V (measured).
- `fermi_dirac=True` with Slotboom narrowing (library silicon has it) counts the degeneracy twice, and contacts sit up to half the local narrowing off the applied bias. In a measured PIN case the Fermi-Dirac currents differed from Boltzmann by -5.5 to -36 % on 2.12, and by -1.4 to +0.15 % on 2.13. Run with `fermi_dirac=False` on 2.12.
- Two media of one material with different doping give a wrong current where they meet under band-gap narrowing, even when their narrowing models match. Keep one medium with both doping lists there.
- 2D charge runs in an x-z or y-z plane on the accelerated solver drop the z components of E and J, which lie in the simulation plane. Put the cross-section in the x-y plane.
- `device_characteristics.steady_dc_electron_capacitance` has the opposite sign of the hole capacitance (+0.4291 against -0.4291 fF/um in one run), so their average cancels and their difference doubles. Read C_e and C_h from the `SteadyCapacitanceMonitor`, which has the convention of `references/api.md` on every version.
- `SurfaceRecombinationBC` is rejected on an interface whose two sides both take part in the charge solve (Si/SiO2, Ge/Si, Ge/oxide).
- A `TemperatureMonitor` in an isothermal charge simulation reports 0 K.
- The transient-heat "excessive simulation time" warning fires for realistic runs. It comes from a unit bug: ignore it.
- Resampled carrier data that still carries `voltage` fails in `perturbed_mediums_copy` with "no attribute 'sel_inside'". Drop the dimension with `td.SpatialDataArray(resampled.squeeze("voltage", drop=True))` (`coupling.md`, B2).
- `device_characteristics.steady_dc_electron_capacitance` and `steady_dc_hole_capacitance` leave out every bias whose two difference points lie 1 mV or less apart. Select C by voltage, not by position.
- Docstrings: the DC capacitance docstring gives a forward difference, but the code takes the same central difference as 2.13. The `max_iters` docstring calls it the maximum number of iterations, and the `n_iters` docstring says it equals the cap if `max_iters` was hit: on the accelerated solver `max_iters` limits each iterative linear solve, and the cap of `n_iters` is `max_pseudo_steps`. The `steady_dc_resistance_voltage` docstring says to multiply a 2D resistance by the device length: divide it.

Not fixed in 2.13: `perturbed_mediums_copy` silently skips a `PerturbationMedium` wrapped in a `MultiPhysicsMedium` (rule 1 in SKILL.md).

### What changes in 2.13 for a setup that also runs on 2.12

Besides the fixes above, these changes can move the charge results of an unchanged setup:

- Charge runs use the direct linear solver by default (`references/api.md`, "Convergence"). On 2.12 the accelerated DC solve is always iterative, and the small-signal solve direct. Iteration counts and the cost can change: a direct solve is billed by its factorizations, an iterative one by its linear iterations.
- Doping on contact and semiconductor boundaries is applied.
- The default lower bound of the adaptive CFL (`ChargeToleranceSpec.cfl_min=None`) is 1. On 2.12 it is `cfl_number * 1e-6` (1000 with the default `cfl_number`), and the CFL controller differs too. Iteration counts, and with them the charge cost, can change. Do not set it yourself.
- Library silicon electron mobility (Caughey-Thomas `mu`) is 1417 cm^2/(V*s), and 1471 on 2.12. It is up to 3.7 % lower in lightly doped silicon on 2.13, and so are the currents and conductances that electrons set. Rerun a 2.12 reference before you compare.
- A metal gate on oxide follows its work function, and the setup needs `work_function` on the metal and `electron_affinity` on every semiconductor.
- Impact ionization takes its driving force within one material: the default `formulation="PQ"` projects the conduction-band-edge gradient on the carrier current. On 2.12 both formulations, `"PQ"` and `"Selberherr"`, use the electric field (its magnitude, or its projection on the current), so a band offset acts as a false driving force at a heterojunction.
- A single bias, and the voltages of the contacts that are not swept, are reached from 0 V in steps of at most `convergence_dv`. On 2.12 they are applied straight from equilibrium and can fail where the same bias converges at the end of a sweep: add intermediate voltages there. A 2.12 sweep already starts at 0 V with `convergence_dv` steps. A high single bias that failed on 2.12 can converge on 2.13.
- A contact on a metal with a `work_function` holds the faces of that metal on an insulator at V - (W - chi_ref), and needs `electron_affinity` on every semiconductor (`references/api.md`, "Validation rules that bite"). On 2.12 a `work_function` is used only by a Schottky contact, and those faces follow the contact's semiconductor faces. Unset the metal's `work_function` to reproduce a 2.12 result.
- A metal that touches a semiconductor needs a `VoltageBC`, `CurrentBC` or `InsulatingBC`, and a metal that reaches only insulators floats with zero net charge. On 2.12 a metal with no charge condition is a zero-flux hole: give it an `InsulatingBC` to reproduce a 2.12 result.
