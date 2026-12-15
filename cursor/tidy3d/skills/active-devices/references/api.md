# Tidy3D API for active devices

**Read this whole file before you act.** Some hosts cut long files when they load them. If yours shows only part of this file, or says the output was truncated, read the missing lines before you continue.

Checked against tidy3d 2.13.0. Verify against the installed version (`td.__version__`) before you write durable code. On 2.12, read `references/limits.md`, "On 2.12", first.

## Concepts

- **Heat**: steady or transient heat conduction. The solver finds the temperature T (K) from -div(k grad T) = q, with k the thermal conductivity and q the heat rate per volume.
- **Conduction**: steady current in conductors, div(sigma grad psi) = 0. Its main use is Joule heating that feeds Heat.
- **Charge**: the semiconductor **drift-diffusion** model. It solves Poisson's equation for the potential plus continuity equations for electrons and holes. It gives carrier densities, current-voltage (I-V) and capacitance-voltage (C-V) curves, and small-signal AC admittance.
- **Unstructured mesh**: triangles in 2D, tetrahedra in 3D. Results come back as `TriangularGridDataset` or `TetrahedralGridDataset`, not Cartesian arrays.

## Units

| Quantity | Field | Unit |
|---|---|---|
| Lengths, mesh sizes | `size`, `dl`, `dl_interface` | um |
| Thermal conductivity | `SolidMedium.conductivity` | W/(um*K) (1 W/(m*K) = 1e-6) |
| Specific heat (solid) | `SolidMedium.capacity` | J/(kg*K) (SI) |
| Mass density | `SolidMedium.density` | kg/um^3 (Si: 2.33e-15) |
| Heat rate | `HeatSource.rate` | W/um^3 |
| Heat flux | `HeatFluxBC.flux` | W/um^2 |
| Heat transfer coefficient | `ConvectionBC.transfer_coeff` | W/(um^2*K) (10 W/(m^2*K) = 1e-11) |
| Electrical conductivity | `ChargeConductorMedium.conductivity` | S/um (Al 3.5e7 S/m = 35 S/um) |
| Doping, carrier densities, N_c, N_v | `ConstantDoping.concentration`, monitor outputs | 1/cm^3 |
| Mobility | `mu`, `mu_min` | cm^2/(V*s) |
| SRH lifetime | `tau_n`, `tau_p` | s |
| Generation rate | `DistributedGeneration.rate` | 1/(cm^3*s) |
| Fixed interface charge | `SurfaceRecombinationBC.Q_f` | C/cm^2 |
| Electric field output | `SteadyElectricFieldData.E` | V/um |
| Terminal current | `steady_dc_current_voltage`, `ac_current_voltage`, `ac_photocurrent_voltage` | A (3D), A/um (2D) |
| Small-signal admittance | `ac_admittance_voltage` | S (3D), S/um (2D) |
| Capacitance | `SteadyCapacitanceData`, `steady_dc_*_capacitance`, `ac_capacitance_voltage` | fF (3D), fF/um (2D) |
| Small-signal resistance | `steady_dc_resistance_voltage` | ohm (3D), ohm*um (2D: divide by the device length in um) |

Conversions: `SolidMedium.from_si_units(conductivity [W/(m*K)], capacity [J/(kg*K)], density [kg/m^3])`. `DistributedGeneration.from_rate_um3(gen_um3)` multiplies by 1e12. 1 fF/um = 10 pF/cm. The FDTD nonlinear models use um-based units (for example `TwoPhotonAbsorption.sigma` in um^2): do not mix them with the cm^-3 charge values.

## Simulation and analysis

`td.HeatChargeSimulation(center, size, medium, structures, sources, boundary_spec, monitors, grid_spec, analysis_spec, symmetry, linear_solver)`. One zero entry in `size` makes a 2D cross-section, and structures still need non-zero size (use `td.inf` along the invariant axis). Keep `use_accelerated_solver` at its default (`True`, the GPU solver): every charge feature in this skill needs it. `linear_solver` is `None` (default), `"direct"` or `"iterative"`. `None` selects the direct solver for a charge analysis and the iterative one for heat and conduction (section "Convergence").

The solver picks the physics from the setup:

1. A charge analysis (`SteadyChargeDCAnalysis`, `IsothermalSteadyChargeDCAnalysis`, `SSACAnalysis`, `IsothermalSSACAnalysis`) -> Charge.
2. `UnsteadyHeatAnalysis` -> transient Heat.
3. Otherwise: a heat BC or heat source -> Heat, an electric BC on structures with a `charge` medium -> Conduction. Both together -> Heat + Conduction (Joule heating through `HeatFromElectricSource`).

| Analysis | Key fields | Use |
|---|---|---|
| `UnsteadyHeatAnalysis` | `initial_temperature` (K, a scalar or a `SpatialDataArray`), `unsteady_spec=UnsteadySpec(time_step [s], total_time_steps)` | Transient heat |
| `IsothermalSteadyChargeDCAnalysis` | `temperature=300`, `tolerance_settings`, `convergence_dv`, `fermi_dirac=False` | DC charge |
| `SteadyChargeDCAnalysis` | same, but `temperature=None` solves self-heating, a `SpatialDataArray` prescribes a lattice temperature field | DC charge with self-heating: media need heat and charge parts |
| `IsothermalSSACAnalysis`, `SSACAnalysis` | DC fields + `freqs` (Hz) + `at_voltages` | Small-signal AC, with an `SSACVoltageSource` |
| `ChargeToleranceSpec` | `rel_tol=1e-10`, `max_pseudo_steps=60`, `max_iters=120`, `preconditioner_iterations=50`, `linear_rel_tol=1e-2`, `abs_tol` (not used by the accelerated solver), `cfl_number`, `cfl_min`, `ramp_up_iters` | Convergence settings (section "Convergence") |

Validation rules that bite:

- Charge needs at least two contacts (`VoltageBC`, or `CurrentBC`), at least one of them a `VoltageBC`, at least one `SemiconductorMedium`, and at least one charge monitor.
- Only one boundary entry may sweep (a voltage or current list). A Conduction-only simulation accepts no voltage list.
- `SteadyCapacitanceMonitor` needs a voltage list (section "Monitors and results").
- Every `at_voltages` entry must be a bias of the DC sweep.
- A `VoltageBC` on a metal that touches only an insulator is a gate. Its metal needs `work_function`, and every `SemiconductorMedium` needs `electron_affinity`, or the setup is rejected.
- A metal (`ChargeConductorMedium`) that touches a semiconductor needs a `VoltageBC`, `CurrentBC` or `InsulatingBC`. A metal with no boundary condition that touches the metal of a contact joins that contact. A metal that reaches only insulators and has no boundary condition floats with zero net charge.
- A contact whose metal sets `work_function` holds the faces of that metal on an insulator at V - (W - chi_ref), where chi_ref is the electron affinity of the reference semiconductor (the background medium when it is a semiconductor, otherwise the lowest-priority semiconductor structure). Every `SemiconductorMedium` then needs `electron_affinity`, or the run is rejected after the mesh step, which is billed. Every metal of `td.charge_material_library` sets `work_function`. A contact metal without one gives its insulator faces the potential of the contact's semiconductor faces.
- Heat needs a `TemperatureMonitor` and at least one solid. Steady heat needs at least one non-Neumann BC.
- Transient heat needs `capacity`, `density` and `conductivity` on every solid, and an unstructured `TemperatureMonitor`.
- A self-heating charge run needs a charge medium on every solid (use `ChargeInsulatorMedium(permittivity=...)` for an insulating solid), and each semiconductor needs a `SolidMedium` heat part as well (2.13 warns when one is missing).

`convergence_dv` (default 1 V): on the accelerated solver the first solve raises every fixed contact bias from 0 V in steps of at most this value, and warm-start points are inserted between sweep voltages that are further apart than it. A voltage sweep may also solve an extra 1 mV step before a point. None of these points appears in the output. A single voltage is therefore ramped too. A sweep is solved from 0 V upward through the positive biases, then from 0 V downward through the negative ones.

## Convergence

The charge solve runs nonlinear (Newton) iterations at each bias. Each iteration solves one linear system.

| Setting | What it controls |
|---|---|
| `rel_tol` (default 1e-10) | The convergence test: an absolute bound that the normalized Poisson, electron and hole residuals must each meet. Never loosen it. |
| `max_pseudo_steps` (default 60) | The nonlinear iteration budget of each bias. `n_iters` stops at it, or at twice it with impact ionization or a high-field mobility driven by the quasi-Fermi gradient, which solve each bias in two stages. Raise it only for a bias whose residual was still decreasing at its last iteration, as a new billed run: the maximum estimate rises in proportion. A bias whose residual stopped decreasing above `rel_tol` needs a finer bias list or a finer mesh. |
| `linear_solver` on the `HeatChargeSimulation` (default `None`) | The linear solver inside each nonlinear iteration. `None` uses the direct solver for a charge analysis: it factorizes each linear system, which removes linear-solver error as a cause of a stall. It needs much more GPU memory than the iterative solver, increasingly so as the mesh grows. `"iterative"` selects the preconditioned Krylov solver, which heat and conduction use by default. |
| `max_iters` (default 120), `preconditioner_iterations` (default 50), `linear_rel_tol` (default 1e-2) | Apply only to the DC solve with `linear_solver="iterative"`: the Krylov solver's subspace size, its preconditioner iterations and its residual reduction. The direct solver ignores them, and tidy3d warns when one of them is changed on a run that uses it. The iterative small-signal solve has fixed settings. |
| `cfl_number`, `cfl_min`, `ramp_up_iters` | Leave at their defaults. tidy3d warns when `max_pseudo_steps`, `cfl_number`, `cfl_min` or `preconditioner_iterations` differ from their defaults, and when `rel_tol` is looser than 1e-10. |

A charge run is limited by its GPU memory, which is estimated from the mesh. A run that is too large is rejected with an error after the mesh step, before the solve starts. When the error suggests `linear_solver="iterative"`, the run fits on the iterative solver: set it, and the three iterative settings above then apply. That is a new setup: it needs a new mesh, a new estimate and a new yes, and its maximum cost can be far above its typical cost. Otherwise reduce the mesh with coarser mesh settings or a smaller domain.

`max_iters` limits each linear solve of the iterative solver, not the nonlinear iterations, whose budget is `max_pseudo_steps`. With `linear_solver="iterative"`, raising `max_iters` gives every linear solve more room and raises the maximum cost estimate, but it adds no nonlinear iterations. Lowering it starves the linear solves and can cost convergence. Measured on a 2D doped-silicon heater with `linear_solver="iterative"` (2.13.0): with `max_iters=12` 3 of 4 biases did not converge, each stopping at 60 iterations (the `max_pseudo_steps` budget) with residuals of 3e-9 to 1e-8, and only the 0 V bias converged. With the default 120 all 4 converged in 2 to 15 iterations. With the direct solver the same 4 biases converged in 2 to 7 iterations. Every charge template of the device-template-library converged at every bias with its shipped settings on the direct solver, in at most 7 iterations per bias, except for 19 at the 0 V bias of the illuminated photodetector (measured on 2.13.0).

`device_characteristics.dc_convergence` holds, per bias: `converged`, `n_iters`, `residual_history` (dimensions `v`, `pseudo_step`, `component`, NaN-padded) and `cfl_history`. Read it at every bias before you use any result:

~~~python
import numpy as np
dc = data.device_characteristics
conv = dc.dc_convergence
if conv is None or conv.converged is None:
    raise RuntimeError("No convergence data: treat every bias as unknown, not converged.")
order = np.argsort(conv.converged.v.values)
v = conv.converged.v.values[order]
ok = conv.converged.values[order] == 1    # a NaN flag is unknown, not converged
ok_cv = ok.copy()                  # a DC capacitance also uses the charge at both neighbours
ok_cv[1:] &= ok[:-1]
ok_cv[:-1] &= ok[1:]
good_v, good_cv = v[ok], v[ok_cv]  # good_v for I-V, carriers, small-signal, good_cv for DC C-V
iv = dc.steady_dc_current_voltage.sel(v=good_v)
~~~

- A bias that did not converge is not a result. Its small-signal values are linearized around a wrong state and can show a negative capacitance, and its charge enters the DC capacitance of both neighbours. Fix the setup, or report that bias as unusable.
- A missing `dc_convergence` means no data, not convergence.
- `converged=True` at 1e-10 can still carry a wrong small current, because the test bounds the residuals, not the current. A dark or reverse current must be zero at 0 V and keep its sign. A value that breaks either is solver noise. Offer a rerun of the biases that matter at `rel_tol` two decades tighter (1e-12; a new billed solve: estimate it and ask), and keep the result only when it no longer moves. Measured with `linear_solver="iterative"`: a GeSi modulator's 0 V current fell from -11.95 nA at 1e-10 to -0.004 nA at 1e-12, and a Schottky contact on p+ Si went from -3.2e-7 A/um at 1e-10 to -2.9e-12 A/um at 1e-12. The reverse current of a silicon PN modulator at 1e-10 reached 4.1e-10 A/um and changed sign between biases. A silicon PIN's forward current at 0.3 V was 230 times the direct value at 1e-10 (1.3e-12 A/um) and still 21 times it at 1e-12, which marks the floor of each tolerance. Between 0.5 and 0.65 V the 1e-10 values moved by up to 136 % at 1e-12, and from 0.7 V by 0.2 % or less. Measured with the direct solver at 1e-10 on the same two devices (2.13.0): the PN modulator's reverse currents stayed below 4e-16 A/um and still changed sign between biases, and the PIN's forward currents, down to 5.9e-15 A/um at 0.3 V, were the same at 1e-12 within 3e-7. A current that keeps moving with `rel_tol` is below what the solve resolves: report it as such.
- `n_iters` of 1 at an equilibrium bias is normal on 2.13.
- At a failed bias, plot `residual_history`: a flat trace above `rel_tol` is a limit cycle, which more pseudo steps do not fix.

When a bias fails, read its `residual_history` first. If the residual was still decreasing at the last iteration, rerun with a higher `max_pseudo_steps` (a new billed run: estimate it and ask). Otherwise, in this order of effort: a finer bias list (a coarse sweep that fails needs smaller steps, not retries), and an nm mesh at junctions and heterointerfaces (`references/mesh.md`). A single high bias, or the first bias of a sweep, is reached in steps of at most `convergence_dv` (default 1 V) from 0 V: when it fails there, lower `convergence_dv` (for example to 0.25 V). A run set to `linear_solver="iterative"` by choice can return to the direct solver, which is a new setup too (a new mesh, estimate and yes). On the iterative solver, a residual that oscillates or stagnates often means that the linear solves are not accurate enough: tighten `linear_rel_tol` (for example to 1e-6), or raise `max_iters` or `preconditioner_iterations`, which raises the maximum estimate. A run that the direct solver rejected as too large stays on the iterative solver: use those, or reduce the mesh. Measured: on a GeSi modulator the direct solver converged 16 of 16 biases where the iterative one converged 2, and the unconverged reverse currents were 8 to 11 times too high. On an LED stack it converged 7 of 9 against 0 of 9. Never loosen `rel_tol`, add a carrier floor or a cut-off, or prescribe CFL or ramp settings.

## Media

`td.MultiPhysicsMedium(name, optical, heat, charge)` holds one material for all solvers. In an isothermal charge run, a structure whose `charge` is `None` is an electrical insulator. A self-heating run needs an explicit `ChargeInsulatorMedium` (above).

- Heat: `SolidMedium(conductivity, capacity, density)`, `FluidMedium` (the heat equation is not solved inside a fluid). `SolidSpec`, `FluidSpec` are older aliases. Also `AnisotropicConductivity` and `SolidMedium.velocity`.
- Electrical: `ChargeConductorMedium(conductivity, permittivity, work_function)`, `ChargeInsulatorMedium(permittivity)`, `SemiconductorMedium`. `permittivity` takes a scalar or an `AnisotropicPermittivity`. For a strongly anisotropic film keep the default direct solver: `linear_solver="iterative"` may not converge.

`SemiconductorMedium` fields:

- `permittivity`, `N_c` and `N_v` (`ConstantEffectiveDOS`, `IsotropicEffectiveDOS`, `MultiValleyEffectiveDOS`, `DualValleyEffectiveDOS`), `E_g` (`ConstantEnergyBandGap`, `VarshniEnergyBandGap`), `delta_E_g` (`SlotboomBandGapNarrowing`).
- `electron_affinity` (eV), `richardson_electron` and `richardson_hole` (A/(cm^2 K^2)). Section "Setup rules".
- `mobility_n`, `mobility_p`: `ConstantMobilityModel`, `CaugheyThomasMobility`, `MasettiMobility`, `AlloyMobility`. Both carriers take the same model type. Every mobility model takes `field_dependence` for velocity saturation (`CanaliFieldDependence` or `TransferredElectronFieldDependence`, on both carriers or on neither), and all but `ConstantMobilityModel` take `surface_dependence` (`LombardiSurfaceDependence`). With `driving_force="quasi_fermi_gradient"` the Canali model converged a GaAs n+/n/n+ device at 11 of 11 biases against 0 of 11 with the default electric-field force (measured). Keep the electric field for the transferred-electron model.
- `R`, a list with one entry per mechanism: `ShockleyReedHallRecombination` (`field_enhancement=HurkxTrapAssistedTunneling(...)` for trap-assisted tunneling), `RadiativeRecombination`, `AugerRecombination`, `DistributedGeneration` (several add up), `HurkxDirectBandToBandTunneling`, `SelberherrImpactIonization` (`formulation` is `"PQ"` by default, `"Selberherr"` or `"GradQuasiFermi"`. The force of PQ and Selberherr is the conduction-band-edge gradient, projected on the carrier current for PQ).
- `N_a`, `N_d`: doping (below). `donor_ionization`, `acceptor_ionization`: incomplete ionization with `PearsonBardeenIonization`, `AltermattSchenkIonization` or `MultiSiteIonization`. One law per dopant species covers the whole medium, so it also freezes out the heavy implants of that species in that medium.

The library silicon model: `td.material_library["cSi"].variants["Si_MultiPhysics"].medium.charge` (eps 11.7, N_c 2.86e19, N_v 3.1e19, E_g 1.11 eV, Caughey-Thomas mobility with electron `mu` 1417 cm^2/(V*s), SRH tau_n 3.3e-6 s, tau_p 4e-6 s, radiative, Auger, Slotboom). It has no `electron_affinity`, so an unset value reads as 0 eV. `td.charge_material_library` holds Si, Ge, GaAs and InP (with `electron_affinity`), insulators and metals with a `work_function` (`references/materials.md`).

Stated limits: steady DC and small-signal AC only, dopants fully ionized unless an ionization model is set, and Boltzmann statistics unless `fermi_dirac=True` (use it above about 1e19 cm^-3 and in accumulation layers).

Doping boxes (all `Box` subclasses, sizes default to infinity): `ConstantDoping(concentration)`, `GaussianDoping(concentration, ref_con, width, source)`, `CustomDoping(concentration=SpatialDataArray)`. Boxes in a list add up and apply only where the semiconductor exists. Extend boxes slightly beyond the semiconductor faces. `GaussianDoping` multiplies one factor per axis: a face other than `source` has `ref_con`, an edge where two faces meet `ref_con^2 / concentration`, and a corner `ref_con^3 / concentration^2`, so a corner under a contact can be nearly undoped. End a Gaussian box farther past the semiconductor faces than `width`. Check with `scene.plot_structures_property(z=0, property="doping")` or a `SteadyDopingMonitor`.

## Setup rules

- Contacts go on the metal: `StructureBoundary(structure=<metal>)`. Never place a contact with `StructureStructureInterface`. A charge BC on the `StructureSimulationBoundary` of a metal reaches no metal face (measured).
- Contacts are ideal ohmic or Schottky contacts. There is no contact-resistance condition: add contact resistance analytically in series.
- Set `electron_affinity` on every semiconductor whenever a second semiconductor material, a metal gate, or a contact on a metal with a `work_function` is present. On a contact, keep the `work_function` of a library metal and set the affinities (silicon 4.05 eV). An unset affinity reads as 0 eV and puts the band offset in the wrong place. It also changed the oxide drop between two different semiconductors that never touch (silicon and a Ge-like medium across 50 nm of oxide: 3.02 V with the Ge-like affinity unset against 0.066 V with it set, measured). Media of one material (split n and p silicon, a polysilicon gate over silicon) may leave it unset together, because they share one reference, as long as no contact or gate metal sets a `work_function`. 2.13 warns about an unset affinity at a heterojunction and rejects a gate, or a contact on a metal with a `work_function`, without affinities.
- Use one `delta_E_g` model for every medium of one material that may touch (for example split n- and p-doped silicon media): a mismatch acts as a voltage source where they meet, and 2.13 warns about it. Slotboom narrowing is split evenly between the two bands, so a closed-form check needs dE_g/2 per band.
- Leave `richardson_electron` and `richardson_hole` unset unless you have measured values: at a heterojunction the solver fills them per material from its density of states. A Schottky contact (`VoltageBC(model="schottky_mott")`) needs `work_function` on the metal and `electron_affinity` and both Richardson constants on the semiconductor.
- In a medium built by hand, set `A`, `B` and `sigma` of `HurkxDirectBandToBandTunneling` explicitly: the default `B` (1.9e6 V/cm) is ten times below Hurkx's silicon value (1.9e7 V/cm). The `HighField` variant of `td.charge_material_library["cSi"]` already carries Hurkx's silicon values.
- Fixed oxide charge goes in `SurfaceRecombinationBC(model=..., Q_f=...)` on the semiconductor/insulator interface (C/cm^2, signed).

## Boundary conditions and sources

A boundary condition is `td.HeatChargeBoundarySpec(placement=..., condition=...)`.

| Condition | Physics |
|---|---|
| `TemperatureBC(temperature)` | Heat, fixed T |
| `HeatFluxBC(flux)` | Heat, fixed flux (0 = insulating) |
| `ConvectionBC(ambient_temperature, transfer_coeff, emissivity)` | Heat, convection and radiation |
| `RadiationBC`, `ThermalContactResistance` | Heat |
| `VoltageBC(source=DCVoltageSource / SSACVoltageSource / GroundVoltage, model="ohmic" or "schottky_mott")` | Conduction, Charge. All faces of one metal structure form one terminal |
| `CurrentBC(source=DCCurrentSource)` | Charge: a terminal driven by its total current |
| `InsulatingBC()` | Conduction, Charge |
| `SurfaceRecombinationBC(model, Q_f)` | Charge: `SurfaceShockleyReedHallRecombination` at a free surface, a semiconductor/insulator interface or a same-material junction, `HeterojunctionSurfaceShockleyReedHallRecombination` at a heterojunction |

| Placement | Meaning |
|---|---|
| `StructureBoundary(structure)` | The whole outer surface of a structure: every charge contact, on its metal |
| `StructureStructureInterface(structures=[a, b])` | The shared surface of two structures (heat conditions, heterojunction surface recombination), never a charge contact |
| `MediumMediumInterface(mediums=[a, b])` | Every surface between two media (for example air and oxide for convection) |
| `SimulationBoundary(surfaces=[...])` | Faces of the simulation box |
| `StructureSimulationBoundary(structure, surfaces)` | The part of the box faces covered by a structure (for example the wafer bottom), not for metal contacts |

Structures and media used in placements need a `name`.

Sources: `HeatSource(structures=[...], rate)` (W/um^3), `HeatFromElectricSource()` (Joule heat from Conduction in the same run). A heater driven along its length is a 3D Conduction problem. In a 2D cross-section use `HeatSource` with rate = P / (L * w * t).

## Grids

| Grid | Key fields |
|---|---|
| `UniformUnstructuredGrid` | `dl`, `min_edges_per_circumference`, `min_edges_per_side`, `relative_min_dl=1e-3`, `non_refined_structures` |
| `DistanceUnstructuredGrid` | `dl_interface`, `dl_bulk`, `distance_interface`, `distance_bulk`, `relative_min_dl=1e-3`, `mesh_refinements`, `non_refined_structures`, `uniform_grid_mediums`, `sampling` |
| `GridRefinementRegion` | box with `dl_internal`, `transition_thickness` |
| `GridRefinementLine` | `r1`, `r2`, `dl_near`, `distance_near`, `distance_bulk` |
| `AutoUnstructuredGrid` | `dl_reference` with ratio-based `RelativeGridRefinementRegion`, `RelativeGridRefinementLine` and `InterfaceRefinementSpec` |

- `relative_min_dl` clamps the smallest cell to `relative_min_dl * max(size)`. Set it to 0 for nm-scale junction or oxide meshes.
- In 2D, keep refinements no finer than about `dl_interface`/25 (`references/mesh.md`).
- The `min_edges_*` fields of `UniformUnstructuredGrid` warn when left at their defaults. Set them explicitly.
- `VolumeMesher(simulation, monitors=[VolumeMeshMonitor(...)])` builds the mesh and returns it. It is a billed cloud task. Its task id, passed to the solve as `parent_tasks`, lets the solve reuse the mesh, for exactly the setup it was made for. Workflow: `references/mesh.md`.

## Monitors and results

Set `unstructured=True` on every monitor.

| Monitor | Data |
|---|---|
| `TemperatureMonitor` (+ `interval` for transient) | `.temperature` (K, absolute) |
| `SteadyPotentialMonitor` | `.potential` (V) |
| `SteadyFreeCarrierMonitor` | `.electrons`, `.holes` (1/cm^3) |
| `SteadyEnergyBandMonitor` | `.Ec`, `.Ev`, `.Ei`, `.Efn`, `.Efp` (eV) |
| `SteadyElectricFieldMonitor` | `.E` (V/um) |
| `SteadyCurrentDensityMonitor` | `.J` |
| `SteadyCapacitanceMonitor` | `.electron_capacitance`, `.hole_capacitance` |
| `SteadyGenerationRecombinationMonitor` | net rate U = R - G per node (1/(cm^3 s), recombination positive) and one field per mechanism |
| `SteadyDopingMonitor`, `SelfHeatingMonitor` | the doping as the solver applies it (and its ionized part with an ionization model), and the volumetric heat of a Conduction or isothermal Charge run |

~~~python
T = data["T"].temperature                          # unstructured, K
n = data["carriers"].electrons.sel(voltage=1.0)    # one bias, coordinate "voltage"
dc = data.device_characteristics
iv = dc.steady_dc_current_voltage                  # coordinate "v", A/um in 2D
conv = dc.dc_convergence                           # converged, n_iters, residual_history, cfl_history
y = dc.ac_admittance_voltage                       # complex, coordinates ("f", "v"), S/um in 2D
c_ac = dc.ac_capacitance_voltage                   # Im(Y) / (2 pi f), fF/um in 2D
h = dc.ac_photocurrent_voltage                     # with a DistributedGeneration
~~~

- Capacitance from the `SteadyCapacitanceMonitor`: the monitor counts the electron charge q times the integral of n and the hole charge q times the integral of p, and takes C_e and C_h as their derivatives with bias. When every contact touches semiconductor (PN, PIN, a silicon-gate SISCAP), C = abs(0.5 * (C_e + C_h)), and on a converged homojunction C_e and C_h agree. For a metal gate on an insulator the gate charge balances the carrier charge of the semiconductor, so the gate capacitance is abs(C_e - C_h), as the official MOSCapacitorMOSFET notebook computes it. Their half-sum would read half the gate capacitance in accumulation.
- The DC capacitance at a bias is the central difference over its two neighbours in the sweep: C(V_i) = [Q(V_(i+1)) - Q(V_(i-1))] / (V_(i+1) - V_(i-1)). The first and last bias use their one neighbour. Where the step size changes, the result is an uneven chord (4 to 5 % off in one Schottky-diode run). Use a uniform bias grid across the C-V window plus one step beyond each end, or bracket a single bias of interest with points a small step (1 to 10 mV) either side. `device_characteristics.steady_dc_electron_capacitance` and `steady_dc_hole_capacitance` have one value per bias, NaN where the two points of the difference lie less than 1e-7 V apart. A sweep voltage within 1e-7 V of zero is solved as 0 V, and an exactly repeated voltage is solved once. Select C by voltage, not by position.
- `device_characteristics.steady_dc_electron_capacitance` and `steady_dc_hole_capacitance` have the monitor's sign.
- On heterojunction devices take the capacitance from small-signal AC (`ac_capacitance_voltage`). Measured on converged devices: DC dQ/dV was 10 to 25 % below the small-signal value on several heterojunctions, and about 20 times below it on a Si-contacted Ge PIN, whose C_e and C_h had opposite signs.
- Small-signal: `ac_current_voltage` uses the passive terminal convention (positive into the driven contact), so Y = I_ac / amplitude with no sign change, G = Re(Y), C = Im(Y) / (2 pi f). `ac_admittance_voltage` and `ac_capacitance_voltage` give them directly (`ac_capacitance_voltage` is NaN at f = 0).
- Skipped small-signal: on the direct solver a small-signal solve whose factorization does not fit in the run's memory is skipped with a warning. The DC results come back, `device_characteristics.ac_analysis_skipped` is `True`, and the `ac_*` fields are `None` or hold only the biases solved before the skip. Check the flag before reading any `ac_*` field. The warning ends with what to change, when there is something to change: follow it.
- Small-signal photocurrent: with a `DistributedGeneration`, an SSAC run modulates every generation together, G (1 + m exp(j w t)), and returns `ac_photocurrent_voltage` H(v, f), the current into the `SSACVoltageSource` contact per unit modulation depth m, with every voltage-driven contact held at its DC voltage (a short circuit for the small signal). It does not scale with the source amplitude. The small-signal solve carries the time derivative of the electron and hole densities and the displacement current at the contact, so H includes the drift and diffusion of the generated carriers to the contacts (transit), their recombination, and the charging of the device's own capacitance through its own resistance. It leaves out the external circuit and holds the lattice temperature at its DC value. Without a high-field mobility the carriers drift at mobility times field with no saturation, so the transit part comes out too fast. Bandwidth, responsivity and a load: `references/metrics.md`, "Photodetectors".
- Resistance: `steady_dc_resistance_voltage` is abs(dV/dI) from central differences of the I-V, in ohm*um in 2D (divide by the device length in um). A series resistance from the I-V slope of a reverse-biased junction reads solver noise: fit the small-signal admittance instead (`references/metrics.md`).
- Many unstructured operations need `vtk` (`pip install "tidy3d[vtk]"`).

## Where things run and what is billed

| Task | Where | Billed |
|---|---|---|
| Building objects, plots, `perturbed_mediums_copy` | Local | No |
| Mode solve (`ModeSimulation`), FDTD, EME: the default | Cloud | Yes: estimate and consent first, one `td.web.Batch` per optical stage |
| `ModeSolver.solve()`, `ModeSimulation.run_local()`: only when the user asks | Local | No (no subpixel averaging without `tidy3d-extras`) |
| Local EME, only when the user asks: `eme.propagate([ms.run_local() for ms in eme.mode_simulations])` | Local | No |
| `HeatChargeSimulation` (Heat, Conduction, Charge, SSAC), `VolumeMesher` | Cloud only | Yes, by compute cost: a charge solve's bill follows the work the solver actually does |

A heat or charge `web.Job` has two steps, `"mesh"` and `"solve"` (`job.steps`, `job.task_ids`). `job.step()` runs one step at a time. `job.estimate_cost()` covers only the next pending step: before the first `job.step()` it is the mesh step (typically about 0.025 FC for a 2D cross-section), after it the solve step. With `parent_tasks=[mesher task id]` the mesh step is already done, so the first estimate covers the solve step (`references/mesh.md`).

What an estimate means (`tidy3d/web/api/task_api.py`):

- `estimate_cost_info(task_id)` returns `FlexCreditEstimate(maximum, typical, task_type, is_final_billed_cost, typical_cost_kind)`. It is not re-exported under `tidy3d.web`: import it with `from tidy3d.web.api.task_api import estimate_cost_info`.
- Charge solves: `typical` is the expected cost of a run in which every point converges. `maximum` is a ceiling: it assumes that every DC solve runs `max_pseudo_steps` nonlinear iterations, and it also counts the solves that only a point that fails to converge triggers. The DC solves are the sweep points, the warm-start points that `convergence_dv` inserts, the extra 1 mV steps of a voltage sweep, and a second solve per bias with impact ionization or a quasi-Fermi-gradient driving force. With the direct solver, the charge default, it counts one factorization per nonlinear iteration (two with self-heating, which factorizes the heat system as well) plus one symbolic analysis per run. The typical estimate assumes at most 20 nonlinear iterations per DC solve. For a single bias with the direct solver, the maximum is therefore at most about `max_pseudo_steps` / 20 times the typical (3 at the default 60), and less because the symbolic analysis and any small-signal part count in both. For a voltage sweep the maximum also counts a second attempt at every sweep point and a 1 mV step before about every other point. That makes a sweep's ratio up to about 2.5 times higher (7.5 at the default), and higher with a quasi-Fermi-gradient driving force. Raising `max_pseudo_steps` raises the ratio. With `linear_solver="iterative"` it assumes instead that every linear solve runs to `preconditioner_iterations` and `max_iters`. The bill follows the factorizations or linear iterations actually run. No minimum is reported.
- The bill stays below the maximum and can land on either side of the typical. Measured with the direct solver at the default settings (2.13.0, 2026-11): PN, PIN and PN small-signal cross-sections billed 0.53, 0.23 and 0.89 times their typical estimates (0.047, 0.11 and 0.36 FC), a MOS capacitor whose biases each took one iteration billed 0.24 times its typical, and a 2D doped-silicon heater billed its typical of 0.025 FC. The maximum was 1.9 to 6.9 times the typical in these runs. Measured with `linear_solver="iterative"` on the same devices: the heater billed 0.061 FC against a typical 0.025 FC (2.4 times), the PN, PIN and PN small-signal cross-sections billed 1.5, 2.2 and 1.05 times their typical, and the maximum was 27 to 340 times the typical. That maximum grows linearly with `max_iters`: the heater's was 0.41, 0.96 and 3.7 FC at `max_iters` 12, 30 and 120, with the typical at 0.025 FC each time.
- Never lower `max_iters`, `preconditioner_iterations` or `max_pseudo_steps` to shrink the maximum: that only starves each solve and can cost convergence.
- Heat, mode, mode-solver and EME tasks: the estimate is the final billed cost (`is_final_billed_cost`).
- FDTD: the estimate assumes the full `run_time`, and early shutoff lowers the billed cost.
- `web.estimate_cost(task_id)` and `Job.estimate_cost()` return only `maximum`. With `verbose=True` the log prints both lines: "Estimated typical FlexCredit cost" and "Maximum FlexCredit cost".
- Both numbers go in the consent question (flexagent skill, Cloud Runs).
- Report `web.real_cost(task_id)` after the run. A billed cost of 0.0 means "not recorded yet", not "free".

Caching:

- An estimate of 0.0 from `Job.estimate_cost()` most often means that the local result cache already holds this simulation (flexagent, "A cost of 0").
- The cloud can also answer a byte-identical simulation from its server-side cache without solving. To force a fresh solve, set `td.config.web.enable_caching = False`. Turning the local cache off does not do it.
- To reread a batch that already ran, use `batch.load(path_dir=...)` or open its saved files (`references/coupling.md`, chain A3). Do not run it again: a `web.Batch` of heat or charge jobs re-solved and billed byte-identical simulations instead of reading the local cache (measured).

## Version notes

2.12 -> 2.13: what is new in 2.13, what needs a workaround on 2.12, the 2.12 issues that 2.13 fixes, and the results of an unchanged setup that can differ are all in `references/limits.md`, "On 2.12".

2.11 -> 2.12: the accelerated (GPU) solver became the default, `rel_tol` became the effective criterion, and the `max_iters` default rose from 30 to 120 (on 2.11 the legacy solver used it as the Newton limit, while on the accelerated solver it limits each linear solve). New: `use_accelerated_solver`, `at_voltages`, `dc_convergence` (`converged`, `n_iters`, `residual_history`), `electron_affinity`, Schottky contacts, `MasettiMobility`, `PalankovskiQuayApproxCarrierLifetime`, `RadiationBC`, `ThermalContactResistance`, `SurfaceRecombinationBC`, `AnisotropicConductivity`. Removed: the monitor `conformal` field, `td.config.logging_level` (use `td.config.logging.level`). `cSi` default variant is `Palik_LowLoss`. Heat and charge billing follows compute cost, with multi-step jobs.

Older renames still seen in notebooks: `HeatSimulation` -> `HeatChargeSimulation`, `SolidSpec`/`FluidSpec` -> `SolidMedium`/`FluidMedium`, `Medium.heat_spec` -> `MultiPhysicsMedium(heat=...)`, `HeatBoundarySpec` -> `HeatChargeBoundarySpec`, `UniformHeatSource` -> `HeatSource`. There is no `ChargeSimulation` class.
