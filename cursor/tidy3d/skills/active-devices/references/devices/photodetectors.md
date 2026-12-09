# Germanium photodetectors and avalanche photodiodes

## The idea in brief

Silicon does not absorb light at 1310 or 1550 nm, germanium does. A small block of Ge is grown on the silicon waveguide. Light leaks from the Si into the Ge and is absorbed. Each absorbed photon creates an electron-hole pair, and the electric field of a PIN junction sweeps the carriers to the contacts. The result is a photocurrent proportional to the optical power. Ge grown on Si is slightly stretched (tensile strain), which helps absorption near 1550 nm, and absorption falls sharply beyond about 1580 nm. An avalanche photodiode (APD) adds a high-field region where carriers create more carriers, so the current is multiplied (gain M).

## Engineering detail

- Responsivity: R = eta q lambda / (h c) = eta lambda[um] / 1.24 (A/W). With eta = 1: 1.25 A/W at 1550 nm, 1.06 A/W at 1310 nm.
- Efficiency budget: eta = eta_coupling * (1 - exp(-Gamma alpha_Ge L)) * eta_collection. Absorption length L_abs = 1/(Gamma alpha), and about 3 L_abs absorbs 95 %.
- Bandwidth (Liu 2022): f_T about 0.45 v_sat / d_i (v_sat about 0.65e7 cm/s for holes in Ge as Liu 2022 uses it, against 5.92e6 cm/s in the Canali model of `materials.md`, d_i = intrinsic thickness or width), f_RC = 1 / (2 pi (R_L + R_S) C), f_3dB = (f_T^-2 + f_RC^-2)^(-1/2). Derived: d_i = 400 nm gives f_T about 73 GHz.
- APD: gain-bandwidth product GBP = M f_3dB at high gain.

Typical:

| Device | Responsivity | Dark current | Bandwidth | Source |
|---|---|---|---|---|
| Waveguide Ge PD, Ge longer than 10 um, d_i 300-400 nm | above 0.8 A/W at 1550 | nA to tens of nA | 50-70 GHz | Liu 2022 |
| Si-contacted lateral PIN | 0.74 A/W (1550), 0.93 A/W (1310) | below 4 nA at -1 V | 67 GHz | Chen 2016 |
| Ge fin, 10 um long | 0.3 A/W (1550) | below 200 nA at -2 V | 265 GHz | Lischke 2021 |
| Ge/Si APD | | | GBP 340 GHz | Kang 2009 |

Design rules:

1. Longer Ge absorbs more but adds capacitance and dark current. At 1310 nm absorption is stronger, so a shorter Ge works.
2. Thin d_i: short transit, high f_T, but more capacitance and dark current. 300-400 nm is the usual compromise.
3. Small area keeps C and R_S low for f_RC.
4. Contacting through doped Si keeps metal away from the optical field (metal absorbs light).
5. Dark current comes mainly from defects at the Ge/Si interface and high local fields.

## Tidy3D chain

1. Optics: mode solver (or FDTD for tapers and short devices) with Ge `Nunley` or measured data. For an FDTD at one wavelength, replace the 16-pole `Nunley` fit by `td.medium_from_nk(n=n, k=k, freq=f0)` with its n and k at that wavelength (4.248 and 0.0261 at 1550 nm) or a measured absorption: in a measured run this was 11 times cheaper (0.30 against about 1.9 FC) and gave the same generation.
2. Generation: keep the `MultiPhysicsMedium` on the optical structures, add a `ModeStructureMonitor` (mode solver, with `colocate=False` and all three of `"Ex"`, `"Ey"`, `"Ez"` in the `ModeSimulation` `fields`) or a `FieldStructureMonitor` (FDTD), and call `optical_generation(...)` on the result. It counts carriers only where the photon energy reaches the band gap of the owning structure, so absorption in silicon, oxide and metal gives none. Check the power balance every time. Code: `coupling.md`, chain C, which also gives the route by hand (for 2.12, see `references/limits.md`, "On 2.12").
3. Charge: a 2D run in reverse bias, "dark" without the generation and "bright" with it (`gen.distributed_generation` appended to `SemiconductorMedium.R`). I_ph = I_bright - I_dark (A/um in 2D, times the device length). Stay in 2D for Ge on Si: a 3D DC solve with the oxide meshed diverged with either linear solver (measured on 2.13.0).
4. Contacts: a `VoltageBC` on `StructureBoundary` of each metal. Use `fermi_dirac=True` for doping of 1e19 cm^-3 and more.
5. Heterojunction: once Si and Ge are both charge-active, set `electron_affinity` on both (Si 4.05 eV, Ge 4.0 eV, `materials.md`), leave the Richardson constants unset, and resolve the Ge/Si interface at the nm scale with a `GridRefinementLine` (rules: `references/api.md`, "Setup rules", and `references/mesh.md`). In a measured case an unresolved offset produced a spurious accumulation layer that flooded the intrinsic region, and with the refined mesh the same setup converged in 13 to 18 iterations. Copying one material's Richardson pair onto both sides moved the dark current at -3 V of a GeSi modulator by 10 % (measured). The interface carries thermionic emission only, with no tunneling term.
6. Physics models: SRH with `HurkxTrapAssistedTunneling` as its `field_enhancement`, radiative, Auger, `HurkxDirectBandToBandTunneling` with A, B, E_0 and sigma set explicitly (`materials.md`), `SelberherrImpactIonization` (APDs, below), and `CanaliFieldDependence` for velocity saturation. In Ge give the Canali model `driving_force="quasi_fermi_gradient"`: with the default electric-field force it diverged in DC at 0.5 V in a measured case.
7. Surface recombination: a `SurfaceRecombinationBC` with `HeterojunctionSurfaceShockleyReedHallRecombination` at the Ge/Si interface, placed with `MediumMediumInterface(mediums=["Ge", "Si"])` (the two names are the model's `sides`), and with `SurfaceShockleyReedHallRecombination` at a Ge/oxide interface. Do not add an interface velocity on top of a 1 ns Ge-on-Si lifetime: that lifetime is measured in films limited by their interface (Geiger 2014).
8. Dark current: run it at `rel_tol` 1e-12 and apply the small-current checks of `references/api.md`, "Convergence" (zero at 0 V, one sign over the reverse biases, unchanged two decades tighter). Measured on a GeSi modulator: independent solves at 1e-12 scattered by up to 9 % at one bias, at 1e-14 they agreed to 0.15 % for 1.5 times the cost, and the 0 V current fell from 0.52 nA to 0.003 nA. With `linear_solver="iterative"` 1e-11 or 1e-12 can be unreachable where the direct solver, the default, converges. Measured on the `ge_waveguide_photodetector` template (2.13.0): the direct solver gave the same reverse dark currents at 1e-10 and 1e-12 within 1e-6, where the iterative one was 9 % off at 0.5 V at 1e-10. The charge q times the integral of the net generation from a `SteadyGenerationRecombinationMonitor` is an independent check of a small current.
9. Capacitance: on a heterojunction detector take C from small-signal AC (`ac_capacitance_voltage`), not from the DC capacitance monitor (`references/api.md`, "Monitors and results", gives the measured gap). The template's lateral Ge PIN gave 0.29 fF/um at 0 V from small-signal AC (measured, 2.13).
10. Frequency response: a small-signal run of a simulation with a `DistributedGeneration` also returns `ac_photocurrent_voltage`, the short-circuit small-signal photocurrent. It includes carrier transit and the device's own RC, not the external circuit (`references/api.md`, "Monitors and results"). Add the load resistance with the returned admittance (`references/metrics.md`, "Photodetectors"). Give Ge a high-field mobility (item 6) before you read a transit-limited bandwidth.

Germanium model: use `td.charge_material_library["Ge"]` (`HighField` for velocity saturation, trap-assisted tunneling and impact ionization). The `HighField` variant builds its two Canali models with the default electric-field force: give both `driving_force="quasi_fermi_gradient"` (item 6) with `updated_copy` of `mobility_n.field_dependence` and `mobility_p.field_dependence`. Its `LowField` variant holds the sourced values in `materials.md` ("Germanium"). Do not copy the Ge electron mobility of the AvalanchePhotodiode or GeSiElectroAbsorptionModulator notebooks: it gives about 1200 cm^2/(V*s) at 1e19 cm^-3, about three times the sourced fits.

## Avalanche photodiodes

- The current AvalanchePhotodiode notebook requires 2.13, which takes the driving force from the band-edge gradient within each material (on 2.12, see `references/limits.md`, "On 2.12").
- Keep impact ionization on in every APD run, diagnostic runs included.
- Formulation: impact ionization takes every gradient within one material: `formulation="Selberherr"` (conduction-band-edge gradient), `"PQ"` (the default, that gradient projected on the carrier current) and `"GradQuasiFermi"` (quasi-Fermi gradient). The AvalanchePhotodiode notebook uses PQ, and the GeSiElectroAbsorptionModulator notebook uses GradQuasiFermi at its Ge/Si heterojunction. In a measured GaInP case the band-edge force stalled at 13.4 V where the quasi-Fermi force converged at every bias.
- Workflow of the 2.13 AvalanchePhotodiode notebook: `rel_tol` 1e-12 and `linear_solver="direct"`, a bias step refined near breakdown, the sweep ended at the last bias that converges (past breakdown there is no DC solution), breakdown read by log interpolation of the dark current at 100 uA, and an error raised if any requested bias did not converge.
- Before reading gain, check that the absorption, charge and multiplication layers deplete as designed. With the paper's nominal doping the Ge never depleted and the quantum efficiency was about 1e-6 (measured). In a measured study the ionization integral was 0.91 to 0.99 at the last converged bias of every sweep that diverged, and 0.88 or less for the sweeps that converged throughout.
- Measured caveats: a bias close to breakdown converged in one run and stalled in another, and Canali velocity saturation in the Ge broke the Newton iteration. `SelberherrImpactIonization` has no temperature dependence.

## Pitfalls

- Ge at 1550 nm: the default library variant is out of range there (valid 2.5-12 um) and gives no absorption, `Palik_LowLoss` is almost lossless, and `Palik_Lossy` is out of range. Use `Nunley` or measured Ge-on-Si data. No built-in fit has strain, which matters near the band edge.
- Generation units: `OpticalGenerationData.generation_rate` is in 1/(um^3 s), and its `distributed_generation` is already in 1/(cm^3 s). For a hand-built rate, `DistributedGeneration.from_rate_um3` converts from 1/(um^3 s).
- A single cross-section assumes no optical decay along the device. Average over the length (`coupling.md`, chain C), or take the generation from a 3D FDTD.
- Absorption in silicon, oxide or metal is not photocurrent, and the built-in generation already leaves it out. Pairs generated in the doped Ge regions are counted but partly recombine before they reach a contact.
- A TCAD dark current is not trustworthy without measured defect and trap data. Prefer measured values.
- There is no transient drift-diffusion: no impulse response from the charge solver.
- A local mode solve with a `ModeStructureMonitor` needs the optional `tidy3d-extras` package. `PermittivityMonitor` in a local mode solve needs it too (checked on 2.12), and `ModeSimulation.epsilon` works without it but has no subpixel averaging.

## Sanity checks

- Power balance: integrated p_abs equals alpha_mode * P_in (0.2 % in the 2.13 AvalanchePhotodiode notebook).
- I_ph <= q * (integral of g over the device): collection cannot exceed generation without gain. R <= 1.25 A/W at 1550 nm without gain.
- Dark current: close to zero at 0 V, one sign over the reverse biases, unchanged when `rel_tol` is two decades tighter.
- f_T estimate: about 73 GHz for d_i = 400 nm. A 500 GHz transit limit for 400 nm Ge means a wrong velocity or geometry.
- APD: in the Huang 2016 device the charge layer depletes near -2 V (punch-through) and the Ge near -6 V, and breakdown (100 uA) is at -10 V measured. -2 V is the punch-through, not the onset of impact ionization. State the bias the gain is referenced to.

## Validation targets

AvalanchePhotodiode (2.13): n_eff 4.3426, absorbed power 7.603e-7 W of 7.63e-7 W guided over the 10 um absorber (0.2 % from the modal attenuation), breakdown of the tuned-doping device at -10.082 V against -10 V measured, and its dark current at 0.84 to 1.12 times the measured one from -2 to -9.5 V. No official example reports a responsivity or a bandwidth: say so.

## Templates

`ge_waveguide_photodetector` (device-template-library catalog, category "Active Devices"): a 3D FDTD with a single-frequency Ge (`td.medium_from_nk` at the `Nunley` n and k, or a measured absorption) and a `FieldStructureMonitor`, then the built-in optical generation in a 2D charge run of a lateral PIN inside the Ge: the sourced Ge model of `materials.md` with a 1 ns SRH lifetime, `StructureBoundary` contacts on the metals, `rel_tol` 1e-12, and the capacitance from small-signal AC. The Si is an insulator in the charge run, so no current crosses the Ge/Si interface. Why lateral: in a vertical PIN (p+ Si under the Ge, n+ Ge on top) the photo-holes must cross the Ge/Si interface, which carries thermionic emission only, over a valence-band offset of about 0.5 eV (from the affinities and band gaps). Measured on the template cross-section (2.13.0, `rel_tol` 1e-12, affinities Si 4.05 eV and Ge 4.0 eV, Richardson constants unset, a 2 nm `GridRefinementLine` at the interface): with `linear_solver="iterative"` the vertical stack's dark run converged and its bright run diverged at 0 V. With the direct solver the bright run converged and collected 2.1 % of the generated pairs at 0 V, 13 % at 0.25 V, 55 % at 0.5 V and 97 % at 1 V and 2 V. The lateral PIN collected 99 % from 0 V with the direct solver (responsivity 1.007 A/W at 0 V, dark current 2.02 nA at 1 V over 10 um), and the iterative solver gave the same values. So a vertical Ge-on-Si stack needs about 1 V of reverse bias to collect fully on this cross-section, and the direct solver, the default, for its bright run. The AvalanchePhotodiode notebook is a vertical stack too: there the photo-electrons cross into the Si, where the conduction-band offset is about 0.05 eV. For another layout, build the chain from `references/coupling.md` (Chain C: optics -> charge), and check `dc_convergence` at every bias.

Sources: Liu 2022 (J. Semicond. 43(6), 060202), Chen 2016 (Opt. Express 24(5), 4622), Lischke 2021 (Nat. Photonics 15, 925), Kang 2009 (Nat. Photonics 3, 59), Ishikawa 2005 (J. Appl. Phys. 98, 013501), Geiger 2014 (Appl. Phys. Lett. 104, 062106), Huang 2016 (Optica 3(8), 793), AvalanchePhotodiode notebook.
