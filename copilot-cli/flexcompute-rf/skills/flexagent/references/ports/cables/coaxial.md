# Coaxial cable ports

Prefer `WavePort` on a straight uniform section, normal to the cable axis. The window must contain the **entire dielectric annulus**, with the enclosing outer conductor included/contacted as the return. Do not use a small rectangle covering only the inner conductor. Inspect actual grid connectivity and the interior TEM field; an oversized window can also introduce exterior modes.

Let `a` be the inner-conductor radius, `b` the outer conductor's **inner** radius, and `c` its outer radius; `0 < a < b < c`. For an x-directed cable centered at `(y0,z0)`, an example window penetrates the surrounding shield at its side midpoints:

```python
if not 0 < a < b < c or not b < W/2 < c:
    raise ValueError("Cover the complete dielectric annulus and contact the shield.")
wave_port = rf.WavePort(
    name="coax", center=(x_launch, y0, z0), size=(0, W, W), direction="+",
    mode_spec=rf.MicrowaveModeSpec(num_modes=1, target_neff=eps_r**0.5),
)
```

This is one candidate for a circular enclosing shield, not a universal window rule. Square corners may lie outside a thin circular shield; verify mode identity and actual return contact. A larger window enclosing the complete outer metal is another candidate requiring the same checks. Do not enlarge a closed coax port using open-microstrip width/air multipliers. Converge window, curved-surface mesh and impedance definition independently.

For homogeneous lossless nonmagnetic fill, compare the TEM mode with `Z0 = eta/(2*pi) * ln(b/a)` and `n_eff = sqrt(eps_r)`. For connector transitions, faceted imported geometry, eccentric conductors or inhomogeneous fill, use the actual cross section rather than assuming the circular formula applies. Keep a uniform lead before the transition.

Only then consider `CoaxialLumpedPort` if a wave launch is unavailable or an electrically small approximate feed is intentional. Its source spans the annulus **between inner and outer conductors**:

```python
coaxial_lumped_port = rf.CoaxialLumpedPort(
    name="coax_lumped", center=(x_launch, y0, z0),
    inner_diameter=2*a, outer_diameter=2*b,
    normal_axis=0, direction="+", impedance=reference_impedance,
)
```

`outer_diameter` is the dielectric outer diameter / shield inner diameter, not `2*c` or jacket diameter. Its reference resistance does not measure the cable impedance. Match the physical annulus and assess electrical size at the highest frequency; record the change in launch approximation and de-embedding plane. A lumped substitution does not repair an unexplained modal failure.

See the [study](sizing-study.md) for the analytic comparison, mesh/window controls and limits. Sources: [Wave Ports](https://docs.flexcompute.com/rf/latest/user_guide/wave_ports/), [Lumped Ports](https://docs.flexcompute.com/rf/latest/user_guide/lumped_port_and_element/), [official SMA launch example](https://docs.flexcompute.com/rf/latest/examples/sma-edge-mount/).
