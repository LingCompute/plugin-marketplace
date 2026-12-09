# Electro-absorption modulators

## The idea in brief

An electro-absorption modulator (EAM) changes the loss of a waveguide, not its phase. It uses a semiconductor (bulk GeSi) whose absorption edge lies just below the photon energy. An electric field tilts the energy bands, so electrons can absorb photons with slightly less energy than the band gap: the **Franz-Keldysh effect** (FK). With the field on, the material absorbs more at a wavelength just past the edge. A little Si in Ge moves the edge from the L-band to the C-band. In quantum wells the effect is stronger and is called the **quantum-confined Stark effect** (QCSE). EAMs are short (tens of um), low in capacitance and fast, but they work in a narrow band near the edge, and the edge moves with temperature.

## Engineering detail

- ER (dB) = 4.343 Gamma delta alpha L, IL (dB) = 4.343 Gamma alpha_on L (+ coupling losses), FoM = delta alpha / alpha_on, about ER/IL.
- Energy (lumped): C V_pp^2 / 4.

Typical (Rahim 2021): FK (GeSi) FoM below 2, IL below 6 dB, about 50 um long, more than 40 Gb/s (up to 100 Gb/s), below 50 fJ/bit, about 30 nm optical bandwidth, delta alpha 100-1000 /cm in the C-band. QCSE (Ge/SiGe wells): below 250 um, data rates below 10 Gb/s in the cited devices.

Design rules: closer to the band edge gives more ER and more IL. Si content sets the edge (0.8 % Si moves it to the C-band, Liu 2008 via Rahim 2021). Plan for a heater or a wavelength window, because the edge moves with temperature. Longer devices give more ER, IL and C.

## Tidy3D chain (Franz-Keldysh: WORKAROUND)

1. 2D charge run of the PIN across the GeSi in reverse bias, with `SteadyElectricFieldMonitor`, contacts as `StructureBoundary` of the metals, and `electron_affinity` on the GeSi and the Si with an nm mesh at their interface (`photodetectors.md`, "Tidy3D chain").
2. A user-written absorption model alpha(E, lambda) (an Airy-function FK model) maps the field to an absorption map, plus a bias-independent background absorption.
3. Convert to k = alpha lambda / (4 pi) and build `td.CustomMedium.from_nk(n, k, ...)` for the GeSi region.
4. Mode solve per bias and wavelength (cloud batch by default, after an estimate and consent, local only when the user asks) -> modal loss -> IL, ER, FoM against wavelength.

There is no built-in field-dependent absorption model. The official GeSiElectroAbsorptionModulator example shows the method and requires 2.13: trap-assisted tunneling (`HurkxTrapAssistedTunneling` as the `field_enhancement` of SRH), Canali velocity saturation, impact ionization in its `GradQuasiFermi` form at the Ge/Si heterojunction, and `rel_tol` 1e-13 for the small reverse currents, with electron affinities on both semiconductors.

QCSE (quantum wells) is NOT SUPPORTED in Tidy3D (2.12 and 2.13). Do not fake it with bulk models. Offer an analytic estimate and say that quantum-well physics is not available in Tidy3D yet.

## Pitfalls

- Using a field-independent Ge absorption model: FK needs alpha(E, lambda).
- Mixing pure Ge and GeSi data: the edge position differs.
- The 2D field is not uniform: textbook uniform-field estimates (E about (V_bi + V)/W_i) differ from the solved field.
- Dark current depends on interface defects: fit the defect layer to a measurement first. The measured reverse current of the GeSi modulator rises more than tenfold from -1 V to -3 V, which a diffusion current cannot do. Trap-assisted tunneling is needed to come close: in a measured study, tuning the lifetime and adding band-to-band tunneling did not reproduce it, and the official GeSiElectroAbsorptionModulator notebook with trap-assisted tunneling still gives I(-3 V)/I(-1 V) of 4.20 against 12.46 measured.
- Incomplete ionization is one law per dopant species per medium (`donor_ionization`, `acceptor_ionization`), so it also freezes out the heavy implants of that species in that medium.
- Leave the Richardson constants unset: copying one material's pair onto both sides of the Ge/Si interface moved the dark current at -3 V by 10 % (measured).
- Small reverse currents need a tight `rel_tol` and repeat solves that agree (`photodetectors.md`, item 8 of "Tidy3D chain", and `references/api.md`, "Convergence").

## Sanity checks

- ER/IL about 1-2 for a good device. ER/IL of 10 without a resonator is suspicious.
- FK absorption at zero field reduces to the band-edge absorption.
- The ER cancels the background loss, the IL does not.

## Validation targets

GeSiElectroAbsorptionModulator (2.13): mean field in the intrinsic GeSi 11.6 kV/cm at 0 V and 54.1 kV/cm at -3 V (the paper's uniform-field estimates: about 12 and 74 kV/cm), dark current at -3 V 170.7 nA simulated against 223.0 nA measured, I(-3 V)/I(-1 V) 4.20 simulated against 12.46 measured. Paper target: FoM 1.35 at 1543.6 nm with IL 3.89 dB and ER 5.24 dB. The notebook's computed FoM peak sits about 10 nm blue of 1543.6 nm, because it keeps a fixed strain shift instead of fitting it.

## Templates

None: electro-absorption is a workaround chain without a template.

Sources: Rahim 2021 (Adv. Photonics 3(2), 024003), Liu 2008 (Nat. Photonics 2, 433, via Rahim 2021), GeSiElectroAbsorptionModulator notebook (based on Y. Liu et al., Photonics Research 11(8), 1474, 2023).
