# Tidy3D Device Template Catalog

**Read this whole file before you act.** Some hosts cut long files when they load them. If yours shows only part of this file, or says the output was truncated, read the missing lines before you continue.

Parametric starter simulations for common photonic device builds. They are
starting points, not validated designs. Each template is a self-contained Python
file with metadata and an importable builder:

- `TEMPLATE`: metadata dict with the template id, category, simulation type,
  parameters, monitors, tags, and usage notes.
- `build(**params)`: returns the Tidy3D object using defaults from
  `TEMPLATE["parameters"]`, overridden by any provided keyword arguments.

The object a template returns follows its `sim_type`: FDTD templates return
`td.Simulation`, MODE templates return `td.ModeSimulation`, and the active-device
HEAT_CHARGE templates return `td.HeatChargeSimulation` (the first stage).

Active-device templates run in stages, listed in their `STAGES` constant.
`optical_stage(tcad_data=None, optical_sim=None, **params)` turns the heat or
charge result into `{bias_or_power: td.ModeSimulation}` with perturbed media
on one pinned grid; solve the entries in the cloud as one `td.web.Batch`
(estimate and consent first), or locally with `run_local()` only when the
user asks. `figures_of_merit(...)` returns named metrics with units, and
`VALIDATION` lists expected values with their sources. Each `VALIDATION`
entry also lists, in `params`, the parameters it was computed with (overrides
of the defaults; `{}` means the defaults). Reproduce an entry with
`build(**entry["params"])` and use the same params in every later stage. Do not
compare a run with other parameters, such as the defaults, with an entry whose
`params` are not empty. The `active-devices` skill explains the physics and the
chains.

## Waveguides

- **`euler_bend`** - Euler Waveguide Bend (FDTD). 90-degree Euler (clothoid)
  bend on SOI: curvature ramps linearly from zero to 1/bend_radius at the
  45-degree midpoint and back, so the straight arms join with no curvature
  discontinuity. Input along +X at y=0, output along +Y at the Euler end point,
  about 1.9 x bend_radius from the origin -- a larger footprint than a circular
  bend of the same minimum radius. `bend_radius` is the minimum radius, reached
  only at the midpoint.
  Params: `wg_width, wg_height, bend_radius, wavelength_center,
  wavelength_span, num_freqs, core_n, clad_n`.
  File: `assets/templates/waveguides/euler_bend.py`

- **`fiber_mode`** - Step-Index Fiber (MODE). Step-index optical fiber
  cross-section mode analysis. Circular core in a cladding medium.
  Params: `core_radius, core_n, clad_n, wavelength_center, wavelength_span,
  num_freqs, num_modes`.
  File: `assets/templates/waveguides/fiber_mode.py`

- **`rib_waveguide_mode`** - Rib Waveguide (MODE). SOI rib waveguide
  cross-section mode analysis. A rib waveguide has a partially etched slab
  (unlike a strip waveguide which is fully etched).
  Params: `rib_width, total_height, slab_height, wavelength_center,
  wavelength_span, num_freqs, num_modes, core_n, clad_n`.
  File: `assets/templates/waveguides/rib_waveguide_mode.py`

- **`ridge_waveguide_mode`** - Ridge Waveguide (MODE). Ridge waveguide
  cross-section mode analysis. A rectangular silicon core sits on top of a
  SiO2 substrate.
  Params: `ridge_width, ridge_height, sub_height, wavelength_center,
  wavelength_span, num_freqs, num_modes, core_n, sub_n`.
  File: `assets/templates/waveguides/ridge_waveguide_mode.py`

- **`slot_waveguide_mode`** - Slot Waveguide (MODE). SOI slot waveguide
  cross-section mode analysis. Two high-index silicon rails separated by a
  narrow low-index slot; the electric field is strongly enhanced in the slot
  due to the discontinuity of the normal E-field at high-contrast
  interfaces.
  Params: `rail_width, slot_width, wg_height, wavelength_center,
  wavelength_span, num_freqs, num_modes, core_n, clad_n`.
  File: `assets/templates/waveguides/slot_waveguide_mode.py`

- **`strip_waveguide_fdtd`** - Strip Waveguide (FDTD). Straight SOI strip
  waveguide FDTD simulation to measure mode transmission and insertion plus
  numerical loss. Built using the gdstk-based straight_waveguide helper.
  Params: `wg_width, wg_height, wg_length, wavelength_center,
  wavelength_span, num_freqs, core_n, clad_n`.
  File: `assets/templates/waveguides/strip_waveguide_fdtd.py`

- **`strip_waveguide_mode`** - Strip Waveguide (MODE). SOI strip waveguide
  cross-section mode analysis. Solves for guided modes across a wavelength
  range to extract effective index, group index, and mode field profiles.
  Params: `wg_width, wg_height, wavelength_center, wavelength_span,
  num_freqs, num_modes, core_n, clad_n`.
  File: `assets/templates/waveguides/strip_waveguide_mode.py`

- **`taper_fdtd`** - Waveguide Taper / Size Converter (FDTD). Linear or
  Euler taper between two waveguide widths. SOI strip taper built with gdstk
  RobustPath segment width transition.
  Params: `wg_width_in, wg_width_out, wg_height, taper_length,
  taper_profile, wavelength_center, wavelength_span, num_freqs, core_n,
  clad_n`.
  File: `assets/templates/waveguides/taper_fdtd.py`

## Splitters

- **`mmi_1xN_fdtd`** - 1xN MMI Power Splitter (FDTD). Generic 1xN multimode
  interference power splitter on SOI. One input waveguide feeds an MMI
  section of length set by the N-fold self-imaging condition; N output
  waveguides at uniform spacing collect the imaged copies. Linear tapers join
  the access waveguides to the MMI, and an input mode monitor reads the
  reflection. The default `mmi_length=0` uses `analytic_length()` (slab
  effective index and effective width, free). Fine-tuning, only on request:
  `mmi_mode_simulation()` is a billed cloud mode solve of the MMI
  cross-section, and `length_from_modes()` turns its two lowest TE modes into
  the length. `taper_length=0` means no taper.
  Params: `N, wg_width, wg_height, mmi_width, mmi_length, output_separation,
  taper_width, taper_length, wavelength_center, wavelength_span, num_freqs,
  core_n, clad_n`.
  File: `assets/templates/splitters/mmi_1xN_fdtd.py`

- **`mmi_2x2`** - 2x2 MMI Power Splitter (FDTD). 2x2 multimode interference
  (MMI) coupler on SOI. Two input and two output waveguides connected via
  cosine S-bends to a multimode region.
  Params: `wg_width, wg_height, mmi_width, mmi_length, gap, s_bend_offset,
  s_bend_length, wavelength_center, wavelength_span, num_freqs, core_n,
  clad_n`.
  File: `assets/templates/splitters/mmi_2x2.py`

- **`y_junction`** - Y-Junction Splitter (FDTD). 1x2 Y-branch power
  splitter. A single input waveguide tapers into a wider junction region
  that splits into two output waveguides.
  Params: `wg_width, wg_height, junction_length, bend_length, bend_offset,
  output_width, wavelength_center, wavelength_span, num_freqs, core_n,
  clad_n`.
  File: `assets/templates/splitters/y_junction.py`

## Couplers

- **`directional_coupler`** - Directional Coupler (FDTD). Symmetric
  directional coupler with S-bend input/output arms built using the gdstk
  directional_coupler helper. Two waveguides are brought into close
  proximity over a coupling region with cosine S-bends.
  Params: `wg_width, wg_height, gap, coupling_length, wg_spacing_in,
  bend_length, arm_length, wavelength_center, wavelength_span, num_freqs,
  core_n, clad_n`.
  File: `assets/templates/couplers/directional_coupler.py`

- **`edge_coupler_fdtd`** - Edge Coupler / Inverse Taper (FDTD).
  Inverse-taper edge coupler for fiber-to-chip coupling. A narrow waveguide
  tip (~150-200 nm) tapers up to the standard strip width over a long
  (~50-200 um) adiabatic transition; the cladding is large enough to support
  the fiber's mode-field diameter.
  Params: `tip_width, wg_width, wg_height, taper_length, cladding_thickness,
  fiber_mfd, wavelength_center, wavelength_span, num_freqs, core_n, clad_n`.
  File: `assets/templates/couplers/edge_coupler_fdtd.py`

- **`waveguide_crossing`** - Waveguide Crossing (FDTD). Low-loss waveguide
  crossing using cosine-shaped tapers that expand the mode at the
  intersection to minimize diffraction loss and crosstalk. Four-port
  90-degree crossing.
  Params: `wg_width, wg_height, taper_width, taper_length,
  wavelength_center, wavelength_span, num_freqs, core_n, clad_n`.
  File: `assets/templates/couplers/waveguide_crossing.py`

## Interferometers

- **`mzi_fdtd`** - Mach-Zehnder Interferometer (FDTD). Passive Mach-Zehnder
  interferometer with a Y-splitter / Y-combiner pair and two parallel arms.
  The splitter and the combiner use the `y_junction` layout (optimized
  junction body and sine S-bends). An arm-length difference (delta_L), made
  by an upper-arm detour of 5 um radius arcs, introduces a path-length
  imbalance that produces cosine fringes in the output spectrum.
  Params: `wg_width, wg_height, junction_length, junction_width, bend_length,
  arm_separation, arm_length, delta_L, delay_bend_radius, wavelength_center,
  wavelength_span, num_freqs, core_n, clad_n`.
  File: `assets/templates/interferometers/mzi_fdtd.py`

## Polarization

- **`psr_fdtd`** - Bi-level Taper Polarization Splitter-Rotator (FDTD).
  Broadband PSR on SOI. A bi-level taper (a partially etched slab beside the
  input waveguide) converts the input TM0 mode into TE1, and a long adiabatic
  coupler moves it into the bottom waveguide as TE0; an input TE0 stays in the
  top waveguide. S-bends separate the two outputs. The device is over 0.5 mm
  long, so a run is large: estimate the cost first.
  Params: `wg_width_input, taper_width_mid, slab_width_max, taper_width_out,
  bottom_width_start, top_width_out, bottom_width_out, gap, taper_length,
  straight_length, coupler_length, top_straight_length, bend_radius,
  bend_angle, wg_height, slab_height, sidewall_angle, wavelength_center,
  wavelength_span, num_freqs, core_n, clad_n`.
  File: `assets/templates/polarization/psr_fdtd.py`

## Resonators

- **`add_drop_ring`** - Add-Drop Ring Resonator (FDTD). Add-drop ring
  resonator: a ring coupled to two bus waveguides (input/through on top,
  add/drop on bottom). The through-port shows resonance dips while the
  drop-port shows resonance peaks.
  Params: `ring_radius, wg_width, wg_height, gap, wavelength_center,
  wavelength_span, num_freqs, core_n, clad_n`.
  File: `assets/templates/resonators/add_drop_ring.py`

- **`ring_resonator`** - Ring Resonator (FDTD). All-pass ring resonator: a
  ring coupled to a straight bus waveguide, built using the gdstk
  ring_resonator and straight_waveguide helpers. The through-port
  transmission shows resonance dips.
  Params: `ring_radius, wg_width, wg_height, gap, wavelength_center,
  wavelength_span, num_freqs, core_n, clad_n`.
  File: `assets/templates/resonators/ring_resonator.py`

## Filters

- **`bragg_grating`** - Waveguide Bragg Grating (FDTD). Waveguide Bragg
  grating on SOI: a straight waveguide with periodic sidewall corrugations
  that create a distributed Bragg reflector. Produces a stop-band around the
  Bragg wavelength.
  Params: `wg_width, wg_height, corrugation_width, period, num_periods,
  wavelength_center, wavelength_span, num_freqs, core_n, clad_n`.
  File: `assets/templates/filters/bragg_grating.py`

## Gratings

- **`grating_coupler`** - Grating Coupler (FDTD). Uniform grating coupler on
  SOI for fiber-to-chip vertical coupling. Periodic partially-etched teeth
  on a silicon slab couple light from an angled fiber into the waveguide. The
  slab and teeth are infinite in Y; `sim_y_span` controls the finite simulated
  and monitored Y span.
  Params: `sim_y_span, wg_height, etch_depth, num_periods, period,
  fill_factor, fiber_angle, box_thick, wavelength_center, wavelength_span,
  num_freqs, core_n, clad_n`.
  File: `assets/templates/gratings/grating_coupler.py`

## Cavities

- **`nanobeam_phc_fdtd`** - Nanobeam Photonic-Crystal Cavity (FDTD). 1D
  photonic-crystal nanobeam cavity in SOI: a straight waveguide with a
  periodic line of air holes acting as Bragg mirrors, plus a tapered defect
  region in the middle that localizes a high-Q optical mode. Uses
  GeometryArray (v2.11+) to lay out the periodic mirror hole rows
  efficiently.
  Params: `wg_width, wg_height, hole_radius, period, num_periods_mirror,
  num_periods_taper, taper_period_ratio, wavelength_center, wavelength_span,
  core_n, clad_n`.
  File: `assets/templates/cavities/nanobeam_phc_fdtd.py`

## Metasurfaces

- **`metalens`** - Metalens Unit Cell (FDTD). Metalens unit cell: a single
  dielectric nano-pillar on a SiO2 substrate with periodic boundary
  conditions. By sweeping pillar_radius, the transmitted phase can be mapped
  to design a phase-gradient metalens.
  Params: `pillar_radius, pillar_height, period, sub_thick, pillar_n, sub_n,
  wavelength_center, wavelength_span, num_freqs`.
  File: `assets/templates/metasurfaces/metalens.py`

- **`structural_color`** - Dielectric Structural Color (FDTD).
  All-dielectric structural color unit cell: a periodic arrangement of
  dielectric layers (Si3N4, TiO2, SiO2) on a glass substrate. PlaneWave
  excitation with periodic boundaries simulates an infinite array.
  Params: `period, gap, sio2_thick, tio2_thick, si3n4_thick, sub_thick,
  sub_n, si3n4_n, tio2_n, sio2_layer_n, wavelength_center, wavelength_span,
  num_freqs`.
  File: `assets/templates/metasurfaces/structural_color.py`

## Active Devices

- **`metal_heater_phase_shifter`** - Metal-Heater Thermo-Optic Phase Shifter
  (HEAT + mode). Steady 2D heat solve of a TiN heater above an SOI strip
  waveguide on the MetalHeaterPhaseShifter stack (wafer heat sink, 2 um BOX,
  heater 2 um above the core), then an optical stage: delta n_eff, phase
  over the heater length and P_pi. Stages: build() -> heat (billed);
  optical_stage(data) -> {power: ModeSimulation} -> one cloud batch;
  figures_of_merit().
  Params: `wavelength, wg_width, wg_height, box_thickness, cladding_thickness,
  cladding_gap, heater_width, heater_thickness, heater_length, heater_power,
  optical_powers, wafer_thickness, domain_width, ambient_temperature,
  top_transfer_coeff, k_si, k_sio2, k_metal, n_si, n_sio2, dn_dT_si,
  dn_dT_sio2, mode_plane_width, mode_plane_height, mesh_dl_interface,
  mesh_dl_bulk`.
  File: `assets/templates/active_devices/metal_heater_phase_shifter.py`

- **`heater_thermal_crosstalk`** - Heater Thermal Crosstalk Between Two
  Waveguides (HEAT + mode). Steady 2D heat solve of two strip waveguides at a
  set pitch with a heater over one, on the Cornerstone stack of Pant et al.
  2021, with an optional air isolation trench. Gives the temperature rise in
  both guides (core mean and centre point) and, from the optical stage (cloud
  mode solves), the parasitic phase in the neighbour and the phase crosstalk
  ratio. Its validation targets rebuild setup 1 of Pant et al.
  (include_heated_core=False).
  Params: `wavelength, wg_width, wg_height, pitch, box_thickness,
  cladding_thickness, heater_width, heater_thickness, heater_length,
  heater_power, optical_powers, trench_width, substrate_thickness,
  domain_width, domain_center_x, include_heated_core, ambient_temperature,
  top_transfer_coeff, k_si, k_sio2,
  k_metal, n_si, n_sio2, dn_dT_si, dn_dT_sio2, optical_target,
  mode_plane_width, mode_plane_height, mesh_dl_interface, mesh_dl_bulk`.
  File: `assets/templates/active_devices/heater_thermal_crosstalk.py`

- **`transient_heater_response`** - Transient Thermo-Optic Heater Response
  (unsteady HEAT). Unsteady 2D heat solve of a heater switched on at t = 0
  (TransientThermoOpticShifter stack). rise_curve(data) gives the mean core
  temperature over time; figures_of_merit() gives the 10-90 % rise time (equal
  to the fall time), the rise reached and a settled flag. No optical stage:
  the phase follows the core temperature.
  Params: `wg_width, wg_height, box_thickness, cladding_gap,
  oxide_above_heater, heater_width, heater_thickness, heater_length,
  heater_power, substrate_thickness, domain_width, ambient_temperature,
  top_transfer_coeff, k_si, k_si_film, k_sio2, k_metal, time_step,
  total_time_steps, mesh_dl_interface, mesh_dl_bulk`.
  File: `assets/templates/active_devices/transient_heater_response.py`

- **`thermo_optic_ring_tuning`** - Thermo-Optic Ring Resonator Tuning (HEAT +
  bent mode). Steady 2D heat solve of a heated ring cross-section, then the
  bent mode of the ring (bend radius set, group index from the solver) in a
  optical stage (cloud mode solves). figures_of_merit() gives the resonance shift in pm/mW
  and pm/K, the FSR and the power for one FSR. Accurate for rings much larger
  than the heat spreading; a full 3D heat + FDTD ring is far more expensive.
  Params: `wavelength, wg_width, wg_height, ring_radius, heated_fraction,
  box_thickness, cladding_thickness, cladding_gap, heater_width,
  heater_thickness, heater_power, optical_powers, wafer_thickness,
  domain_width, ambient_temperature, top_transfer_coeff, k_si, k_sio2,
  k_metal, n_si, n_sio2, dn_dT_si, dn_dT_sio2, mode_plane_width,
  mode_plane_height, mesh_dl_interface, mesh_dl_bulk`.
  File: `assets/templates/active_devices/thermo_optic_ring_tuning.py`

- **`doped_si_heater_phase_shifter`** - Doped-Silicon Heater Thermo-Optic Phase
  Shifter (CHARGE + heat + mode). The heater is the doped silicon itself: a
  current across an SOI rib through a P++ - P - P++ resistor heats the
  waveguide (Joule heating). Stage 1 is one non-isothermal 2D Charge solve
  (SteadyChargeDCAnalysis: drift-diffusion and heat together, with current,
  carriers and temperature per bias), after the ThermoOpticDopedModulator
  notebook, at the default charge tolerances (the notebook tightens rel_tol
  to 1e-12). The wafer is an electrical
  insulator with silicon heat properties, so it conducts heat without a
  floating charge region. optical_stage applies the temperature and the
  carriers for cloud mode solves. figures_of_merit gives delta n_eff, the
  phase, the electrical power and P_pi. Constant mobilities (assumption).
  Params: `wavelength, rib_width, total_height, slab_height, slab_width,
  contact_width, p_doping, heavy_doping, heavy_doping_edge,
  heavy_doping_transition, mobility_n, mobility_p, bias_voltages,
  heater_length, box_thickness, cladding_thickness, wafer_thickness,
  domain_width, ambient_temperature, top_transfer_coeff, k_si, k_sio2,
  dn_dT_si, dn_dT_sio2, mesh_dl_si`.
  File: `assets/templates/active_devices/doped_si_heater_phase_shifter.py`

- **`pn_junction_modulator`** - PN-Junction Carrier-Depletion Phase Shifter
  (CHARGE). Two stages: a 2D drift-diffusion solve of a lateral PN junction in
  an SOI rib (x-z cross-section, reverse bias on the N contact, Fermi-Dirac
  statistics, carriers and C(V)), then optical_stage turns the carriers into
  an index change (Nedeljkovic-Soref-Mashanovich) for cloud mode solves.
  figures_of_merit gives delta n_eff, V_pi*L, loss and V_pi*L*alpha. The
  default sweep is a uniform 0.5 V grid with 1 mV points around 0 V and 4 V,
  so the capacitance at those two biases is the local dQ/dV.
  Params: `rib_width, total_height, slab_height, slab_width, contact_width,
  p_doping, n_doping, junction_offset, contact_doping, contact_doping_width,
  bias_voltages, temperature, wavelength, junction_mesh_dl`.
  File: `assets/templates/active_devices/pn_junction_modulator.py`

- **`pin_phase_shifter`** - PIN Carrier-Injection Phase Shifter and VOA
  (CHARGE). Two stages: forward-biased PIN diode across an SOI rib (anode
  swept, carrier injection into the undoped core, Fermi-Dirac statistics),
  then optical_stage for cloud mode solves. figures_of_merit gives delta
  n_eff, V_pi*L, the added loss for a VOA and, with the current, P_pi.
  On the default direct linear solver the forward currents are resolved
  from 0.3 V at the default tolerance.
  Params: `rib_width, total_height, slab_height, slab_width, contact_width,
  intrinsic_half_width, doping, bias_voltages, temperature, wavelength,
  junction_mesh_dl`.
  File: `assets/templates/active_devices/pin_phase_shifter.py`

- **`depletion_ring_modulator`** - Carrier-Depletion Microring Modulator
  (CHARGE). Two stages: the PN rib cross-section of a ring (reverse bias),
  then optical_stage with the group index for cloud mode solves.
  figures_of_merit applies the all-pass ring model: resonance shift (pm/V),
  FSR, loaded Q, extinction ratio and insertion loss at the best laser
  detuning.
  Params: `rib_width, total_height, slab_height, slab_width, contact_width,
  p_doping, n_doping, junction_offset, contact_doping, contact_doping_width,
  bias_voltages, temperature, wavelength, junction_mesh_dl, ring_radius,
  junction_fraction, power_coupling, passive_loss_dB_per_cm`.
  File: `assets/templates/active_devices/depletion_ring_modulator.py`

- **`moscap_phase_shifter`** - MOS-Capacitor (SISCAP) Accumulation Phase
  Shifter (CHARGE). Two stages: the SISCAP of the SISCAPModulator example at
  1310 nm (p-type polysilicon over n-type SOI across a 5 nm gate oxide),
  accumulated with Fermi-Dirac statistics, a 0.4 nm charge mesh across the
  oxide and the direct linear solver, then optical_stage on a 0.0125 nm
  optical grid across the gate for cloud mode solves. figures_of_merit gives
  delta n_eff, deg/mm, V_pi*L, the loss over the 1.2 to 2.2 V swing and the
  capacitance at both ends of the sweep, which match the example's printed
  values.
  Params: `overlap_width, bottom_height, gate_oxide, top_height, layer_extent,
  heavy_start, body_doping, contact_doping, bias_voltages, temperature,
  wavelength, gate_mesh_dl`.
  File: `assets/templates/active_devices/moscap_phase_shifter.py`

- **`pn_small_signal_bandwidth`** - PN Phase-Shifter Capacitance and RC
  Bandwidth (CHARGE, small-signal AC). Small-signal AC (SSAC) of the PN rib
  phase shifter at the reverse biases in ssac_voltages (at_voltages set), 1 GHz
  to 1 THz, read from ac_admittance_voltage and ac_capacitance_voltage
  (passive terminal convention). figures_of_merit fits
  Y = jwC_p + jwC_j/(1 + jwR_sC_j) for R_s, C_j and C_p, then the intrinsic
  RC bandwidth and the 3 dB bandwidth of a lumped arm driven through 50 ohm.
  The DC sweep brackets every SSAC bias with points 1 mV either side, so the
  monitor's central-difference C at that bias is a local dQ/dV that can be
  compared with the SSAC capacitance.
  Params: `rib_width, total_height, slab_height, slab_width, contact_width,
  p_doping, n_doping, junction_offset, contact_doping, contact_doping_width,
  bias_voltages, ssac_voltages, ac_amplitude, freq_min, freq_max,
  num_ac_freqs, temperature, wavelength, junction_mesh_dl`.
  File: `assets/templates/active_devices/pn_small_signal_bandwidth.py`

- **`ge_waveguide_photodetector`** - Ge-on-Si Waveguide Photodetector, Lateral
  PIN in the Ge (FDTD + CHARGE). Optics first, then charge (tidy3d 2.13).
  build() is a 3D FDTD run: a Si rib under a Ge absorber (single-frequency
  Ge optics from the Nunley fit, or a measured absorption), and a
  FieldStructureMonitor over the Ge feeds the built-in optical generation,
  and power_balance() and modal_absorption_per_cm() check the absorbed power.
  charge_stage() is the 2D CHARGE run of the cross-section: a lateral PIN
  inside the Ge (p+ and n+ sides, metal contacts on the Ge top with
  StructureBoundary conditions, Si an insulator for the charge solve,
  rel_tol 1e-12). A dark run (small-signal AC, which also gives the
  capacitance) and a bright run give the photocurrent; figures_of_merit()
  gives responsivity, quantum efficiencies, collection, dark current and
  analytic RC and transit bandwidths. The notes give the measured reason for
  the lateral layout: it collects fully from 0 V.
  Params: `wavelength, wavelength_span, num_freqs, si_width, si_thickness,
  slab_thickness, ge_width, ge_thickness, ge_length, ge_absorption_per_cm,
  doped_width, contact_doping, ge_background_doping, contact_width,
  ge_srh_lifetime, reverse_bias_voltages, input_power`.
  File: `assets/templates/active_devices/ge_waveguide_photodetector.py`

## Summary

**34 templates** across 11 categories.
Simulation types: FDTD (19), MODE (5), HEAT_CHARGE (10). When extending this catalog, keep one entry per
`.py` file and update the summary counts.
