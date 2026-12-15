# Substrate-integrated waveguide

Use for conventional full SIW: dielectric between continuous top/bottom plates and two periodic via rows. Inputs: dielectric model/band, clear plate separation `h`, metal thickness, via outer conducting diameter `d`, longitudinal center pitch `p`, row **centerline** separation `W`, physical feed/transition, operating band and reference plane. Distinguish `W`, the via-center inner gap `W-d`, and approximate equivalent width `a_eff`. Model plated barrels/holes when their geometry or loss matters; solid PEC posts are an explicit idealization.

## Default for a direct SIW port

For a conventional straight SIW with aligned via rows and TE10-like operation, **use a modal `WavePort` through the centers of a facing via pair**. This is the recommended starting setup for a direct-SIW request; a microstrip/CPW transition is needed only when that physical feed is part of the requested device.

1. Put the axis-aligned plane normal to propagation, in a straight, regular part of the fence away from the device discontinuity. Both rows must intersect the plane in metal.
2. For solid/equivalent-solid posts, start with full width **`W`**, placing each lateral boundary inside a post. More generally, `port_width = W-d+2*side_overlap`, with boundaries inside the actual inward-facing metal. For hollow plated barrels choose `0 < side_overlap < barrel_thickness`; `W` can put the frame in the hole instead. Preserve the modeled barrel and hole.
3. Use full height **`h+2*plate_overlap`**, with `0 < plate_overlap < plate_thickness`, so the top/bottom boundaries lie inside the physical grounds. Confirm all four contacts after grid snapping. `a_eff` estimates cutoff; it does not replace this physical window rule.
4. Inspect a few candidates in preflight, confirming the dominant index 0 is TE10-like throughout the band; retain **one** mode in the production port. Define a centered voltage path through the clear dielectric height for PV impedance. Keep its endpoints on the inner plate surfaces and inside the port rectangle.
5. Start with **`absorber=True, extrude_structures=True`** for the via-bisecting launch. Extrusion extends the local section behind the source into the internal absorber; inspect the expanded geometry and keep that extension outside the device region being measured. Retain the default source frame initially. In the verified SDK, extrusion requires the internal absorber, and its automatic broadband setup requires TCM frequency samples spanning a nonzero band.

The study's solid-post fixture therefore starts at **12 mm full width by 0.543 mm full height**, with a **0.508 mm** voltage path. Use the via-center section B in the report. The empty gap section C is not the default: its lateral PEC frame, rather than physical via metal, can determine the local mode.

This is a practical launch recommendation supported by local geometry/window controls and the SDK contract, not a demonstrated reflection-free periodic-mode termination. Validate the direct launch with a straight-SIW reference before interpreting device S parameters.

## Size and identify the working mode

Start with `a_eff ≈ W-d²/(0.95p)` and `fc10 ≈ C_0/(2*a_eff*sqrt(eps_r))` for homogeneous nonmagnetic fill. Check the requested band above TE10-like cutoff and below the estimated TE20-like onset, with project-appropriate margin. These are initial estimates, not a certified SIW passband. Conventional thin SIW predominantly preserves TE_m0-like guided families; the full rectangular TE/TM catalog does not transfer to a via fence. Check higher-order lobes, leakage and periodic stopbands when extending the band.

The literature's `d < lambda_g/5` and `p <= 2d` are sufficient low-radiation design rules in their stated regime, not universal acceptance thresholds. Use **guided** wavelength over the requested band. Preserve electrical contact between every via and both plates.

## Define impedance explicitly

For the **solid-post direct launch**, take +z propagation, row spacing along x, plate separation along y and a plane centered on the facing vias. After identifying the TE10 candidate:

```python
pv = rf.CustomImpedanceSpec(
    voltage_spec=rf.AxisAlignedVoltageIntegralSpec(
        center=port_center, size=(0, h, 0), sign="+",
    )
)
port = rf.WavePort(
    name="SIW", center=port_center,
    size=(row_spacing, h + 2 * plate_overlap, 0),
    direction="+", absorber=True, extrude_structures=True,
    mode_selection=(0,),
    mode_spec=rf.MicrowaveModeSpec(
        num_modes=1, impedance_specs=(pv,),
    ),
)
```

Here `row_spacing=W`; adapt the width to the inward-facing metal for a hollow barrel. This single-mode constructor follows the candidate preflight, rather than asking the internal absorber to terminate multiple modes. The same path can vanish for higher modes, requiring their own lobe/path choices. Distinguish SDK PV/PI/VI line impedance, E/H wave impedance and a chosen S-parameter normalization such as 50 ohms. A successful constructor or local solve does not establish 3D matching.

## Acceptance

Combine layer refinement at plates with local via/gap/junction refinement, including thin barrel metal when modeled. Inspect the expanded TCM, snapped grid and actual port bounds. In mode preflight, require TE10 field identity and convergence of the **same** impedance definition while varying the window within the enclosing metal and refining the mesh. The equivalent control's 1% window and 0.5% last-step criteria are useful initial local targets.

For direct-port qualification, simulate a straight SIW with matching center-cut ports, then change the lead length by integer pitches and refine the launch/via grid. Compare reflection, transmitted mode purity and calibrated propagation at consistent reference planes; include side-region/PML and loss checks needed by the output. If this fails, adjust the local launch/extension before trusting the device result. A physical uniform-feed transition is an alternative when it belongs in the requested measurement; a continuous-wall `a_eff` model remains a labeled analytical control. A lumped port requires an actual electrically small coupler, rather than replacing the SIW TE10-like volume with a TEM signal-return pair.

Read the [research and numerical report](siw/sizing-study.md) for literature, the qualified equivalent-guide fixture and measured cut-phase counterexamples. It does not certify a real SIW's 3D impedance or loss.

Sources: [Wu et al. (2003), design rules and transitions](https://www.mtt-serbia.org.rs/files/MWR/MWR2003dec/Vol9No2-02-KWu.pdf), [Xu and Wu (2005), mode families and periodic propagation](https://doi.org/10.1109/TMTT.2004.839303), [Flex RF wave ports](https://docs.flexcompute.com/rf/latest/user_guide/wave_ports/).
