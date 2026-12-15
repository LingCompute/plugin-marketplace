# Microstrip port window

Use for a signal trace over a reference ground with dielectric thickness `h`, trace width `w` and metal thickness `t`. Read with shared port decisions and planar-line convergence checks.

For propagation along x, the port lies in yz. Put the ground's upper face at `z=0`, dielectric in `0<z<h`, and trace in `h<z<h+t`. Define the **full** lateral width `W` and air clearance `d_air` above the trace's upper face:

```text
z_min = 0
z_max = h + t + d_air
port center = (x_launch, y_signal, (h+t+d_air)/2)
port size   = (0, W, h+t+d_air)
```

Start with a full width `W=10w` and air clearance `d_air=8h`:

```python
W, d_air = 10 * w, 8 * h
wave_port = rf.WavePort(
    name="P1", center=(x_launch, y_signal, (h+t+d_air)/2),
    size=(0, W, h+t+d_air), direction="+",
)
```

The lower edge meets the physical ground top. The upper edge sits `8h` above the trace, giving a total height of `9h+t`. Inspect the snapped window, vary the width and clearance individually and together, and check the same mode's field pattern and impedance against a larger window and finer mesh. Use smaller dimensions only after they meet the convergence target.

Prefer a wave port on a uniform line. When no suitable modal launch plane is available and the physical feed is a small discrete signal-to-ground gap, a `LumpedPort` is an approximate fallback. Connect its voltage direction from signal to the intended ground, keep its physical span much smaller than the relevant wavelength/10 at the highest frequency, and record its reference impedance and reference plane. Moving to a lumped feed changes the launch approximation; it does not resolve an unexplained wave-port convergence failure.

For an eligible small feed to the lower ground, choose its physical `feed_width` and `reference_impedance` explicitly:

```python
lumped_port = rf.LumpedPort(
    name="LP1", center=(x_launch, y_signal, h/2),
    size=(0, feed_width, h), voltage_axis=2, impedance=reference_impedance,
)
```

The [sizing study](sizing-study.md) reports a 0.49% impedance difference from the larger reference at `10w`/`8h`, versus 5.1% at `5w`/`3h` for the tested section. Use the larger case as a starting point and qualify the actual stackup and band.

Source: [Wave Ports](https://docs.flexcompute.com/rf/latest/user_guide/wave_ports/), including the planar-port diagram; [Lumped Ports and Elements](https://docs.flexcompute.com/rf/latest/user_guide/lumped_port_and_element/).
