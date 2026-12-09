# Balanced two-wire and twisted pairs

Neither wire is inherently ground. Define `Vd=Vp-Vn` and `Id=(Ip-In)/2`; with opposite currents, `Id` equals the current on the positive wire. Common mode additionally needs a stated environmental/reference conductor. An artificial PEC port frame changes that common-mode problem.

For a uniform pair, include both conductors and the actual dielectric/environment in the port cross section. Keep each signal away from the PEC window boundary, then enlarge width and height while holding the physical pair and near-conductor mesh fixed. Select the differential field/current pattern, not merely the largest effective index. A homogeneous pair can have degenerate TEM propagation constants with different impedances.

For x propagation, equal radii `a`, spacing `D`, wires at `y=+/-D/2`, and a symmetric environment, the study uses electric symmetry `(0,-1,0)` to isolate the differential mode. Apply symmetry to the **simulation**, only when geometry, materials and excitation obey it. It must not silently suppress common-mode conversion in an asymmetric real cable.

```python
pair_current = rf.AxisAlignedCurrentIntegralSpec(
    center=(x_launch, D/2, 0), size=(0, contour_width, contour_height),
    sign="+", snap_contour_to_grid=False,
)
wave_port = rf.WavePort(
    name="pair", center=(x_launch, 0, 0), size=(0, W, H), direction="+",
    mode_spec=rf.MicrowaveModeSpec(
        num_modes=1, target_neff=eps_r**0.5,
        impedance_specs=rf.CustomImpedanceSpec(current_spec=pair_current),
    ),
)
```

Choose a contour enclosing only the positive wire and no other metal; the example uses P-I impedance. Verify `Ip+In` is near zero and compare the same normalization after refinement. In a homogeneous lossless nonmagnetic dielectric, the exact straight-pair reference is `Zdiff=(eta/pi)*acosh(D/(2*a))`, with **center spacing** `D>2*a`. Do not replace it with the large-spacing logarithmic approximation for closely spaced wires, or insert insulation permittivity into this formula for an insulated pair in air.

Use `TerminalWavePort` when actual per-conductor/common/differential quantities are needed and the terminal runtime is available. Confirm conductor labels before setting `differential_pairs`; do not infer them from trace names. A fixed 100-ohm reference does not enforce 100-ohm differential impedance.

For a twisted pair, specify pitch (one full turn), wire path/insulation, number of turns, environment, and axial versus conductor-path length. Ordinary axis-aligned wave ports belong on straight uniform leads; model their transition to the helix. The 2D lead study validates that launch basis only. Full-cable validation requires a finite 3D helix or an explicitly supported helical/periodic formulation, with pitch/segmentation/mesh/length convergence and differential/common conversion. Ordinary periodic boundaries do not imply helical support.

See the [study](sizing-study.md) for literature and measured limits. Primary references: [Ellingson, exact two-wire L/C formulas](https://eng.libretexts.org/Bookshelves/Electrical_Engineering/Electro-Optics/Book:_Electromagnetics_II_(Ellingson)/07:_Transmission_Lines_Redux/7.01:_Parallel_Wire_Transmission_Line), [Dinc et al., helical/Floquet analysis and 3D validation](https://arxiv.org/abs/2103.13463), [Flex RF wave ports](https://docs.flexcompute.com/rf/latest/user_guide/wave_ports/).
