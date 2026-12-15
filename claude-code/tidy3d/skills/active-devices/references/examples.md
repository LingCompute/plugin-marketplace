# Official Tidy3D examples for active devices

Start from the closest official example, then adapt it. URLs follow `https://docs.flexcompute.com/projects/tidy3d/en/latest/notebooks/<Name>.html` (also `https://www.flexcompute.com/tidy3d/examples/notebooks/<Name>/`).

**Versions.** The current heat and charge notebooks below declare tidy3d 2.13.0 as their minimum version, except CPOHeat, HeatSolver, SiGeCarrierConfinementPhaseShifter and GalliumOxideSchottkyDiode (2.12.0). A page built from an older version can show other numbers and older settings: compare against the version the user runs.

**Validation targets.** The numbers below are the ones the current notebooks print in their executed output, or state in their text where marked "text". Paper and measured values are marked as such: they are what a notebook compares against, not its result. Many results are figures only, and those are marked. Accept about 1-2 % for quantities derived from n_eff. A target is valid only for its own wavelength, doping, bias range and geometry: do not compare a result at 1310 nm with a 1550 nm number, or a different doping with the published one.

## Heat and thermo-optic

| Notebook | Device and chain | Published numbers |
|---|---|---|
| MetalHeaterPhaseShifter | TiN heater 2 um above a 500 x 220 nm Si strip. 2D heat -> perturbation -> mode solver. Current 0 to 7.4 mA | Phase over 320 um at 7.4 mA: 3.7608 rad (reference from other thermal and mode solvers: 3.7957 rad). delta n_eff: figure only |
| TransientThermoOpticShifter | TiN strip vs N++ doped-Si rib heaters, 320 um. Steady + `UnsteadyHeatAnalysis` | P_pi 23.9 mW (TiN) and 25.2 mW (N++): the paper's values, used as inputs. Loss 0.0 dB/cm (strip) and 0.315 dB/cm (rib). Time curves: figures only |
| ThermoOpticDopedModulator | p++/p/p++ heater inside a rib at 2 um wavelength, bias 0 to 4.5 V. Self-heating charge (Joule + recombination heat) -> mode solver. `rel_tol` 1e-12 | About 40 mW for pi over 100 um (text) |
| HeatDissipationSOI | Heat spreading from a TiN heater to nearby waveguides (crosstalk). Heat only | Measured data used for validation (paper experiment): delta T at heater offsets 0, 2, 4, 6, 8 um = 37.9, 20.48, 6.93, 3.06, 2.34 K at 13 mW. The Tidy3D curve: figure only |
| ThermallyTunedRingResonator | 5 um ring with a TiN ring heater driven by a voltage. 3D conduction + heat (`HeatFromElectricSource`) -> 3D FDTD | 0.65 V: 14.68 mA, 44.3 Ohm, 9.54 mW. Resonance 1543.33 -> 1547.67 nm (4.33 nm), 0.454 nm/mW. The notebook says it costs more than 10 FlexCredits |
| TransparentHeaterPhaseShifter | Hydrogen-doped indium oxide heater on a silicon nitride waveguide at 532 nm. Steady and transient heat -> mode solver. Air-trench depth sweep | Without trenches (TE): dn_eff 7.27e-3, L_pi 36.6 um, P_pi 16.88 mW. Optimum trench 1.10 um deep: P_pi 3.99 mW (TE) and 4.27 mW (TM), 10-90 % time 3.03 us. The notebook says it costs about 8.5 FlexCredits |
| CPOHeat | Package-scale heat and ring-heater crosstalk. Heat only | Figures only |
| PhotoThermalWaveguides | All-optical: FDTD absorption -> `HeatSource` -> heat -> FDTD | Figures only |
| HeatSolver | Heat solver against analytic solutions | Figures only |

## Charge and carrier modulators

| Notebook | Device and chain | Published numbers |
|---|---|---|
| ChargeSolver | Reverse-biased PN rib (depletion). Charge sweep -0.5 to 4 V -> free-carrier model -> mode solver. `rel_tol` 1e-11 | About 3 V for a pi phase shift per cm of length (text, the phase plot is per cm). Simulated C-V: figure only. The measured C-V it plots: 0.223 fF/um at 0 V and 0.150 fF/um at 4 V |
| SSACSeriesResistance | The ChargeSolver PN rib. DC C-V, then small-signal AC and a junction-circuit fit | DC C-V within 1.7 % (mean) and 3.2 % (max) of the measured data. Fitted R_s 20.90 to 21.02 kohm*um and C_j 0.2012 fF/um at 0 V, 0.1216 fF/um at 4 V. DC and small-signal C within 0.61 %. Intrinsic RC cutoff 37.84 GHz at 0 V to 62.25 GHz at 4 V |
| MachZehnderModulator | Forward-biased PIN (injection), 200 um arm, 0 to 1.2 V. Charge -> sampled free-carrier table -> mode solver -> MZI FDTD | V_pi about 0.95 V (text, paper 1.15 V). The full-MZI FDTD section costs over 15 FlexCredits (its statement) |
| PINMachZehnder | Forward PIN with self-heating, 0.5 to 1.3 V. Three thermal models | Figures only (no optical step) |
| SiGeCarrierConfinementPhaseShifter | Forward PIN with a Si0.9Ge0.1 rib core on a Si slab, against an all-Si control, at 1550 nm. Charge -> mode solver | At the bias of equal injection current (0.90 V SiGe, 0.92 V Si): dn_eff -2.93e-3 against -1.42e-3. Length for pi 264.4 um against 547.2 um |
| VerticalPINSSAC | Vertical Si PIN capacitance by small-signal AC, -2 V, 0.1 to 100 GHz | C within 0.32 % of the parallel-plate value. The C values: figure only |
| SISCAPModulator | MOS capacitor: p-type polysilicon over n-type SOI (5e17 cm^-3), 5 nm oxide, 1310 nm. DC 0 to 2.4 V, small-signal AC at 1.2, 1.6 and 2.2 V, mode solver. `linear_solver="direct"` | C 0.998 fF/um at 0 V and 3.350 fF/um at 2.4 V. Over 1.2 to 2.2 V: delta n_eff -2.930e-4, 81 deg/mm, V_pi*L 2.24 V*mm, loss 1.11 and 2.43 dB/mm. R_s 29.15, 28.62 and 28.07 kohm*um and RC cutoff 1.98, 1.79 and 1.72 GHz at 1.2, 1.6 and 2.2 V |

## Photodetectors and electro-absorption

| Notebook | Device and chain | Published numbers |
|---|---|---|
| AvalanchePhotodiode | Si-Ge waveguide APD (Huang 2016), vertical Si/Ge stack with electron affinities, 1550 nm. Mode solver -> built-in optical generation -> charge, dark and bright, with the paper's doping and a tuned doping. `rel_tol` 1e-12, `linear_solver="direct"`. Stops with an error at any unconverged bias | n_eff 4.3426. Absorbed power 7.6026e-7 W of an assumed 7.63e-7 W guided power. Breakdown (current at 100 uA, log interpolation): -10.082 V with the tuned doping (measured -10 V). The paper's doping stays below 100 uA down to -12 V. No responsivity, gain or bandwidth reported |
| GeSiElectroAbsorptionModulator | GeSi (0.8 % Si) lateral PIN Franz-Keldysh EAM, -3 to +0.75 V. Charge field -> user absorption model -> mode solver at 1.52 to 1.58 um. `rel_tol` 1e-13 | Mean field in the intrinsic region 11.6 kV/cm at 0 V and 54.1 kV/cm at -3 V (paper: about 12 and 74 kV/cm). Dark current at -3 V: 170.7 nA simulated, 223.0 nA measured. Paper: FoM 1.35 at 1543.6 nm, IL 3.89 dB, ER 5.24 dB (the notebook's FoM, IL and ER: figures only) |

## Pockels (no template)

| Notebook | Device and chain | Published numbers |
|---|---|---|
| TFLNTidy3d | X-cut thin-film LN MZM. RF mode of the electrode -> field per volt -> delta n -> anisotropic custom medium -> optical mode | Optical n_eff 1.85, n_g 2.20 (text). V_pi*L push-pull 3.25 V*cm |
| SiliconOrganicHybrid | Organic EO material in a Si slot. RF mode -> optical mode | V_pi*L push-pull 0.49 V*cm with r33 = 144 pm/V |

These two notebooks take the RF mode from the Flexcompute RF classes (the RF route, for 2.12 see `references/limits.md`, "On 2.12"): TFLNTidy3d imports the separate `flexcompute-rf` package (`flexcompute.rf.tidy3d`), which is not installed by default, and SiliconOrganicHybrid still imports `tidy3d.rf`, which warns that it is deprecated in favour of that package. From 2.13 the static-field route is `ElectroOpticPerturbation` (`references/limits.md`), and no official notebook uses it yet.

## Related (no photonic charge device)

Charge notebooks for electronic devices that show solver features: MOSCapacitorMOSFET (`linear_solver="direct"`, masks unconverged biases, threshold 0.582 V from the peak transconductance against 0.548 V in closed form, subthreshold swing 95.71 mV/dec against 95.74 in closed form), GaInPGaAsBandOffset (heterojunction band offsets recovered: 0.239 eV and 0.219 eV against inputs 0.239 and 0.220 eV), GalliumOxideSchottkyDiode (figures only), LEDEfficiencyDH (`linear_solver="direct"`, its simulated efficiency against the measured one, for example 0.603 against 0.594 at 22.5 A/cm^2).

No electrical solver: SiWaveguideTPA (two-photon and free-carrier absorption in FDTD, mode area about 1.6 um^2), KerrSidebands, BistablePCCavity, TimeModulationTutorial (`ModulationSpec`), PlasmonicPhotothermalHeating, GrapheneMetamaterial.

## Patterns in the examples to avoid or update

- Older versions of the charge notebooks (2.12 and before, still served by some mirrors) use loose charge tolerances (`rel_tol` 1e-4 to 1e-6, even 1e2 in the old APD notebook). Do not loosen `rel_tol` (SKILL.md rule 9). The MachZehnderModulator text still mentions a relative tolerance of 1e-5, while its code uses the defaults.
- Most notebooks never read `dc_convergence`. Read it at every bias yourself (SKILL.md rule 9). AvalanchePhotodiode stops at an unconverged bias, MOSCapacitorMOSFET masks unconverged biases, and SISCAPModulator prints the convergence of every bias: follow them.
- Some notebooks set non-default solver limits or CFL bounds (`max_pseudo_steps`, `cfl_number`, `cfl_min`, `preconditioner_iterations`). Do not copy them into another setup: tidy3d warns on them, and the fixes for a stalled bias are in `references/api.md`, "Convergence". Several notebooks also set `linear_solver="direct"`, which is the charge default on 2.13.0.
- ThermoOpticDopedModulator asks for a 5 nm junction refinement but leaves `relative_min_dl` at its default, so in its 20 um wide domain the smallest cell is clamped to 20 nm. Set `relative_min_dl=0`.
- The 2.12 version of VerticalPINSSAC negates `ac_current_voltage` twice, once where it reads the current and once where it scales it by the device depth, and the two cancel. Copy neither negation: Y = I / amplitude with no sign change (`references/api.md`, "Monitors and results"), or `ac_admittance_voltage` directly.
- TransientThermoOpticShifter calls `perturbed_mediums_copy` on `MultiPhysicsMedium` structures and then takes `.optical`. That leaves the waveguide unperturbed. Unwrap `.optical` first.
- PhotoThermalWaveguides multiplies the absolute temperature by dn/dT in one plot. `LinearHeatPerturbation` needs the absolute temperature and a `temperature_ref`, while a hand formula needs delta T.
- Legacy names (`HeatBoundarySpec`, `SolidSpec`, `FluidSpec`, `Medium(heat_spec=...)`) still work. Use `HeatChargeBoundarySpec`, `SolidMedium`, `FluidMedium`, `MultiPhysicsMedium` in new code.
- Statements that the mode solver or `td.Simulation` cannot take a `MultiPhysicsMedium` are version-specific. Keep a separate optical structure list anyway: it also avoids the perturbation trap.
- Compare changes of n_eff, not absolute n_eff: absolute values depend on the solver and its subpixel settings.

## Device classes without an official example

Depletion ring modulator (pm/V), Ge waveguide photodetector with responsivity and bandwidth, transient charge, a Pockels modulator on the 2.13 static-field route, BTO in Tidy3D, graphene waveguide modulator, quantum-well (QCSE) modulators, lasers and amplifiers, heater-tuned ring with a reported pm/mW, a full traveling-wave electro-optic S21, and any 3D charge simulation. For these, build from the chains in `coupling.md`, check against `metrics.md` estimates, and say that no official example backs the setup.
