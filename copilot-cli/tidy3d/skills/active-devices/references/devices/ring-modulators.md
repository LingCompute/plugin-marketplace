# Ring modulators and ring tuning

## The idea in brief

A ring resonator stores light at its resonance wavelengths, so the bus waveguide shows a sharp dip there. A small index change (from carriers or heat) moves the dip. With the laser on the steep side of the dip, a small voltage gives a large change in transmitted power. A ring modulator is tiny (radius a few um) and needs little energy. The price: it works in a narrow band, it is very sensitive to temperature, and light needs time to build up in the ring (the photon lifetime), which can limit speed.

## Engineering detail

Definitions: L_ring = round-trip length; r = self-coupling of the coupler (field); a = single-pass field transmission (a^2 = exp(-alpha L_ring)); phi = 2 pi n_eff L_ring / lambda.

- Through port: T = (a^2 - 2 r a cos phi + r^2) / (1 - 2 a r cos phi + (r a)^2). On resonance T_min = (r - a)^2 / (1 - r a)^2; critical coupling r = a gives T_min = 0.
- FSR = lambda^2 / (n_g L_ring). FWHM = (1 - r a) lambda^2 / (pi n_g L_ring sqrt(r a)). Q_L = lambda / FWHM. Q_i = 2 pi n_g / (lambda alpha). 1/Q_L = 1/Q_i + 1/Q_c.
- Photon lifetime tau_p = Q_L lambda / (2 pi c). Optical bandwidth limit about c / (lambda Q_L) (rule of thumb; the exact small-signal response depends on detuning).
- Resonance shift: delta lambda = f lambda delta n_eff / n_g, with f = active fraction of the ring. Thermal: d lambda / dT about (lambda / n_g) dn_eff/dT.
- OMA = P_1 - P_0 = 2 P_avg (ER - 1) / (ER + 1).

Derived for R = 5 um, n_g = 4.2, lambda = 1550 nm: FSR about 18.2 nm; Q_L = 5000 gives FWHM 0.31 nm and about 39 GHz; d lambda / dT about 66 pm/K for dn_eff/dT = 1.8e-4 /K.

Typical (Rahim 2021 unless noted):

| Item | Value |
|---|---|
| Depletion ring efficiency | tens of pm/V (symmetric junction: 25 pm/V at 0 V) |
| Energy | below 40 fJ/bit; best 0.9 fJ/bit (vertical-junction microdisk, 250 pm/V) |
| Thermal shift, oxide-clad Si ring | 85 pm/K measured (MIT MTL 2010 report) |
| Optical bandwidth of a ring | below 1 nm, against more than 80 nm for an MZM (Reed 2014) |

Design rules:

1. High Q gives a steep slope but a long photon lifetime and a narrow window.
2. Place the laser on the flank, near half a linewidth from resonance. Optimize OMA, not ER alone.
3. Thermal stabilization is mandatory: 1 K moves the resonance about 70 pm, a large part of the linewidth at Q = 5000. Use a heater and a feedback loop, and count the heater power.
4. Fabrication puts the resonance anywhere within one FSR. The heater must cover a full FSR; report mW per FSR.
5. Doping loss lowers Q_i: 10-30 dB/cm gives Q_i of about 1e4-1e5 (derived).

## Tidy3D chain (WORKAROUND)

1. Run the straight cross-section chain first: heat (thermo-optic) or charge (depletion), from `thermo-optic.md` or `carrier-modulators.md`.
2. Mode solve the perturbed cross-section with `ModeSpec(bend_radius=R, bend_axis=...)` at each bias or power: delta n_eff, and delta alpha from Im(n_eff).
3. Get n_g with `ModeSpec(group_index_step=True)`; in tidy3d 2.12.1 the local solver returns `n_group` (checked: 4.05 for a 500 x 220 nm Si strip). Older FAQ text says the local solver has no group index. Otherwise use n_g = n_eff - lambda dn_eff/dlambda from two nearby wavelengths.
4. Get r (coupling) from the passive ring: a ring FDTD (`ring_resonator` or `add_drop_ring` template) or a coupler simulation, or fit an FDTD spectrum for Q_L and FSR.
5. Compute the shift and the transmission with the formulas above (pm/V or pm/mW, ER and IL against detuning).

`perturbed_mediums_copy` maps Cartesian data; it cannot wrap a 2D carrier map around a ring. A 3D ring FDTD with carriers needs a hand-built `CustomMedium` in ring coordinates and is costly; avoid it unless the user asks and approves the cost.

## Pitfalls

- Using n_eff instead of n_g in FSR, FWHM and delta lambda. For Si wires this errs by about n_g / n_eff, about 1.7 times.
- Forgetting the active fraction f of the ring.
- Reporting static ER as dynamic ER: the photon lifetime and RC reduce the swing at high bit rates.
- Optical self-heating and two-photon absorption shift and broaden the resonance at high power (`nonlinear-parasitics.md`).

## Sanity checks

- FSR * L_ring * n_g / lambda^2 = 1.
- A plain lateral-junction depletion ring gives tens of pm/V; 1 nm/V is not physical.
- Thermal shift about 60-90 pm/K for silicon rings.

## Validation targets

No official example reports a ring modulation efficiency or a heater-tuned ring number. ThermallyTunedRingResonator shows the shift only as a figure. Say that no official example backs the number, and cross-check with a short FDTD of a ring section when the user approves the cost.

## Templates

`depletion_ring_modulator`, `thermo_optic_ring_tuning` (device-template-library catalog, category "Active Devices"); passive inputs `ring_resonator`, `add_drop_ring`.

Sources: Bogaerts 2012 (Laser Photonics Rev. 6(1), 47; standard ring equations); Rahim 2021; Reed 2014; MIT MTL 2010 annual report (athermal polymer-clad ring).
