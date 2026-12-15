# Figures of merit

Each entry gives the definition, the unit, the formula, and the Tidy3D data that gives it. Report every metric with its conditions: bias or power, wavelength, length, temperature, and whether a loss is the phase shifter only or the whole chip.

## Concepts

- **Effective index n_eff**: the index that a guided mode sees. The mode solver returns the complex value, and its imaginary part is the modal loss.
- **Group index n_g**: the index that sets the speed of a pulse, n_g = n_eff - lambda * dn_eff/dlambda. Use n_g for free spectral range, linewidth and resonance shift. Use n_eff for the resonance condition.
- **Phase shift**: delta phi = 2 pi delta n_eff L / lambda. A pi shift needs delta n_eff * L = lambda / 2 (0.775 um at 1550 nm).

## Phase and loss

| Metric | Unit | Formula | Tidy3D data |
|---|---|---|---|
| delta n_eff | - | n_eff(perturbed) - n_eff(reference), same path and pinned grid | Mode solver on `perturbed_mediums_copy` results |
| delta phi | rad | 2 pi delta n_eff L / lambda | from delta n_eff |
| alpha (power) | 1/cm | 4 pi Im(n_eff) / lambda (lambda in cm) | Mode solver `n_complex` |
| Loss | dB/cm | 4.343 * alpha | from alpha |

## Thermal devices

| Metric | Unit | Formula | Tidy3D data |
|---|---|---|---|
| P_pi | mW | power where delta phi = pi. If linear, P_pi = pi / (d phi / dP) | Heat sweep over power -> perturbation -> mode solver |
| Thermal resistance R_th | K/W | delta T / P | `TemperatureMonitor` at the core |
| Time constant tau | us | 1/e time, or 10-90 % rise time | `UnsteadyHeatAnalysis` + `TemperatureMonitor` with `interval` |
| P_pi * tau | mW*us | product | both above |
| Thermal crosstalk | % | delta phi_victim / delta phi_aggressor (or delta T ratio) at the same power | One heat run with monitors at both cores |
| Ring tuning | nm/mW, mW/FSR | d lambda_res / dP = (lambda / n_g) d n_eff / dP | Heat -> mode solver (with `bend_radius`) |

2D heat runs are per um: power per length = rate * heater cross-section. L * delta T_pi = lambda / (2 dn/dT) for a uniform heat and full confinement (silicon at 1550 nm: about 4.3 mm*K).

## Carrier modulators

| Metric | Unit | Formula | Tidy3D data |
|---|---|---|---|
| V_pi | V | voltage where delta phi = pi | Charge sweep -> perturbation per bias -> mode solver |
| V_pi * L | V*cm | V * lambda / (2 delta n_eff(V)), at a stated bias | as above |
| alpha * V_pi * L | dB*V | loss (dB/cm) * V_pi * L | as above |
| C' | fF/um | dQ/dV per length (notes below the table) | `SteadyCapacitanceMonitor` (two or more biases), or `ac_capacitance_voltage` |
| R_s | ohm*um (2D) | a fit of the small-signal admittance (junction circuit below), or the I-V slope in forward conduction. Never the I-V slope of a reverse-biased junction, which reads solver noise | `ac_admittance_voltage`, `steady_dc_current_voltage` |
| f_RC | GHz | 1 / (2 pi R C) | R and C above |
| Junction circuit | - | Y = j w C_p + j w C_j / (1 + j w R_s C_j). Fit R_s, C_j, C_p | `ac_admittance_voltage` from `IsothermalSSACAnalysis` with `at_voltages` |
| ER (static, MZM) | dB | 10 log10(P_max / P_min). Best ER = ((a1 + a2)/(a1 - a2))^2 for arm amplitudes a1, a2 | MZM transfer from delta phi and alpha of both arms |
| Energy per bit | fJ/bit | lumped: C V_pp^2 / 4. Traveling wave: (V_pp/2)^2 / (Z * bit rate) | C from charge |

Capacitance notes:

- From the monitor: C = abs(0.5 (C_e + C_h)) when every contact touches semiconductor (PN, PIN, a silicon-gate SISCAP). For a metal gate on an insulator, the gate capacitance is abs(C_e - C_h).
- The DC value at a bias is the central difference over its two neighbours in the bias list. Use a uniform bias grid across the C-V window plus one step beyond each end, or bracket each bias you report with points a small step either side.
- A C-V point at an unconverged bias, or next to one, is not usable (`references/api.md`, "Convergence").
- Heterojunction devices: take C from small-signal AC (`ac_capacitance_voltage`), not from the DC difference.
- At each bias, compare the DC value with the small-signal value at low frequency: on a homojunction they agree once both are converged.

For a lumped segment, R falls and C rises with length, so the junction RC product does not depend on length. A long modulator needs a traveling-wave electrode, whose bandwidth depends on RF loss, velocity mismatch and impedance (outside the charge solver).

## Rings

| Metric | Unit | Formula |
|---|---|---|
| FSR | nm | lambda^2 / (n_g L_ring) |
| FWHM | nm | (1 - r a) lambda^2 / (pi n_g L_ring sqrt(r a)) |
| Q_L, Q_i | - | Q_L = lambda / FWHM, Q_i = 2 pi n_g / (lambda alpha), 1/Q_L = 1/Q_i + 1/Q_c |
| Resonance shift | pm/V, pm/K | delta lambda = f * lambda * delta n_eff / n_g, f = active fraction of the ring |
| Through transmission | - | T = (a^2 - 2 r a cos phi + r^2) / (1 - 2 a r cos phi + (r a)^2) |
| Photon lifetime | ps | Q_L lambda / (2 pi c) |
| Optical bandwidth limit | GHz | about c / (lambda Q_L) (rule of thumb) |
| OMA | mW | P_1 - P_0 = 2 P_avg (ER - 1)/(ER + 1) |

r = self-coupling (field), a = single-pass field transmission (a^2 = exp(-alpha L_ring)), phi = round-trip phase. Critical coupling is r = a.

## Photodetectors

| Metric | Unit | Formula | Tidy3D data |
|---|---|---|---|
| Absorbed power | W/um (2D) | integral of (1/2) w eps0 eps'' abs(E)^2, fields scaled by P_in | Mode solver fields + `epsilon` (coupling.md, chain C) |
| Generation rate | 1/(cm^3 s) | p_abs / (h nu) | `DistributedGeneration.from_rate_um3` |
| Photocurrent | A | I_bright - I_dark (A/um * length in 2D) | two charge runs |
| Quantum efficiency eta | % | electrons out per photon in | I_ph / (q P_in / (h nu)) |
| Responsivity R | A/W | I_ph / P_in = eta * lambda[um] / 1.24 | from eta |
| Absorption length | um | 1 / (Gamma alpha). About 3 lengths absorb 95 % | from the modal loss |
| Dark current | nA | current without light at the operating bias | Charge run, trustworthy only with measured trap data, a converged bias, and a value that holds at `rel_tol` two decades tighter (zero at 0 V, one sign in reverse bias) |
| APD gain M | - | I_multiplied / I_primary | bright runs with impact ionization |
| Photocurrent response | - | H(f) / H(f_low), the small-signal photocurrent normalized to its low-frequency value. H / P0 is the responsivity for the mean optical power P0 | `ac_photocurrent_voltage`: small-signal AC with a `DistributedGeneration` |
| f_3dB with a load R_L | GHz | where abs(I_L(f) / I_L(f_low)) = 1 / sqrt(2), with I_L = H / (1 + R_L Y) | `ac_photocurrent_voltage` H and `ac_admittance_voltage` Y from one SSAC run |
| f_T | GHz | about 0.45 v_sat / d_i (analytic estimate) | estimate |
| f_3dB estimate | GHz | (f_RC^-2 + f_T^-2)^(-1/2) (analytic estimate) | f_RC from C and R |

Upper bounds without gain: R <= 1.25 A/W at 1550 nm and 1.06 A/W at 1310 nm.

`ac_photocurrent_voltage` H is the short-circuit small-signal photocurrent. It includes carrier transit and the device's own RC, and leaves out the external circuit (`references/api.md`, "Monitors and results"). With a load resistance R_L on that contact the device is H in parallel with its admittance Y (its Norton equivalent), and the load current is I_L = H / (1 + R_L Y). In 2D multiply H and Y by the device length first. Contacts are ideal and the pads are not simulated: a contact resistance R_c in series turns H into H / (1 + R_c Y) and Y into Y / (1 + R_c Y), and a pad capacitance adds j w C_pad to Y, before the load. The analytic f_T and f_RC are a cross-check.

## Electro-absorption

ER (dB) = 4.343 Gamma delta alpha L, IL (dB) = 4.343 Gamma alpha_on L (+ coupling losses), FoM = delta alpha / alpha_on (about ER/IL). In practice compute the modal loss from the mode solver at each bias instead of Gamma * alpha.

## Result views

- I-V: plot abs(I) on a log axis, so the dark current and the forward current both show. Mark the unconverged biases or leave them out.
- C-V: add 1/C^2 against bias (Mott-Schottky). For an abrupt one-sided junction its slope gives the doping on the lightly doped side, and its intercept the built-in voltage.
- C(f) or G(f): choose a y range that shows a flat curve as flat, for example from zero, or a fixed span around the mean. An automatic range can stretch a tiny ripple into what looks like a roll-off.

## Unit conversions

- 1 um^-3 = 1e12 cm^-3. 1 V*cm = 10 V*mm. 1 fF/um = 1 pF/mm = 10 pF/cm.
- loss (dB/cm) = 4.343 alpha (1/cm). k = alpha lambda / (4 pi).
- 1 cm^2/W = 1e-4 m^2/W, and 1 cm/GW = 1e-11 m/W.
