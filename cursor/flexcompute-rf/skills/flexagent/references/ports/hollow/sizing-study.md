# Hollow-waveguide multimode qualification study

Research date: 2026-11-04. Scope: local 2D analysis of homogeneous air-filled PEC rectangular and circular guides, including at least five physical channels per guide. This report distinguishes analytical agreement, numerical convergence and 3D port matching. No cloud simulation, paid solve or 3D S-matrix was run.

Non-TEM **line impedance** requires an explicit voltage and/or current integration path for each retained mode. The study qualifies canonical transverse **field wave impedances**.

## Reading and evidence

Use the tables and [qualification summary](../../../assets/hollow-port-study/analysis.json) to select a setup. Read the [per-mode CSV](../../../assets/hollow-port-study/results.csv) or [raw cases](../../../assets/hollow-port-study/cases.json) to inspect individual points.

Fixture versions: Python 3.12.11, `flex-rf==0.2.0.dev0`, `tidy3d==2.12.0.dev1`, NumPy 2.4.6, SciPy 1.18.1. Rectangular calculations use four explicit wall boxes with local subpixel disabled. Circular calculations use local subpixel averaging with `tidy3d-extras==2.12.0.dev1`.

## Physical channel contract

| Fixture | Physical channels retained | Sampled frequencies |
| --- | --- | --- |
| Rectangular, inner `22.86 x 10.16 mm` | TE10, TE20, TE01, TE11, TM11: **5 channels** | 17.8, 18.2, 18.6 GHz |
| Circular, inner radius `10 mm` | TE11×2, TM01, TE21×2, TE01, TM11×2: **8 channels / 5 families** | 19, 19.25, 19.5 GHz |

Both fixtures are lossless, isotropic, nonmagnetic and invariant along +z. Walls are PEC; rectangular walls have 2 mm thickness, and the circular aperture is cut from a surrounding metal box. The outer metal shape is irrelevant to the enclosed interior field provided the complete aperture and enclosing wall remain intact.

Rectangular cutoffs follow `kc=pi*sqrt((m/a)^2+(n/b)^2)`: TE allows nonnegative indices except `0,0`; TM requires both positive. The first five cutoffs are 6.55714, 13.11428, 14.75357 and twice 16.14509 GHz. TE30, the first omitted channel, starts at 19.67142 GHz. The deliberately overmoded fixture is not a recommendation to operate ordinary WR-90 hardware outside its intended band. [Ellingson TE derivation](https://eng.libretexts.org/Bookshelves/Electrical_Engineering/Electro-Optics/Book%3A_Electromagnetics_II_(Ellingson)/06%3A_Waveguides/6.09%3A_Rectangular_Waveguide-_TE_Modes), [TM derivation](https://eng.libretexts.org/Bookshelves/Electrical_Engineering/Electro-Optics/Book%3A_Electromagnetics_II_(Ellingson)/06%3A_Waveguides/6.08%3A_Rectangular_Waveguide-_TM_Modes).

Circular TE/TM eigenvalues use positive nonzero roots of `J'_m` / positive roots of `J_m`, respectively. SciPy roots reproduce 1.841183781, 2.404825558, 3.054236928 and 3.831705970. For `m>0`, both angular polarizations are physical channels. The first five channels stop after the TE21 pair; covering five families requires the full TE01/TM11 three-channel group and therefore eight channels. The next TE31 pair cuts on near 20.05 GHz. The `J'_0(0)` zero in DLMF indexing is excluded. [NIST cutoff table](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=32453), [DLMF zero convention](https://dlmf.nist.gov/10.21), [SciPy positive derivative roots](https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.jnp_zeros.html).

For the RF `exp(-i*omega*t)` convention, forward fields use `exp(+i*beta*z)`. Above cutoff `beta=sqrt(k^2-kc^2)`; a positive imaginary beta gives forward decay below cutoff. Qualification points lie above every retained cutoff and below every omitted propagating family. The circular highest retained cutoff is only about 3.9% below the lowest qualification frequency, making its propagation/impedance errors more sensitive than the rectangular case. No exact-cutoff impedance is treated as a finite propagating-channel result.

## How identity and impedance are measured

Each physical mode has an independently generated analytical transverse electric profile: rotated gradients of longitudinal `Hz` for TE and gradients of `Ez` for TM. Circular angular labels use the generating field's `cos(m*phi),sin(m*phi)` basis with phi measured from +x. They are not automatically transverse x/y polarization labels.

The solver requests **12 candidates**, including unused/evanescent candidates, then uses common-domain field projections and a one-to-one assignment to recover the physical groups. A 16-candidate control checks completeness. Equal-area Cartesian samples cover the interior 96% aperture extent/radius, avoiding interface interpolation stencils. Rank and the smallest squared singular value of orthonormalized cross-overlap matrices judge complete subspaces. This accepts arbitrary phase/unitary rotations and rejects a missing member; it is not an individual-vector or full-domain energy-overlap claim. [Principal-angle method](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.subspace_angles.html).

Groups are rectangular TE11/TM11; circular TE11×2, TE21×2, and TE01/TM11×2. The last two kinds of equal-cutoff group mix different waveguide families. Plain transverse `TE_fraction` is not a family label; installed-source `wg_TE_fraction` or longitudinal fields carry that meaning. The study uses analytical field projections instead.

Within a matched group, least-squares coefficients recover canonical TE/TM E profiles from the numerical span; the **same coefficients** transform H. For +z propagation, `Et=Z*(Hy,-Hx)`, so a complex least-squares field ratio gives the transverse wave impedance. Theory gives `Z_TE=omega*mu/beta` and `Z_TM=beta/(omega*epsilon)`. This derived field quantity is compared with theory; it is **not** SDK VI/PV/PI path impedance or a chosen 50-ohm S-parameter reference. Raw mixed TE11/TM11 vectors need not have either pure-family impedance. [Transverse Maxwell relations](https://eng.libretexts.org/Bookshelves/Electrical_Engineering/Electronics/Microwave_and_RF_Design_II_-_Transmission_Lines_(Steer)/06%3A_Waveguides/6.02%3A_The_Rectangular_Wave_Equation).

## Numerical study and acceptance

Fourteen configurations cover two enclosing windows, three meshes and a candidate-count control per family. Each configuration uses three frequencies. The CSV contains **273 retained-channel rows**, including coarse diagnostic cases; the selected fine configurations supply 15 rectangular and 24 circular channel/frequency checks. Returning 12 candidates is not a claim that all 12 propagate.

Near-aperture steps are approximately 400, 200 and 100 µm, using custom grids with exact binary-aligned coordinates and explicit aperture edges. Requested wall overlap is 0.5 or 1 mm on each side; actual snapped solve bounds are recorded separately. Both windows stay within metal. Their internal aperture and near mesh remain fixed while the window changes. Padded output coordinates are not interpreted as the PEC solve domain. Private grid diagnostics are pinned-version instrumentation only.

Declared acceptance requires **every retained mode/group** to meet:

- At most 1% complex effective-index and canonical field-impedance error against theory. At fixed frequency, relative beta error equals relative effective-index error.
- At most 0.5% change on the last mesh step, for both enclosing windows.
- At most 1% change under the window and 12-to-16-candidate controls.
- Squared principal overlap at least 0.99 against analytical fields and between the mesh/window subspaces, with complete channel/group counts.

| Selected fine fixture | Channels | Max analytic beta error | Max analytic wave-Z error | Max last mesh change, beta / Z | Min analytic subspace overlap |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rectangular | 5 | 0.01591% | 0.01591% | 0.04769% / 0.04769% | 0.9999999987 |
| Circular | 8 | 0.30544% | 0.30451% | 0.37111% / 0.36974% | 0.9999997624 |

Both larger-window last-refinement controls pass. Window and candidate-count changes are below 0.000001% for the reported spectra and wave impedances. Minimum mesh subspace overlaps are 0.9999999733 and 0.9999998002. Actual selected index unions are 0–4 and 0–7 in these fixtures only; physical matching, not those numbers, establishes identity.

![Propagation and mesh convergence](../../../assets/hollow-port-study/convergence.png)

At the middle qualification frequency, representative canonical wave impedances are:

| Rectangular, 18.2 GHz | Numerical Ω | Analytical Ω |
| --- | ---: | ---: |
| TE10 | 403.8512 | 403.8517 |
| TE20 | 543.3002 | 543.3186 |
| TE01 | 643.3286 | 643.3773 |
| TE11 | 816.0519 | 816.1553 |
| TM11 | 173.9175 | 173.8955 |

| Circular, 19.25 GHz | Numerical Ω | Analytical Ω |
| --- | ---: | ---: |
| TE11-cos / sin | 423.3889 / 423.3889 | 423.3898 |
| TM01 | 302.5718 | 302.4904 |
| TE21-cos / sin | 576.3486 / 576.3968 | 576.5863 |
| TE01 | 1200.6927 | 1203.3955 |
| TM11-cos / sin | 118.1840 / 118.1840 | 117.9377 |

TE11/TM11 in the rectangle and TE01/TM11 in the circle share beta while having very different impedances. The figures show separately recovered canonical profiles, each individually normalized; only the common interior sampling region is plotted.

![All thirteen canonical transverse field amplitudes](../../../assets/hollow-port-study/mode-fields.png)

The 400 µm circular mesh exceeds 1% analytic error and is retained as a failing diagnostic. Three sampled frequencies, a final mesh difference and agreement with ideal-wall theory do not establish continuous-band, tolerance, finite-conductivity or arbitrary-device accuracy.

## Configuration checks

1. **Define non-TEM line impedance explicitly.** In `MicrowaveModeSpec`, assign an explicit voltage and/or current path to every retained mode. Voltage alone gives PV, current alone gives PI, and both give VI. If an all-`None` configuration raises `must supply at least one object to concatenate`, check the missing paths. Use plain `ModeSpec` for fields and dispersion alone.
2. **Verify the full physical mode set.** The rectangular PEC-boundary control returns four propagating vectors and one evanescent vector when asked for five candidates. Twelve candidates recover the complete set in this fixture. Increase the candidate count and match fields and degenerate groups.
3. **Verify absorption per retained mode.** `WavePort(absorber=True)` constructs a `ModeABCBoundary` for the first selected index in the tested SDK. Check reflection for every retained mode when choosing a 3D termination. [Official absorber behavior](https://docs.flexcompute.com/rf/latest/user_guide/wave_ports/).

The explicit PV controls give finite `transmission_line_data.Z0` for all five retained rectangular indices. PV values depend on the path and field basis, especially in the mixed TE11/TM11 group.

A subsequent 3D model can investigate explicit uniform extensions into longitudinal PML with all-mode reflection, length, grid and PML convergence. The SDK rejects automatic port extrusion with `absorber=False`; model the extension geometry explicitly. Keep every retained port-mode channel and full coupling matrix, and transform both port bases consistently. A two-ended five-mode fixture has ten modal channels; a circular eight-mode fixture has sixteen. This report does not certify their 3D absorption, S-parameters or de-embedding.
