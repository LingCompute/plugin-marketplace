# Carrier modulators: depletion (PN), injection (PIN), MOS capacitor

**Read this whole file before you act.** Some hosts cut long files when they load them. If yours shows only part of this file, or says the output was truncated, read the missing lines before you continue.

All three use the **plasma-dispersion effect**: free electrons and holes in silicon lower its index and add loss. Adding carriers gives delta n < 0, and removing carriers gives delta n > 0. Coefficients: `materials.md`.

## Depletion (PN junction)

### The idea in brief

A PN junction runs across a silicon rib waveguide: one side has acceptors (holes), the other donors (electrons). Near the junction a thin depletion region with no free carriers forms. A reverse bias (N side positive) widens it, so carriers leave the optical mode. Fewer carriers mean a higher index and less loss. No carriers must recombine, so the device is fast: the electrical RC time and the electrode set the speed. This is the most common high-speed silicon modulator.

### Engineering detail

- Built-in voltage: V_bi = (k_B T / q) ln(N_A N_D / n_i^2), n_i about 1e10 cm^-3 for Si at 300 K.
- Depletion width of an abrupt junction: W = sqrt(2 eps_s (V_bi + V_R) / q * (N_A + N_D) / (N_A N_D)), eps_s = 11.7 eps_0, V_R = reverse bias (positive).
- Capacitance per length of a lateral junction of height h: C' = eps_s h / W. Derived for h = 220 nm and N_A = N_D = 5e17 cm^-3: W 69 nm and C' 0.33 fF/um at 0 V, W 123 nm and C' 0.19 fF/um at 2 V.
- V_pi * L = V lambda / (2 delta n_eff(V)). W grows like sqrt(V), so V_pi * L depends on the bias: always state it.
- Lumped RC: f_RC = 1/(2 pi R C), independent of length for a uniform segment.

Typical (Reed 2014, Rahim 2021):

| Metric | Typical | Best reported |
|---|---|---|
| V_pi * L | about 2 V*cm | 0.52 V*cm |
| Phase-shifter loss | 10-30 dB/cm | about 2.6 dB/cm |
| Capacitance | 0.2-0.8 fF/um | |
| EO bandwidth | about 35 GHz | 50-55 GHz |
| Doping | 1e17 to 1e18 cm^-3 | |
| Slab thickness | about 1/4 to 1/3 of the rib height | |
| alpha * V_pi * L | 20-60 dB*V (derived) | |

Junction geometries: lateral (simple, for example 500 x 220 nm rib, 5e17 cm^-3, 1.9 V*cm at 3 V, 1.2 dB/mm, Reed 2014), offset lateral (more of the rib p-type, because holes give more index change per loss), vertical, L-shaped (0.78 V*cm, Zhou 2018), U-shaped or wrap-around, interleaved (tolerant to lateral misalignment, 1.7 V*cm at 3 V, 0.65 fF/um, Reed 2014).

Design rules:

1. Higher doping: thinner depletion, more efficiency, lower resistance, but more loss and capacitance.
2. Place the junction so the depletion edge sweeps through the mode center. Misalignment can cut efficiency by more than 40 % (Reed 2014).
3. Heavy (p++, n++) contact regions: closer means faster but lossier. Moving them 100 nm further cut loss from 4 to 1.1 dB/mm with little speed change (Reed 2014).
4. Every efficiency trick (interleaved, U-shape, vertical) raises C. Check the RC limit and drive energy, not only V_pi * L.

## Injection (PIN)

### The idea in brief

A PIN diode (p region, undoped intrinsic region, n region) sits across the waveguide, and the intrinsic region holds the mode. A forward bias (P side positive) floods the mode with electrons and holes. The index drops a lot per volt, but when the drive stops the carriers must recombine, which takes about a nanosecond. So the device is efficient but slow. Used for its loss instead of its phase, the same device is a variable optical attenuator (VOA).

### Engineering detail

- Injected density in an intrinsic width d: delta N = delta P about J tau / (q d) (J = current density, tau = carrier lifetime).
- Native bandwidth about 1/(2 pi tau): hundreds of MHz for tau about 1 ns.
- VOA attenuation (dB) about 4.343 Gamma delta alpha L.
- Typical (Rahim 2021): V_pi * L below 0.5 V*cm, about 70 dB/cm under injection, 0.1-0.3 mm long, below 40 Gb/s with pre-emphasis, about 1000 fJ/bit.
- Self-heating: tens of mA heat the waveguide. The thermal red shift opposes the carrier blue shift.

## MOS capacitor (SISCAP)

### The idea in brief

Two silicon layers with a very thin insulator between them (a few nm of oxide) sit inside the waveguide. A voltage charges this capacitor: thin, dense sheets of electrons and holes collect on both sides of the oxide (accumulation), right where the optical field is strong. It stores much more charge per volt than a depletion junction, so it is very efficient and short. Its large capacitance limits speed and raises the drive current.

### Engineering detail

- Oxide capacitance per area: C_ox = eps_ox / t_ox (eps_ox = 3.9 eps_0). Sheet charge per side: delta N_s = C_ox delta V / q. Derived: 5 nm oxide and 1 V give about 4.3e12 cm^-2 per side.
- In strong accumulation C approaches C_ox times the gate area.
- Typical (Rahim 2021): V_pi * L below 0.3 V*cm (best 0.16), 50-80 dB/cm, at most 0.5 mm, lumped drive. Lateral MOSCAP examples: 0.35-0.65 V*cm, 3-4 dB/mm (Zhang 2022).
- Thinner oxide: higher C and efficiency, lower speed. A vertical oxide pairs with TE light, a horizontal oxide with TM.

## Tidy3D chain (all three)

1. 2D charge cross-section: oxide, rib and slab, p and n doping boxes (cm^-3, boxes add), p++ and n++ under separate metal contact structures, and a `VoltageBC` on `StructureBoundary` of each contact metal. One contact carries the voltage list. Keep the default `ChargeToleranceSpec` (`rel_tol` 1e-10) or tighter.
   - Depletion: reverse bias, N contact positive (for example 0 to 4 V). Isothermal DC analysis.
   - Injection: forward bias, for example 0 to 1.2 V. Include SRH, Auger and band-gap narrowing. For self-heating use `SteadyChargeDCAnalysis` with heat media, and give every solid a charge medium (`thermo-optic.md`).
   - MOS capacitor: `ChargeInsulatorMedium` gate oxide, `fermi_dirac=True`, `relative_min_dl=0`, and a charge mesh of 0.4 nm in a thin band around the gate oxide (below). Prefer a silicon-insulator-silicon layout with both contacts on silicon.
   - Statistics: use `fermi_dirac=True` where the doping reaches 1e19 cm^-3 or more and in accumulation sheets.
2. Monitors: `SteadyFreeCarrierMonitor`, `SteadyCapacitanceMonitor` (two or more biases), `SteadyPotentialMonitor`.
3. Mesh: `DistanceUnstructuredGrid` with nm refinement at the junction (`GridRefinementRegion`, `GridRefinementLine`), `relative_min_dl=0`. At 5e17 cm^-3 the Debye length is about 6 nm and W about 70-120 nm. MOS capacitor (measured on the SISCAPModulator device): a 0.8 nm band around the gate overstated C by about 1 % and delta n_eff by about 2.5 % against 0.4 nm, the value the notebook uses with `dl_interface` 10 nm (the limit on refinement against `dl_interface` is in `references/mesh.md`).
4. Optics: bare `PerturbationMedium` with `NedeljkovicSorefMashanovich(ref_freq=f0)` (`delta_n()`, `delta_k()`) for silicon. Per bias `perturbed_mediums_copy(electron_density=n.sel(voltage=v), hole_density=p.sel(voltage=v))`, a pinned grid, and a mode solve with `precision="double"`. MOS capacitor: an optical `MeshOverrideStructure` with a 0.0125 nm step across the gate band, as in the SISCAPModulator notebook. A 0.1 nm step understated delta n_eff by about 5.6 % (measured).
5. Capacitance: the `SteadyCapacitanceMonitor` value at a bias is a central difference over its two neighbouring biases, not a forward difference. Use a uniform bias step across the C-V window plus one step beyond each end, or bracket a bias of interest with points 1 mV either side, or use small-signal AC. The rules, including how to combine the electron and hole curves: `references/api.md`, "Monitors and results".
6. RC bandwidth: `IsothermalSSACAnalysis(freqs=..., at_voltages=[...])` with an `SSACVoltageSource(voltage=[...], amplitude=1e-3)` (every `at_voltages` entry must be one of the DC voltages). Read the admittance Y from `device_characteristics.ac_admittance_voltage` (`references/api.md`, "Monitors and results"). Fit Y = j w C_p + j w C_j / (1 + j w R_s C_j) for the series resistance R_s, the junction capacitance C_j and the parallel capacitance C_p. Take R_s from this fit, never from the slope of a reverse-bias I-V: almost no current flows there, so the slope reads solver noise. The SSACSeriesResistance notebook (2.13) shows the fit.
7. Code: `coupling.md`, chain B.

## Pitfalls

- Wrong bias sign: reverse bias is N positive. A "reverse" sweep with negative voltages on the N contact is a forward bias.
- Contacts on every air/silicon interface short the junction. Use separate metal structures on heavily doped regions, each with its `VoltageBC` on `StructureBoundary` of the metal.
- The free-carrier model uses absolute densities: the 0 V loss includes the doping loss, which is often larger than the modulated part.
- Using 1550 nm coefficients at 1310 nm overestimates the electron effect about 1.5 times.
- Multiplying delta n by one confinement factor is wrong for strongly non-uniform carriers. Use the mode solver.
- Injection devices need realistic recombination: the result scales with the lifetime.
- Metal gate on oxide: a gate is referenced to the metal work function, so give its `ChargeConductorMedium` a `work_function` and every semiconductor an `electron_affinity`, or validation rejects the setup.
- MOS inversion: a DC sweep into strong inversion, where the minority carriers have no contact of their own, converges to thermal equilibrium when the run is isothermal, has no generation, tunneling or impact-ionization model, no contact is driven by a `CurrentBC`, every semiconductor region touches a contact, and all contacts on touching semiconductors share one voltage. A bias solved this way reports `n_iters` of 1, which is normal. The SISCAPModulator notebook (2.13) sets `linear_solver="direct"`, and its text says the iterative solver stopped just short of the tolerance between depletion and accumulation. Measured on 2.13.0: the same device converged all 13 biases with either solver, each in one iteration, the iterative one with its worst residual at 9.9e-11, just inside the 1e-10 tolerance. Keep the direct solver, the default, for a MOS capacitor.
- Extend doping boxes beyond the silicon faces.
- Never use an unconverged bias. Read `device_characteristics.dc_convergence` at every bias: an unconverged charge state enters the capacitance of both neighbouring biases, and a small-signal solve there linearizes around a wrong state. Fix the setup (a finer bias list, an nm mesh at the junction, and the direct solver if the run was set to `linear_solver="iterative"` by choice, not because the direct solver rejected it as too large: `references/api.md`, "Convergence"), or say that the result is not usable. Loose `rel_tol` values from old notebooks return unconverged results on the accelerated solver. In a measured forward PIN sweep with `linear_solver="iterative"` the current at 0.3 V was 230 times the direct value at `rel_tol` 1e-10 and 21 times at 1e-12, and up to 0.65 V it moved by up to 136 % between the two, while the direct solver gave the same currents at both tolerances within 3e-7: report a current that fails the small-current checks of `references/api.md` as unresolved.
- There is no transient drift-diffusion: no large-signal step response, eye diagram or lifetime-limited switching from the solver.

## Sanity checks

- Depletion: delta n_eff > 0 under reverse bias. V_pi * L 1-3 V*cm, C' 0.2-0.8 fF/um, loss 1-3 dB/mm. A plain lateral junction with 0.1 V*cm and 5 dB/cm is not physical.
- C(V) against C' = eps_s h / W. For the homojunction of the SSACSeriesResistance notebook the DC and small-signal capacitances agree within 0.61 % from 0 to 4 V.
- Injection: V_pi * L below 0.5 V*cm with much higher loss, an I-V with a sensible ideality factor, and an injected density close to J tau / (q d).
- MOS capacitor: C approaches C_ox in accumulation (0.970 C_ox at 2.4 V in the SISCAPModulator notebook). V_pi * L 0.15-0.7 V*cm.

## Validation targets

ChargeSolver (depletion, about 3 V*cm, measured C-V 0.223 fF/um at 0 V), MachZehnderModulator (PIN, V_pi about 0.95 V over 200 um), VerticalPINSSAC (C within 0.32 % of the parallel-plate value on 2.13), SSACSeriesResistance (2.13, the ChargeSolver device: R_s 20.9 to 21.0 kOhm*um from 0 to 4 V, C_j 0.201 fF/um at 0 V, DC and small-signal C within 0.61 %), SISCAPModulator (2.13, 1310 nm, p-type polysilicon over n-type SOI, 5 nm oxide: C 0.998 fF/um at 0 V and 3.350 fF/um at 2.4 V, over 1.2-2.2 V delta n_eff -2.930e-4, 81 deg/mm, V_pi*L 2.24 V*mm, loss 1.11 to 2.43 dB/mm, R_s about 28 to 29 kOhm*um). Details: `examples.md`.

## Templates

`pn_junction_modulator`, `pin_phase_shifter`, `moscap_phase_shifter`, `pn_small_signal_bandwidth` (device-template-library catalog, category "Active Devices").

Sources: Reed 2014 (Nanophotonics 3(4-5), 229), Rahim 2021 (Adv. Photonics 3(2), 024003), Zhou 2018 (SPIE 10964), Zhang 2022 (ECOC We4E.2), Soref 1987, Nedeljkovic 2011, S. M. Sze, Physics of Semiconductor Devices (junction equations).
