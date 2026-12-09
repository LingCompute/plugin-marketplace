# Cable port sizing and capability study

Research date: 2026-11-04. This report separates primary-source findings, new local uniform-section results, and work that remains unverified. No cloud simulation or paid solve was submitted. Dimensions and error thresholds below belong to these fixtures, not to all cables.

## Evidence and acceptance criteria

The study uses Python 3.12, `flex-rf==0.2.0.dev0`, `tidy3d==2.12.0.dev1`, NumPy 2.4.6 and SciPy 1.18.1. All 30 configurations were solved at 1, 5 and 10 GHz: **90 local eigenmode points**. Conductors are PEC; the entire dielectric is homogeneous, lossless, nonmagnetic and has `eps_r=2.25`. These fixtures exclude insulation/air mixtures, conductor loss and connector transitions.

All ports are x-normal. P-I impedance uses a fixed current loop enclosing only the inner/positive conductor. Two-wire fixtures use electric symmetry `(0,-1,0)` to isolate the differential mode; the return current check is a consistency check under this enforced symmetry, not independent evidence about an asymmetric cable. Define `Vd=Vp-Vn`, `Id=(Ip-In)/2`; opposite currents give `Id=Ip`.

The window qualification requires, at every sampled frequency:

- At most 1% complex-impedance change against the larger finite window at the same fine mesh.
- At most 0.5% change from 25 to 12.5 µm near the conductors, for both candidate and reference.
- At most 1% error against an independent analytic impedance where available, and at most 1% error from `n_eff=1.5`.
- Squared overlap at least 0.99 between normalized transverse E samples on the same interior region.

The grid has binary-aligned coordinates, fixed physical near regions and fixed far nodes as the window changes. Near steps are 50, 25 and 12.5 µm; the fine region covers the entire coax dielectric and, separately, the entire shielded-pair dielectric. The open-pair far grid remains at most 250 µm. The fine region and port alignment remain unchanged during each window comparison. Requested full windows and actual half-domain solve bounds under symmetry are distinct; padded output coordinates are not treated as a physical PEC-frame shift. Private grid diagnostics are pinned-version study instrumentation, not a supported user API.

## Local results

| Uniform section | Geometry | Full square candidate / reference | Window change | Last mesh change | Analytic impedance error |
| --- | --- | --- | ---: | ---: | ---: |
| Coax TEM | `a=0.5 mm`, `b=1.6 mm`, outer metal radius `4 mm` | `4 / 4.5 mm` | <0.000001% | 0.3493% | 0.3649% |
| Unshielded differential pair | radius `0.5 mm`, center spacing `2 mm` | `24 / 32 mm` | 0.3004% | 0.3069% | 0.6187% |
| Shielded differential pair | same wires; shield inner/outer radii `3.2 / 6.4 mm` | `8 / 9 mm` | <0.000001% | 0.3357% | No independent impedance formula used |

The larger-window last-refinement changes also meet 0.5%. Maximum index errors are 0.6247%, 0.5150% and 0.5622%, respectively. Minimum common-region field overlaps are 1.0000, 0.9999885 and 1.0000. All three selected **modal windows** pass the declared criteria; the shielded-pair result does not qualify a terminal matrix.

At 1, 5 and 10 GHz, the fine candidate impedances are:

| Section | 1 GHz | 5 GHz | 10 GHz |
| --- | ---: | ---: | ---: |
| Coax | 46.6635 Ω | 46.6542 Ω | 46.6250 Ω |
| Unshielded pair, differential | 104.8176 Ω | 104.7723 Ω | 104.6324 Ω |
| Shielded pair, differential | 93.1924 Ω | 93.1713 Ω | 93.1053 Ω |

The lossless homogeneous analytic controls are frequency independent: 46.493845 Ω for coax and 105.283745 Ω for the unbounded pair. Residual frequency dependence and index error in the numerical results are discretization/window effects, not predicted physical dielectric dispersion. Refinement is not strictly monotonic on staircased circular boundaries. The finite-window/last-step criteria do not prove an asymptotic error bound or continuous-band convergence.

The coax windows of 3.5, 4 and 4.5 mm all cover the full dielectric annulus and intersect the thick surrounding metal. Their interior solution barely changes with window size; mesh accuracy still matters. In contrast, the open pair's 12 mm window differs from the 32 mm reference by more than 2%, despite a small last mesh change. This preserves a failing example: stable grid refinement alone cannot validate a truncated open-line window.

![Window, mesh and interior field comparisons](../../../assets/cable-port-study/convergence.png)

Raw evidence: [30 configurations](../../../assets/cable-port-study/cases.json), [qualification metrics](../../../assets/cable-port-study/analysis.json), [90-point CSV](../../../assets/cable-port-study/results.csv).

## Coaxial interpretation

For a uniform circular coax, electrostatic capacitance per length is `C'=2*pi*epsilon/ln(b/a)` and external inductance is `L'=mu*ln(b/a)/(2*pi)`. Thus the TEM benchmark is `sqrt(L'/C')=eta*ln(b/a)/(2*pi)`. Here `b` is the shield **inner** radius. The numerical study measures that mode with a wave port covering the complete dielectric annulus. A coaxial lumped source instead imposes an approximate annular excitation between radii `a` and `b`; specifying its reference resistance does not establish a matching physical mode. [Ellingson, Coaxial Line](https://eng.libretexts.org/Bookshelves/Electrical_Engineering/Electro-Optics/Book%253A_Electromagnetics_I_%28Ellingson%29/03%253A_Transmission_Lines/3.10%253A__Coaxial_Line).

The official guide recommends mode-based excitation for transmission lines and treats a lumped feed as an electrically small approximation. Its closed-enclosure guidance differs from open planar-line sizing. The [official SMA example](https://docs.flexcompute.com/rf/latest/examples/sma-edge-mount/) likewise launches wave ports on coaxial uniform sections. Faceted imports, eccentric conductors or layered dielectrics require the actual cross section and field checks. [Flex RF Wave Ports](https://docs.flexcompute.com/rf/latest/user_guide/wave_ports/), [Lumped Ports](https://docs.flexcompute.com/rf/latest/user_guide/lumped_port_and_element/).

## Balanced pair and twisted-pair literature

For equal straight PEC wires of radius `a` and **center spacing** `D>2*a`, the exact homogeneous differential TEM reference is `Zdiff=(eta/pi)*acosh(D/(2*a))`. This follows from the exact L/C formulas in Ellingson's section 7.1, with diameter `d=2*a`; its later logarithmic approximation applies to widely spaced wires. Insulated wires surrounded by air are an inhomogeneous problem and cannot simply use insulation permittivity in this formula. [Ellingson, Virginia Tech open textbook, Parallel Wire Transmission Line](https://eng.libretexts.org/Bookshelves/Electrical_Engineering/Electro-Optics/Book:_Electromagnetics_II_(Ellingson)/07:_Transmission_Lines_Redux/7.01:_Parallel_Wire_Transmission_Line).

Neither wire is intrinsically ground. Common voltage needs an environmental reference; use `Vc=(Vp+Vn)/2` relative to that reference and `Ic=Ip+In`. A finite artificial frame can affect the differential field and defines a different common-mode return problem. [Jinno et al., common-mode generation in multiconductor lines](https://pmc.ncbi.nlm.nih.gov/articles/PMC6803706/).

Dinc et al. derive helical/Floquet fields with twist wavenumber `2*pi/p` and show pitch/separation-dependent radiation using 3D FDTD. Their idealized current-filament assumptions and numerical examples do not supply a universal operating limit for insulated commercial cables. Faria's accessible abstract separately describes periodic effects for a twisted pair over ground; only its abstract/institutional record was inspected. [Dinc et al. (2021)](https://arxiv.org/abs/2103.13463), [Faria (2003), author institutional record](https://researchportal.ulisboa.pt/en/publications/a-theoretical-analysis-of-the-propagation-properties-of-the-twist/).

**Engineering inference:** the qualified straight-pair port provides a launch precheck, not proof of finite-pitch cable impedance. Put ordinary wave ports on uniform leads and model their transitions into the helix. A full twisted-pair study must vary pitch, geometric segmentation, mesh, number of turns/length and frequency, and check differential/common conversion and radiation. Distinguish axial from wire-path length. Use a finite 3D model or a demonstrably supported helical/periodic formulation; an ordinary 2D slice or ordinary periodic boundary does not establish helical support. No complete twisted-cable solve was run in this study.

## Shielded multiconductor interpretation and capability

Modal propagation quantities and conductor-terminal quantities have different bases and normalization. A full terminal characteristic matrix obeys `V=Z0 I`; its off-diagonal terms describe coupling. With equal/opposite pair currents and zero current in other signal terminals, algebra gives `Zdiff=Zpp+Znn-Zpn-Znp`. For a reciprocal symmetric pair this is `2*(Zself-Zmutual)`, not twice its diagonal. Other loads/induced currents require full network constraints. [Barth and Iyer, modal normalization](https://arxiv.org/abs/1702.01771), [Williams, NIST multiconductor characterization](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=920448).

For `Vnew=Qv V` and `Inew=Qi I`, use `Znew=Qv Z0 Qi^-1`; the voltage/current factors differ. With `Vd=Vp-Vn`, `Vc=(Vp+Vn)/2`, `Id=(Ip-In)/2`, `Ic=Ip+In`, preserve common/differential and pair-to-pair terms. In an asymmetric cable, these coordinates need not diagonalize propagation. A finite-line input impedance or per-length series impedance is not this forward-wave characteristic matrix.

`TerminalWavePort` supports multiple conductor terminals and pair mapping, with `reference_impedance="Z0"` by default. Computing the terminal matrix locally requires `tidy3d-extras` matched to the installed Tidy3D version and an RF entitlement. [TerminalWavePort API](https://docs.flexcompute.com/rf/v0.2.0.dev1/autogenerated/flexcompute/rf/tidy3d/terminalwaveport/), [result data paths](https://docs.flexcompute.com/rf/latest/user_guide/working_with_results/), [official Extras requirements](https://docs.flexcompute.com/projects/tidy3d/en/latest/extras/index.html).

### Verified two- and three-signal matrices

Twelve additional terminal configurations produced **36 frequency-indexed matrices** at 1, 5 and 10 GHz. The two-signal fixture uses the shielded-pair geometry above. The three-signal fixture has radius `0.4 mm` wires at `y=-1.8,0,+1.8 mm`, `z=0`, inside the same shield. Explicit P-I current loops surround each conductor independently. Electric symmetry `(0,0,1)` retains the vertically even transverse fields of all intended TEM modes while preserving both differential and common terminal quantities. Both physical terminal bases were solved completely: two or three modes, respectively.

Single-ended labels follow the explicit current specifications: `T0,T1` for the left/right pair, and `T0,T1,T2` from left to right for the three-signal fixture. All matrices use the enclosing shield as the reference. The paired output uses `T1` positive and `T0` negative; the three-signal model retains `T2` and its coupling. Pinned SDK instrumentation reuses each solved field basis through the **licensed SDK terminal transform** to verify mixed-mode output, rather than rerunning identical eigenproblems.

Every complex single-ended matrix entry is compared with scale `max(abs(Z_reference_ij),1 ohm)`. This gives small/zero entries an absolute error floor while retaining a relative criterion for larger terms. Window comparisons use full `8 / 9 mm` squares; mesh comparisons use `50,25,12.5 µm` steps throughout the internal dielectric. The same 1% window and 0.5% last-refinement thresholds apply to **all entries**, not just the diagonals. Fine-mode index errors must also stay below 1%.

| Internal signals | Window change | Maximum last-refinement change | Result |
| --- | ---: | ---: | --- |
| 2 | <0.000001% | 0.2588% | Qualified for this fixture |
| 3 | <0.000001% | 0.4896% | Qualified for this fixture |

The larger-window refinement controls also pass. Returned single-ended matrices are reciprocal within recorded precision and have positive real eigenvalues in these ideal lossless fixtures. Their SDK mixed-mode matrices agree with `Qv Z0 Qi^-1` to better than `1e-10 ohm`. This is a consistency check of normalization and coupling, not an independent impedance-accuracy benchmark.

At 5 GHz and the finest mesh, the real characteristic matrices in ohms are:

```text
Two signals:                     Three signals:
[[68.37269, 21.78704],            [[66.64618, 21.59609,  6.69167],
 [21.78704, 68.37269]]             [21.59609, 79.27448, 21.59609],
                                  [ 6.69167, 21.59609, 66.64618]]
```

For the two-signal pair, `Zdiff=93.17130 ohm`, matching the independent modal differential calculation, whereas twice the single-ended diagonal would incorrectly give `136.74538 ohm`. For the three-signal fixture, the mixed output order is `T2,Diff0@comm,Diff0@diff`: the pair's differential entry is `102.72848 ohm`, with nonzero coupling to both the remaining terminal and common coordinate. This is not a claim that those coordinates are uncoupled propagation modes.

Evidence: [terminal matrices](../../../assets/cable-port-study/terminal-cases.json) and [matrix qualification](../../../assets/cable-port-study/terminal-analysis.json). The recorded local results use `tidy3d-extras==2.12.0.dev1`.

These results establish working local terminal-matrix support and convergence for two representative continuous PEC shields. Arbitrary conductor counts/layouts, lossy or braided shields, seams, finite-line terminations, 3D terminal absorption and full twisted-cable launches remain separate validation work. In particular, the three-signal 0.4896% last-step result is close to the declared 0.5% threshold; tighter requirements need further refinement. No independent analytic matrix impedance reference was used.
