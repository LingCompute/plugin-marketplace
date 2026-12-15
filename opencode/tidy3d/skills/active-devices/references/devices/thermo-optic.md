# Thermo-optic phase shifters and tuners

## The idea in brief

A heater (a resistor next to or inside the waveguide) turns electrical power into heat. The waveguide gets warmer, and its refractive index rises. A higher index gives a phase shift. The effect is strong in silicon and weak in silicon nitride and oxide. It is slow (microseconds), because heat must flow into and out of the waveguide. It adds no optical loss of its own, so it is the standard way to tune and trim circuits.

## Engineering detail

Equations (T in K, lengths consistent):

- delta n = (dn/dT) delta T.
- delta phi = (2 pi / lambda) integral of (dn_eff/dT) delta T(z) dz.
- For uniform heating and full confinement: L * delta T_pi = lambda / (2 dn_eff/dT). Silicon at 1550 nm: about 4.3 mm*K, so a 100 um Si heater needs about 43 K for pi.
- Steady state: delta T = P * R_th (R_th = thermal resistance from the heater to the heat sink, usually the Si substrate).
- Transient: rho c_p dT/dt = div(k grad T) + Q. Lumped estimate: tau about R_th * C_th.
- Thermal crosstalk: delta phi_victim / delta phi_aggressor at the same power.

Typical performance (Harris 2014 comparison table and others):

| Structure | P_pi | tau | Source |
|---|---|---|---|
| Doped Si in the waveguide, oxide clad, 61.6 um | 24.8 mW | 2.69 us | Harris 2014 |
| Si, air clad | 12.7 mW | 2.4 us | Watts 2013 via Harris 2014 |
| TiN, suspended (undercut) arms, 1000 um | 0.49 mW | 144 us | Fang 2011 via Harris 2014 |
| NiSi, 200 um | 20 mW | 2.8 us | Van Campenhout 2010 via Harris 2014 |
| Best N++ doped-Si heater (standard SOI) | about 22.8 mW | 2.2 us | Jacques 2019 |
| SiN MZI with trenches, C-band | 65 mW | | arXiv 2601.19732 |

Ring heaters with the substrate removed: 0.68-2.16 nm/mW (Sandia 2018). A Si ring shifts about 66 pm/K (derived, dn_eff/dT = 1.8e-4, n_g = 4.2) and 85 pm/K measured for an oxide-clad ring (MIT MTL 2010 report).

Design rules:

1. P_pi * tau stays roughly constant for one material stack (about 30-70 mW*us in the Harris table). Undercut, trenches and air cladding lower P_pi and raise tau by a similar factor. Choose isolation only when power matters more than speed.
2. A doped-Si heater sits in the silicon layer and heats the core fast (about 2.5 times faster than TiN in Jacques 2019). Keep its dopants out of the mode to avoid free-carrier loss.
3. A metal heater sits in the oxide above the waveguide. A closer heater gives lower P_pi and a faster response, but more metal absorption. Read the vertical gap from the PDK.
4. Deep trenches between a heater and a phase-sensitive neighbor give strong crosstalk isolation (Jacques 2019).
5. Report rings in nm/mW or mW per free spectral range, and MZIs in mW per pi.
6. O-band (1310 nm) needs about 15 % less heating than C-band for the same phase.

## Tidy3D chain

1. 2D `HeatChargeSimulation` of the cross-section (zero size along propagation): wafer, BOX, core, cladding, heater. `TemperatureBC` at the bottom of the wafer only, weak `ConvectionBC` (10 W/(m^2*K) = 1e-11 W/(um^2*K)) or `HeatFluxBC(flux=0)` on top, and a wide domain, because the side walls are insulating by default.
2. Heat source: `HeatSource(rate = P / (L * w * t))` in the heater for a 2D section. For an electrical heater in 3D, use Conduction + `HeatFromElectricSource`. For a doped-Si heater, use a non-isothermal charge run (`SteadyChargeDCAnalysis`), which includes Joule and recombination heat. Its rules:
   - Every solid needs a charge medium as well as its heat medium: an insulating solid (oxide, an undoped wafer you do not want charge-active) is a `MultiPhysicsMedium` with `heat=SolidMedium(...)` and `charge=ChargeInsulatorMedium(permittivity=...)`. 2.13 rejects a heat-only solid at validation.
   - A charge-active region with no contact floats, and its converged state can depend on the solve path: on another device the current moved by 1.3 to 1.8e-4 (relative) and the substrate potential by 0.15 V at residuals of 1e-13 (measured). Give an undoped silicon wafer an insulator charge medium with the silicon heat properties.
   - Read `dc_convergence` at every bias and keep the default tolerances. 2.13 holds the Joule heat of a bias until drift-diffusion converges there, and warns when a bias ends unconverged that its self-heating uses the heat of an earlier bias. A temperature at an unconverged bias is not a result.
   - A metal (`ChargeConductorMedium`) that touches a semiconductor is a contact, with its `VoltageBC` on `StructureBoundary` of the metal, or carries `InsulatingBC`. A metal that reaches only insulators needs no boundary condition: it floats with zero net charge. A metal with a `SolidMedium` heat part conducts heat in the coupled solve, and heat boundary conditions on it apply.
3. `TemperatureMonitor(size=(inf, inf, 0), unstructured=True)`.
4. Optical cross-section with bare `PerturbationMedium` + `LinearHeatPerturbation(coeff=dn/dT, temperature_ref=T0)` for Si and SiO2, a pinned grid, `perturbed_mediums_copy(temperature=T)`, and a mode solve (cloud by default, after an estimate and consent): delta n_eff -> delta phi -> P_pi. Code: `coupling.md`, chain A.
5. Transient: `UnsteadyHeatAnalysis(initial_temperature=T0, unsteady_spec=UnsteadySpec(time_step, total_time_steps))`, `TemperatureMonitor(interval=...)`. Choose `time_step` well below tau and run several tau. The step count drives the cost.
6. Crosstalk: monitors (or a point monitor) at the neighbor core in the same run.
7. Ring tuning: `ModeSpec(bend_radius=R, bend_axis=...)` on the cross-section, then delta lambda = lambda * delta n_eff / n_g. A full 3D heat + 3D FDTD ring is possible but costs more than 10 FlexCredits in the official notebook.

## Pitfalls

- A small domain with fixed-temperature walls makes the heater look 2-3 times weaker. Anchor only the wafer bottom.
- The material dn/dT is not dn_eff/dT. For SiN and LN the oxide part of the mode lowers it. Use the mode solver.
- `LinearHeatPerturbation` needs the absolute temperature and `temperature_ref`, while a hand formula needs delta T.
- `UnsteadyHeatAnalysis` takes a scalar or a `SpatialDataArray` as its initial temperature. For the turn-off curve of a linear problem use superposition: T_off(t) = T_ss - (T_on(t) - T0).
- Heating also changes the loss and resistance of doped heaters. Most simulations ignore this: say so.

## Sanity checks

- Si at 1550 nm: L * delta T_pi about 4.3 mm*K. A 100 um Si phase shifter that needs 5 K or 500 K for pi is wrong.
- Oxide-clad Si heaters: P_pi about 10-50 mW. Sub-mW needs undercut or suspension.
- Time constants depend on the geometry. Doped-Si and silicide heaters in the silicon layer: 2.2-2.8 us [Harris 2014, Jacques 2019]. TiN heaters above the core on standard SOI: about 2.5 times slower than the best doped-Si heater, about 5.5 us [derived from Jacques 2019]. Undercut heaters: about 144 us [Fang 2011 via Harris 2014]. The time grows with the square of the distance L from the heater to the heat sink: L^2/alpha with alpha_SiO2 = k/(rho*c) = 8.8e-7 m^2/s gives about 4.5 us for 2 um and about 20 us for 4.2 um (derived). A 2D cross-section (an infinitely long heater) adds a slow tail, so a 10-90 % rise of tens of us for a heater 4 um above the wafer is plausible. Nanoseconds mean a wrong capacity, density or unit.
- Thermal resistance against a 1D estimate: delta T about P * t_BOX / (k_ox * w * L).
- Energy balance: the power in equals the flux out through the anchored boundaries.
- The late-time transient must match the steady result.

## Validation targets

MetalHeaterPhaseShifter (3.7608 rad over 320 um at 7.4 mA), TransientThermoOpticShifter (P_pi 23.9 and 25.2 mW from the paper), ThermoOpticDopedModulator (about 40 mW for pi over 100 um at 2 um), HeatDissipationSOI (delta T against offset). Details: `examples.md`.

## Templates

`metal_heater_phase_shifter`, `heater_thermal_crosstalk`, `transient_heater_response`, `thermo_optic_ring_tuning`, `doped_si_heater_phase_shifter` (device-template-library catalog, category "Active Devices"). The doped-silicon heater runs one non-isothermal charge solve, so the current, the Joule heat and the temperature come from the same run.
