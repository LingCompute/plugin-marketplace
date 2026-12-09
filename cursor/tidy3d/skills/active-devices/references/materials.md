# Material constants

Each value has its source and condition. Prefer the user's process data (PDK, measurements) when they have it, and say which value you used. Full references are at the end.

## Thermo-optic coefficients and thermal properties

| Quantity | Value | Condition | Source |
|---|---|---|---|
| dn/dT, crystalline Si | 1.8e-4 /K | 1550 nm, 300 K | Komma 2012 |
| dn/dT, crystalline Si | 1.86e-4 /K | about 1550 nm | Harris 2014, used in the MetalHeaterPhaseShifter notebook |
| dn/dT, LPCVD Si3N4 | 2.45e-5 /K | 1550 nm | Arbabi 2013 |
| dn/dT, PECVD SiO2 | 0.95e-5 /K | 1550 nm | Arbabi 2013 (notebooks use 1e-5) |
| dn_e/dT, LiNbO3 (extraordinary) | 3.34e-5 /K | 1523 nm | Zhu 2021 |
| Thermal conductivity, bulk Si | 148 W/(m*K) | 300 K | notebooks, arXiv 2412.03951 |
| Thermal conductivity, thin Si film | about 90 W/(m*K) | 260 nm SOI, in plane | MRS 2010 thermoreflectance |
| Thermal conductivity, SiO2 | 1.38 W/(m*K) | 300 K | notebooks, arXiv 2412.03951 |
| Thermal conductivity, TiN | 28 W/(m*K) | film value used in the Tidy3D notebooks | MetalHeaterPhaseShifter notebook |
| Density, specific heat, Si | 2330 kg/m^3, 711 J/(kg*K) | | arXiv 2412.03951 |
| Density, specific heat, SiO2 | 2203 kg/m^3, 709 J/(kg*K) | | arXiv 2412.03951 |
| Density, specific heat, TiN | 5240 kg/m^3, 598 J/(kg*K) | values used in the Tidy3D notebooks | TransientThermoOpticShifter notebook (density), MetalHeaterPhaseShifter notebook (specific heat) |

Thin silicon films conduct heat up to about 50 % less than bulk (Ju 1999). The TransientThermoOpticShifter notebook uses 90 W/(m*K) for the waveguide and 55 W/(m*K) for the slab. SiO2 conducts heat about 100 times worse than Si, so the oxide sets both P_pi and the time constant (Harris 2014).

Derived pi-shift products (L * delta T_pi = lambda / (2 dn/dT), full confinement): Si 4.3 mm*K at 1550 nm and 3.6 mm*K at 1310 nm, Si3N4 31.6 mm*K at 1550 nm.

## Free-carrier (plasma-dispersion) effect in silicon

Delta n and delta alpha (1/cm) against the electron density change dN and hole density dP (cm^-3).

Soref-Bennett (Soref 1987):

| lambda | delta n | delta alpha (1/cm) |
|---|---|---|
| 1550 nm | -(8.8e-22 dN + 8.5e-18 dP^0.8) | 8.5e-18 dN + 6.0e-18 dP |
| 1310 nm | -(6.2e-22 dN + 6.0e-18 dP^0.8) | 6.0e-18 dN + 4.0e-18 dP |

Nedeljkovic-Soref-Mashanovich (Nedeljkovic 2011), the model behind `td.NedeljkovicSorefMashanovich`: delta n = -(p dN^q + r dP^s) and delta alpha = a dN^b + c dP^d.

| lambda | p | q | r | s | a | b | c | d |
|---|---|---|---|---|---|---|---|---|
| 1550 nm | 5.40e-22 | 1.011 | 1.53e-18 | 0.838 | 8.88e-21 | 1.167 | 5.84e-20 | 1.109 |
| 1310 nm | 2.98e-22 | 1.016 | 1.25e-18 | 0.835 | 3.48e-22 | 1.229 | 1.02e-19 | 1.089 |

The 1310 nm row is the table as stored in Tidy3D. The Tidy3D model covers 1.3-14 um and warns outside that range.

Typical values (NSM, 1550 nm, derived from the table): 1e18 cm^-3 electrons give delta n = -8.5e-4 and about 39 dB/cm, and 1e18 cm^-3 holes give delta n = -1.86e-3 and about 23 dB/cm. Holes give about twice the index change of electrons with less loss. Using 1550 nm coefficients at 1310 nm overestimates the electron index change about 1.5 times. The fits are extrapolations outside about 1e17-1e20 cm^-3.

## Germanium absorption

| Quantity | Value | Source |
|---|---|---|
| Ge direct gap, bulk | about 0.80 eV (about 1550 nm) | Ishikawa 2005 |
| Ge-on-Si direct gap | about 0.77 eV (tensile strain about 0.2 %) | Ishikawa 2003, 2005 |
| alpha, bulk Ge, 1550 nm | about 460 /cm | RCE Ge photodetector paper |
| alpha, Ge-on-Si, 1550 nm | about 1100 /cm (one measurement), about 4000 /cm used in some device models | Micromachines 2025, CPB 2015 |
| Saturated hole velocity in Ge | about 0.65e7 cm/s | Liu 2022 (J. Semicond.) |

Tidy3D library Ge at 1550 nm (checked in tidy3d 2.12.1):

| Variant | alpha at 1550 nm | Valid at 1550 nm |
|---|---|---|
| `Icenogle1976` (default) | 0 | no (valid 2.5-12 um) |
| `Palik_LowLoss` | about 0 | yes |
| `Palik_Lossy` | about 9070 /cm | no (valid 0.25-1.4 um) |
| `Nunley` | about 2110 /cm | yes |

Absorption falls sharply beyond about 1580 nm. Measured Ge-on-Si data for the user's process is better than any library fit.

## Charge-model parameters

`td.charge_material_library` holds sourced charge media: `cSi`, `Ge`, `GaAs` and `InP` (each a default `LowField` variant and a `HighField` one that adds velocity saturation, trap-assisted tunneling and impact ionization, and for `cSi` also band-to-band tunneling), the insulators `SiO2`, `Si3N4`, `Al2O3`, `HfO2` and `Sapphire`, the metals `Al`, `Cu`, `W`, `Au`, `Ti` and `TiN` with a `work_function`, and `PolySi_n`, `PolySi_p`. A contact on a library metal that also touches an insulator therefore needs `electron_affinity` on every semiconductor (`api.md`, "Setup rules"). `td.charge_material_library["Ge"].medium` is the `LowField` variant, `td.charge_material_library["Ge"]["HighField"]` the other. Each entry is a charge medium: wrap it in a `MultiPhysicsMedium` with the optical and heat parts. Its semiconductors set `electron_affinity`. A doped copy (`updated_copy(N_a=..., N_d=...)`) keeps the library name, so give every doped region its own `name`. Prefer the library, and say which variant you used. For a material it lacks, build the `SemiconductorMedium` by hand from sourced values, and state the source of each value. At a heterojunction, leave `richardson_electron` and `richardson_hole` unset unless they were measured: the solver then derives them for each material from its density-of-states masses. A Schottky contact needs both set on its semiconductor, and validation rejects it otherwise.

### Silicon: the library models

`td.charge_material_library["cSi"]` (Masetti mobility with electron `mu_max` 1417 cm^2/(V*s), doping-dependent SRH lifetimes, radiative, Auger, Slotboom narrowing, `electron_affinity` 4.05 eV) is the sourced silicon. The older optical-library model `td.material_library["cSi"].variants["Si_MultiPhysics"].medium.charge` is what the official notebooks and the templates use (its values: `api.md`, "Media", and the rules that follow from them: `api.md`, "Setup rules"). Three of its properties catch users:

| Property | Value | Consequence |
|---|---|---|
| Electron mobility, Caughey-Thomas `mu` | 1417 cm^2/(V*s) (Masetti 1983) | Currents and conductances set by electrons follow it. Compare only with a reference computed with the same value (`limits.md`, "On 2.12"). |
| `electron_affinity` | not set, read as 0 eV | Set 4.05 eV (Sze 1981) whenever a second semiconductor, a gate or a contact metal with a `work_function` is in the device. Such a gate or contact is rejected unless every semiconductor sets it. |
| Band-gap narrowing | `SlotboomBandGapNarrowing` (v1 6.92 mV, n2 1.3e17 cm^-3, c2 0.5) | The solver splits the narrowing dE_g evenly: the conduction band drops by dE_g/2 and the valence band rises by dE_g/2. A closed-form check needs dE_g/2 on each band. |

Give every medium of one material that can touch (for example separate n and p silicon media) the same `delta_E_g` model: 2.13 warns about a mismatch, which acts as a voltage source where they meet.

### Band-to-band tunneling (Hurkx)

The defaults of `HurkxDirectBandToBandTunneling` are A = 4e14 1/(cm^3*s), B = 1.9e6 V/cm, E_0 = 1 and sigma = 2.5 on 2.12 and 2.13. Hurkx 1992 gives B = 1.9e7 V/cm for silicon, ten times the default. The `HighField` variant of `td.charge_material_library["cSi"]` already carries the silicon row below. In a medium you build by hand, set A, B, E_0 and sigma explicitly (`api.md`, "Setup rules"). The `Ge`, `GaAs` and `InP` variants have no band-to-band tunneling.

| Material | A (1/(cm^3*s)) | B (V/cm) | E_0 (V/cm) | sigma | Source |
|---|---|---|---|---|---|
| Si (indirect) | 4e14 | 1.9e7 | 1 | 2.5 | Hurkx 1992 |
| Ge (direct gap) | 1.46e20 | 6.04e6 | 1 | 2 | Kao 2012, as used in the AvalanchePhotodiode notebook |

### Germanium

Use `td.charge_material_library["Ge"]`: its `LowField` variant holds the values below (Ge grown on Si, SRH 1 ns), and its `HighField` variant adds the Canali, trap-assisted tunneling and impact-ionization rows. `td.material_library` has no germanium charge model. The sourced values (300 K unless stated), with a medium built from them by hand below:

| Quantity | Value | Source |
|---|---|---|
| Relative permittivity | 16.2 | Ioffe NSM |
| Electron affinity | 4.0 eV (4.05 eV for Si) | Ioffe NSM, Sze 1981 |
| Conduction band | 4 L valleys, m_l = 1.58, m_t = 0.082 (N_c = 1.03e19 cm^-3) | Dresselhaus 1955 |
| Valence band | m_lh = 0.043, m_hh = 0.33 (N_v = 4.98e18 cm^-3) | Ioffe NSM |
| Band gap | Varshni, eg_0 = 0.7437 eV, alpha = 4.774e-4 eV/K, beta = 235 K (0.6634 eV) | Thurmond 1975 |
| Electron mobility | Caughey-Thomas, mu_min = 139, mu = 3786 cm^2/(V*s), ref_N = 1.41e17 cm^-3, exp_N = 0.567, temperature exponent -1.66 (about 440 at 1e19 cm^-3) | Fit to the phosphorus curve of Menendez 2023, within 10 % from 1e14 to 1e20 cm^-3 |
| Hole mobility | mu_min = 1, mu = 1776 cm^2/(V*s), ref_N = 1.393e17 cm^-3, exp_N = 0.434, temperature exponent -2.33 (about 240 at 1e19 cm^-3) | Menendez 2023, temperature law of Morin 1954 |
| SRH lifetime, Ge grown on Si | 1 ns (measured 0.4 to 2.6 ns, limited by the defective interface) | Geiger 2014 |
| Radiative coefficient | 6.4e-14 cm^3/s (5.2 to 6.4e-14 in current use) | Martin 2025 |
| Auger coefficients | c_n = c_p = 1e-31 cm^6/s | Conradt 1972, via Martin 2025 |
| Velocity saturation (Canali) | electrons v_sat = 5.7e6 cm/s and beta = 2.0, holes v_sat = 5.92e6 cm/s and beta = 1.5 | Bradley 2020 (both v_sat, electron beta), hole beta fitted to Ryder 1953 |
| Impact ionization, <100> | alpha_n_inf = 8.04e6 /cm, E_n_crit = 1.4e6 V/cm, alpha_p_inf = 6.39e6 /cm, E_p_crit = 1.27e6 V/cm, beta = 1 | Mikawa 1980 (the AvalanchePhotodiode notebook uses Sze and Gibbons 1966) |
| Trap-assisted tunneling masses | m_t_n = 0.12 (L valley), m_t_p = 0.043 (light hole) | Ioffe NSM |

~~~python
ge_q = td.SemiconductorMedium(
    permittivity=16.2, electron_affinity=4.0,
    N_c=td.MultiValleyEffectiveDOS(m_eff_long=1.58, m_eff_trans=0.082, N_valley=4),
    N_v=td.DualValleyEffectiveDOS(m_eff_lh=0.043, m_eff_hh=0.33),
    E_g=td.VarshniEnergyBandGap(eg_0=0.7437, alpha=4.774e-4, beta=235.0),
    mobility_n=td.CaugheyThomasMobility(mu_min=139.0, mu=3786.0, ref_N=1.41e17, exp_N=0.567,
                                        exp_1=-1.66, exp_2=-1.66, exp_3=0.0, exp_4=0.0),
    mobility_p=td.CaugheyThomasMobility(mu_min=1.0, mu=1776.0, ref_N=1.393e17, exp_N=0.434,
                                        exp_1=-2.33, exp_2=-2.33, exp_3=0.0, exp_4=0.0),
    R=[td.ShockleyReedHallRecombination(tau_n=1e-9, tau_p=1e-9),
       td.RadiativeRecombination(r_const=6.4e-14),
       td.AugerRecombination(c_n=1e-31, c_p=1e-31)],
    delta_E_g=None,
)
# Add doping with ge_q.updated_copy(N_a=[...], N_d=[...]) and the field models a device needs.
~~~

The germanium electron mobility of the AvalanchePhotodiode and GeSiElectroAbsorptionModulator notebooks (Caughey-Thomas mu_min = 850, mu = 3900, ref_N = 2.6e17, exp_N = 0.56) gives about 1200 cm^2/(V*s) at 1e19 cm^-3. Hilsum's relation, 3900 / (1 + sqrt(N / 1e17)), gives 355 there and the Menendez 2023 fit about 440 (computed from the formulas). Open parameter sources carry errors, checked against the primary papers:

- The Ioffe NSM pages for Ge and GaAs print Hilsum's relation as 3900 / (1 + N * 1e-17)^(1/2), which gives 388 at 1e19 cm^-3.
- The Palankovski 2000 thesis (Table 3.31) and the Palankovski and Quay 2004 book (Table 3.33) list one minus the saturation-velocity temperature coefficient of Quay 2000 for every material.
- Menendez 2023 Eq. (15) prints the exponent alpha_1 in its second term, where alpha_0 is needed for the continuity at 1e17 cm^-3 that the paper states.
- The germanium mobility file of Genius-TCAD-Open is the silicon file under a germanium name, and its germanium Auger and Richardson values are silicon values too.

## Electro-optic (Pockels) materials

| Quantity | Value | Source |
|---|---|---|
| LiNbO3 n_o, n_e at 1550 nm | 2.21, 2.13-2.14 | Zhu 2021 |
| LiNbO3 r33, r13, r22, r51 | 30.9, 9.6, 6.8, 32.6 pm/V | Zhu 2021 |
| LiNbO3 RF permittivity (clamped) | eps_33 = 27.9, eps_11 = eps_22 = 44 | Zhu 2021 |
| BaTiO3 Pockels, thin film bonded | 923 pm/V | Abel 2019 via Rahim 2021 |
| BaTiO3 grown on SOI | 213 +- 49 pm/V | Rahim 2021 |
| Organic EO material (SOH notebook) | n = 1.7, r33 = 144 pm/V | SiliconOrganicHybrid notebook |

## Nonlinear constants (silicon unless stated)

| Quantity | Value | Source |
|---|---|---|
| Two-photon absorption beta, 1.54 um | about 0.8 cm/GW | Dinu 2003 |
| Kerr n2, 1.54 um | about 4e-18 m^2/W | Dinu 2003 |
| Free-carrier absorption cross-section, 1550 nm | 1.45e-17 cm^2 (scales with lambda^2) | Lin 2007 |
| Effective carrier lifetime in SOI waveguides | sub-ns to tens of ns | Lin 2007 |
| n2, SiN / SiO2 / LiNbO3 | 2.5e-19 / 3e-20 / 1.8e-19 m^2/W | Zhu 2021 |

## Sources

- Komma 2012: J. Komma et al., Appl. Phys. Lett. 101, 041905 (2012).
- Harris 2014: N. C. Harris et al., Opt. Express 22(9), 10487 (2014), arXiv:1410.3616.
- Arbabi 2013: A. Arbabi, L. L. Goddard, Opt. Lett. 38(19), 3878 (2013).
- Zhu 2021: D. Zhu et al., "Integrated photonics on thin-film lithium niobate", Adv. Opt. Photonics 13(2), 242 (2021), arXiv:2102.11956.
- arXiv 2412.03951: thermal material table in "Calibration of cascaded phase shifters using pairwise scan method in silicon photonics integrated chip".
- MRS 2010: in-plane thermal conductivity of SOI layers by thermoreflectance, MRS Online Proceedings Library.
- Ju 1999: Y. S. Ju, K. E. Goodson, Appl. Phys. Lett. 74, 3005 (1999).
- Soref 1987: R. A. Soref, B. R. Bennett, IEEE J. Quantum Electron. 23(1), 123 (1987).
- Nedeljkovic 2011: M. Nedeljkovic, R. Soref, G. Z. Mashanovich, IEEE Photonics J. 3(6), 1171 (2011).
- Ishikawa 2003, 2005: Y. Ishikawa et al., J. Appl. Phys. 98, 013501 (2005), and the companion work on band-gap shrinkage.
- RCE Ge photodetector paper: "Resonant cavity enhanced Ge photodetectors for 1550 nm operation on reflecting Si substrates".
- Micromachines 2025: "Low temperature characteristics of Ge-on-Si waveguide photodetectors", Micromachines 16(5), 542 (2025).
- CPB 2015: "High performance silicon waveguide germanium photodetector", Chin. Phys. B 24(3), 038502 (2015).
- Liu 2022: Z. Liu, C. B. Li, B. W. Cheng, J. Semicond. 43(6), 060202 (2022).
- Rahim 2021: A. Rahim et al., Adv. Photonics 3(2), 024003 (2021).
- Dinu 2003: M. Dinu, F. Quochi, H. Garcia, Appl. Phys. Lett. 82, 2954 (2003).
- Lin 2007: Q. Lin, O. J. Painter, G. P. Agrawal, Opt. Express 15, 16604 (2007).
- Masetti 1983: G. Masetti, M. Severi, S. Solmi, IEEE Trans. Electron Devices 30(7), 764 (1983).
- Sze 1981: S. M. Sze, Physics of Semiconductor Devices, 2nd ed., Wiley (1981).
- Hurkx 1992: G. A. M. Hurkx, D. B. M. Klaassen, M. P. G. Knuvers, IEEE Trans. Electron Devices 39(2), 331 (1992).
- Kao 2012: K.-H. Kao et al., IEEE Trans. Electron Devices 59(2), 292 (2012).
- Ioffe NSM: Ioffe Institute, "New Semiconductor Materials. Characteristics and Properties", Ge pages, https://www.ioffe.ru/SVA/NSM/Semicond/Ge/.
- Dresselhaus 1955: G. Dresselhaus, A. F. Kip, C. Kittel, Phys. Rev. 98, 368 (1955).
- Thurmond 1975: C. D. Thurmond, J. Electrochem. Soc. 122, 1133 (1975).
- Menendez 2023: J. Menendez, C. Xu, J. Kouvetakis, Mater. Sci. Semicond. Process. 164, 107596 (2023), arXiv:2304.04815.
- Morin 1954: F. J. Morin, Phys. Rev. 93, 62 (1954).
- Geiger 2014: R. Geiger et al., Appl. Phys. Lett. 104, 062106 (2014).
- Martin 2025: P. Martin, A. Cano, I. Garcia, I. Rey-Stolle, Sol. Energy Mater. Sol. Cells 291, 113741 (2025), Table 1.
- Conradt 1972: R. Conradt, J. Aengenheister, Solid State Commun. 10, 321 (1972).
- Bradley 2020: L. J. Bradley, A. B. Horsfall, A. Dyson, IEEE Trans. Electron Devices 67, 4099 (2020).
- Ryder 1953: E. J. Ryder, Phys. Rev. 90, 766 (1953).
- Mikawa 1980: T. Mikawa et al., Appl. Phys. Lett. 37, 387 (1980).
- Sze and Gibbons 1966: S. M. Sze, G. Gibbons, Appl. Phys. Lett. 8, 111 (1966).
- Hilsum 1974: C. Hilsum, Electron. Lett. 10, 259 (1974).
- Quay 2000: R. Quay et al., Mater. Sci. Semicond. Process. 3, 149 (2000).
- Palankovski 2000: V. Palankovski, Simulation of Heterojunction Bipolar Transistors, PhD thesis, TU Wien (2000). Palankovski and Quay 2004: Analysis and Simulation of Heterostructure Devices, Springer (2004).
- Tidy3D notebooks: see `examples.md`.
