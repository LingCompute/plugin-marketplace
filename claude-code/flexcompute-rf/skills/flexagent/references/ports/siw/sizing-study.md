# SIW launch, cutoff and impedance study

Research and computation: 2026-11-05. Scope: TE10-like operation in conventional full SIW, with higher-mode/cutoff checks. Half-mode, ridged, corrugated, intentionally leaky and multilayer variants need separate analysis. All calculations here are local, lossless 2D controls; no cloud task was submitted.

## Practical conclusion: direct SIW WavePort

For the studied aligned solid-post fence, **choose the via-center section B as the default direct launch**. Use the following starting configuration, rather than requiring an added microstrip transition:

| Setting | Default for this fixture |
| --- | --- |
| Port class and selected mode | `WavePort`, `num_modes=1`, `mode_selection=(0,)` after candidate preflight confirms dominant TE10-like identity |
| Plane | Normal to +z, through the centers of both facing posts |
| Full window | **12 mm × 0.543 mm**: lateral frame inside the posts, vertical frame 0.0175 mm inside each ground plate |
| Explicit PV path | Centered y-directed line, **0.508 mm** long between inner plate surfaces |
| Launch termination | **`absorber=True`, `extrude_structures=True`**; inspect the generated extension behind the source |
| Mode preflight | Verify TE10 field identity, actual frame contacts, and the same impedance under mesh/window changes |

The via-center local wave impedance is unchanged across the tested 11.7, 12 and 13.2 mm windows; the 12 mm choice places the lateral boundaries directly in post metal. In contrast, the gap section's 10 GHz wave impedance changes by about 8.1% across the width controls. These observations favor B as a robust starting section. They do not establish a matched 3D termination: the local B aperture is `W-d`, so its mode and impedance remain distinct from the complete periodic guide.

For **real hollow plated vias**, the solid-post 12 mm rule is not automatic. Place each boundary within the inward-facing metal barrel: for symmetric rows, `port_width = W-d+2*side_overlap`, with `0 < side_overlap < barrel_thickness`. A boundary at the via axis may instead lie in the hole. Resolve this thin metal and verify contacts after snapping; the solid-post numerical qualification does not validate plated-barrel accuracy.

The extrusion setting follows the [via-bisecting port recommendation](https://docs.flexcompute.com/rf/latest/user_guide/wave_ports/). The recorded 2D sweep uses `absorber=False` without extrusion. The extruded setup also produces a TE10-like mode in a local 10 GHz preflight and one internal absorber in a TCM at 8, 10 and 12 GHz. The automatic broadband absorber needs a nonzero TCM frequency span. Validate the direct port on a **straight SIW reference**, including reflection, mode purity, launch mesh and integer-pitch lead lengths. Use a uniform-feed transition when the physical device includes that feed.

## Literature and physical interpretation

[Wu, Deslandes and Cassivi (2003), Section III.A–B](https://www.mtt-serbia.org.rs/files/MWR/MWR2003dec/Vol9No2-02-KWu.pdf) gives `d < lambda_g/5` and `p <= 2d` as simulation-derived sufficient conditions to suppress radiation loss, while recognizing designs outside them. Its rectangular-guide mapping concerns the single-mode regime. Its microstrip taper and CPW slot transitions are physical launch examples, rather than evidence that a local SIW gap slice is a uniform waveguide.

[Xu and Wu (2005), Sections II–VI](https://doi.org/10.1109/TMTT.2004.839303) explains conventional TE_m0-like guided families through sidewall-current continuity, and treats leakage, dispersion and periodic stopbands using periodic analysis and calibrated two-length multimode extraction. A local z-invariant mode solve omits this longitudinal periodicity. Different higher modes can require different equivalent widths; doubling a TE10 cutoff is only a first TE20 estimate.

The common initial width model is `a_eff = W-d²/(0.95p)`, also used explicitly in the design process of [Cheng (2012), equations (1)–(2)](https://www.jpier.org/ac_api/download.php?id=12061602). Here `W` is our row-centerline spacing, `d` the outer conducting diameter and `p` the center pitch. Supply this convention explicitly when importing dimensions. The Xu paper's corrected equation typography and exact fitted domain were not independently visually verified in this pass; no refined-formula accuracy claim is made.

For intrinsic SIW propagation, use calibrated multiple lengths or a supported periodic solver. For a direct local SIW wave port, record the periodic phase, frame contacts and extruded structures, then test launch/length dependence in 3D. When a physical microstrip/CPW feed is part of the device, its port and transition instead define feed-to-SIW S parameters. A lumped excitation represents a physical small feed, not an intrinsic TEM signal-return interpretation of the SIW volume.

## Fixture and conventions

The recorded local sweep uses `flex-rf==0.2.0.dev0` and `tidy3d==2.12.0.dev1`.

| Quantity | Value |
| --- | ---: |
| Relative permittivity, homogeneous, real | 3.55 |
| Clear dielectric height `h` | 508 µm |
| Plate thickness | 35 µm |
| Row centerline spacing `W` | 12,000 µm |
| Ideal solid PEC post diameter `d` | 600 µm |
| Longitudinal center pitch `p` | 1,000 µm |
| Via-center inner gap `W-d` | 11,400 µm |
| Classical `a_eff`, rounded to grid convention | 11,621.052734375 µm |
| Sampled frequencies | 8, 10, 12 GHz |

These are illustrative dimensions, not a material-library recommendation. The unrounded width is 11,621.052631579 µm; its 0.000103 µm rounding aligns critical coordinates to a 1/1024 µm grid and has negligible effect on the stated accuracy.

Propagation is +z, width x and substrate height y. The equivalent guide uses four explicit primitive PEC wall boxes, homogeneous dielectric and no local subpixel averaging. It has no real via-fence leakage or periodic stopband. Windows overlap each sidewall by 100 or 200 µm and each plate by 17.5 µm, preserving the same physical aperture. Three candidate modes are solved; only the TE10 field-verified first candidate is retained. The center y-directed voltage line joins the two inner plate surfaces; an explicit `CustomImpedanceSpec` defines SDK PV impedance. Unused candidate paths are `None`; the retained non-TEM mode has a real path.

### Cut locations and transverse sections

The plan view locates the two physical SIW cuts in the x-z plane. The top plate is omitted to expose the post rows; both plates remain present in the modeled structure. Three posts per row are shown, without asserting a physical guide termination there. Cut B passes through post centers (`z0 = 0`); cut C passes midway between neighboring posts (`z0 = p/2`). The equivalent continuous enclosure in panel A is a separate control model.

![Physical via rows and the two longitudinal cut locations](../../../assets/siw-port-study/cut-locations.png)

The transverse panels are generated from the same fixture geometry used by the study, with +z normal to the page. Dark regions are physical PEC and light blue is dielectric. The dashed red rectangle is the PEC port frame, and the green arrow is the explicit full-height voltage path. The y scale is enlarged for readability; the annotated dimensions remain physical. These are geometry sections, not field-intensity or mesh plots.

![Equivalent enclosure, via-center section and gap section with port frames and voltage paths](../../../assets/siw-port-study/cross-sections.png)

| Section | Physical lateral enclosure in the local plane | Illustrated port full width | Meaning |
| --- | --- | ---: | --- |
| A: equivalent guide | Continuous PEC walls; clear aperture `a_eff = 11.62105 mm` | 11.82105 mm | 0.1 mm overlap into each sidewall; the study also tests 0.2 mm. |
| B: via center | Two post cross sections, each 0.6 mm wide; clear inner gap `W-d = 11.4 mm` | 12 mm | The frame contacts the physical posts. This is a local slice of the periodic SIW. |
| C: via gap | No physical lateral PEC intersects this plane | 12 mm | The frame creates an artificial local sidewall. Orange dotted lines show the 11.7 and 13.2 mm width controls. |

Every panel uses a 0.543 mm port height, overlapping 0.0175 mm into each plate. The voltage path spans the 0.508 mm dielectric gap. The physical plates extend beyond the illustrated window. Cut C uses a translated local coordinate so the original `z0 = p/2` plane is evaluated at local `z = 0`; no additional geometry change is implied. Neither B nor C is the longitudinally periodic SIW mode by itself.

### Impedance reference

For this centered TE10 convention, define `g = sqrt(1-(fc10/f)^2)`:

```text
fc10 = C_0/(2*a_eff*sqrt(eps_r))
n_eff = sqrt(eps_r)*g
Z_TE = eta_0/(sqrt(eps_r)*g)             # transverse E/H wave impedance
Z_PV = (2*h/a_eff)*Z_TE                 # centered full-height voltage, modal power
```

The PV expression follows from integrating `E_y ∝ cos(pi*x/a_eff)` through height and modal power over the aperture. The two impedances differ by the fixture's geometric factor; neither implies a 50-ohm matched device. Lossy or strongly periodic SIW requires a separately defined complex normalization and validation.

## Cutoff and higher-mode checks

The equivalent model gives `fc10 = 6.845908 GHz`, estimated `fc20 = 13.691816 GHz` and `fc30 = 20.537724 GHz`. Thus the sampled band is above the fundamental cutoff and below the first estimated width higher mode. An additional field-only control solves six candidates at 12, 14 and 21 GHz with 25 µm lateral spacing, checks the first three transverse lobe patterns, and confirms respectively one, two and three propagating width modes among them. Real and imaginary effective-index components agree with the corresponding closed-guide analytical branches within 0.1% (absolute tolerance 1e-6); below-cutoff candidates are counted as evanescent, not propagating channels. This control returns fields, not higher-mode SDK line impedances.

The closed rectangular model's height scale is about 156.61 GHz; this is an electrical-size warning, **not** proof of a stable SIW TE01 branch. Real-fence dispersion can move these onsets and add stopbands or leakage. A continuous-band single-mode guarantee does not follow from three samples.

The minimum estimated guided wavelength at 12 GHz is about 16.1444 mm. Thus `d = 0.6 mm < lambda_g/5` and `p/d = 1.667 <= 2` meet the cited conservative starting rules over this sampled TE10 band. This check does not measure attenuation, losses or manufacturing sensitivity.

## Numerical qualification and counterexamples

Acceptance for the equivalent control: at all three frequencies and both windows, relative analytic error <=1% for `n_eff`, E/H wave impedance and PV line impedance; final refinement change <=0.5%; window change <=1%; squared TE10 transverse-field overlap >=0.99.

Refinement factors 1, 2, 4, 8, 16 and 32 give nominal 8, 16, 32, 64, 128 and 256 cells through the dielectric. Lateral spacing decreases from 200 to 25 µm through factor 8, then stays at 25 µm while the voltage/power integration is refined through the height. Critical physical surfaces and requested port edges are explicit grid nodes. The stored actual eigensolve bounds distinguish them from padded field-output coordinates.

Twelve equivalent configurations qualify the final two-window result. Six additional local diagnostics use actual cylindrical post geometry at either the post center or midway between posts, with full widths 11.7, 12 and 13.2 mm. These are **18 configurations / 54 retained-mode frequency records**, plus the separate higher-mode control's nine channel records, not real SIW propagation solutions.

| Quantity | Maximum analytic error, finest (%) | Maximum last-step change (%) |
| --- | ---: | ---: |
| Effective index / beta | 0.0005181 | 0.000000099 |
| E/H wave impedance | 0.0005179 | 0.000000107 |
| SDK PV line impedance | 0.19439 | 0.21842 |

All final window changes are below 0.000001%; the TE10 field overlap exceeds 0.999999. At 10 GHz the equivalent-guide E/H wave impedance is approximately 274.303 Ω, whereas the finest SDK PV line impedance is approximately 23.937 Ω (analytic PV 23.982 Ω). Coarser PV values continue changing after E/H wave impedance has stabilized; refining only lateral propagation accuracy would miss this error. The raw files preserve every coarse result.

At the via-center cut, all three windows give E/H wave impedance about 279.165 Ω at 10 GHz: the section behaves like a closed guide with inner gap `W-d`, rather than `a_eff`. At the gap cut, increasing the full width from 11.7 to 13.2 mm changes E/H wave impedance from about 272.689 to 250.571 Ω and `n_eff` from 1.38154 to 1.50349. The imposed PEC frame sets this artificial guide's width. Even a clean TE10-looking field or stable via-center window does not recover the periodic SIW mode.

![Equivalent-guide convergence and local cut-phase sensitivity](../../../assets/siw-port-study/convergence.png)

Evidence: [all main configurations and model hashes](../../../assets/siw-port-study/cases.json), [all main frequency records](../../../assets/siw-port-study/modes.csv), [higher-mode cutoff control](../../../assets/siw-port-study/cutoff-control.json), [recomputed qualification metrics](../../../assets/siw-port-study/summary.json).

## Limits and 3D validation

For a real design, combine plate/layer refinement with local via/gap/junction refinement, including longitudinal pitch sampling. Inspect plate-via connectivity after gridding. Compare lengths separated by integer pitches, phase/launch choices, dielectric/conductor losses, radiation clearance, PML reflection and conversion into higher modes. Use calibrated multimode extraction where coupling matters, rather than interpreting raw `S21` phase as propagation through a reflection-free line. Reference planes and feed-transition contributions must be stated before reporting impedance or attenuation.

These local cuts qualify the cross-sectional modes. Use a 3D study to check direct port matching, periodic propagation, S-parameters, attenuation and plating/loss sensitivity. See [wave-port behavior](https://docs.flexcompute.com/rf/latest/user_guide/wave_ports/) and [meshing](https://docs.flexcompute.com/rf/latest/user_guide/meshing/).
