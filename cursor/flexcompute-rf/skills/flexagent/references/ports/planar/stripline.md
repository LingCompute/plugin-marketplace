# Stripline port window

Use for a trace embedded between two reference ground planes. Inputs include trace width/thickness, dielectric layers, both trace-to-ground distances, ground connectivity and any physical side shielding. Read with shared port decisions and planar-line convergence checks.

For propagation along x, let the lower ground's upward-facing surface be `z=0` and the upper ground's downward-facing surface be `z=H`:

```text
port center = (x_launch, y_signal, H/2)
port size   = (0, W, H)
```

```python
W = 5 * w
wave_port = rf.WavePort(
    name="P1", center=(x_launch, y_signal, H/2),
    size=(0, W, H), direction="+",
)
```

The port meets both facing ground surfaces. Keep `H`, the trace position and the dielectric stack fixed during the width study. Start at full lateral width `W=5w`, giving `2w` of clearance on each side of a centered trace. Check field identity and impedance convergence as you move the artificial lateral PEC frame farther from the trace.

The PEC frame connects conductors that touch it. Verify that the two grounds are intended to be the same reference; retain asymmetric stackups and actual ground connections. Check the effective snapped window and higher-mode onset across the band.

When a suitable wave-port launch cannot be provided, an electrically small `LumpedPort` can represent a discrete signal-to-reference feed. Choose its terminals and voltage axis from the actual feed, preserve both ground-net connections, and record the changed launch/reference-plane approximation. Its physical span should be much smaller than the relevant wavelength/10 at the highest frequency. A single gap excitation is not automatically a matched stripline eigenmode.

For an eligible feed to the lower ground, `z_signal_bottom` is the trace's lower face measured from that ground; this preserves an asymmetric trace position:

```python
lumped_port = rf.LumpedPort(
    name="LP1", center=(x_launch, y_signal, z_signal_bottom/2),
    size=(0, feed_width, z_signal_bottom), voltage_axis=2,
    impedance=reference_impedance,
)
```

The [sizing study](sizing-study.md) reports a 4.9% impedance difference from the wider reference at `3w`. Use `5w` as the starting point and qualify the actual stackup and band.

Source: [Wave Ports](https://docs.flexcompute.com/rf/latest/user_guide/wave_ports/), including the planar-port diagram; [Lumped Ports and Elements](https://docs.flexcompute.com/rf/latest/user_guide/lumped_port_and_element/).
