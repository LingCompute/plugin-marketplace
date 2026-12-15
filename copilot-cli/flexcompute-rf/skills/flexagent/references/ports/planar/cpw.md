# CPW port window

Use for a signal strip of width `w` between slots of width `s` and two coplanar grounds. Read with shared port decisions and planar-line convergence checks. Include the actual substrate, finite ground widths, conductor thickness, backing plane and vias.

For this workflow, CPW uses the wave-port family: `WavePort` for modal measurements, or `TerminalWavePort` when terminal/mixed-mode quantities are required. Preserve that representation when a setup fails; repair the geometry, window, mode or mesh rather than silently switching to a lumped launch. This is the requested modeling policy, not a universal statement about all CPW excitation methods.

## Reference connection and lateral width

With propagation along x, the port is in yz. Its lateral frame should intersect the intended side grounds and keep the signal and both slots clear. A width multiplier based only on `w` can miss a large slot. Use the full aperture `A=w+2s` and aperture half-width `b=w/2+s`, then include sufficient ground on both sides. Enlarge the window while preserving the same reference connection. Moving its sides beyond finite grounds can change those grounds into floating conductors; that is a different boundary problem, not a valid convergence comparison.

Inspect actual gridded contacts and terminal labels. Confirm the intended CPW field pattern and detect slotline/box modes through field identity and band tracking.

## Clearance normal to the metal plane

Here “vertical” means z, normal to the board **within** the port plane, not the propagation direction normal to that plane. For an ordinary unbacked CPW with substrate `-h<z<0` and metal `0<z<t`, define:

```text
z_min = -h - d_sub
z_max = t + d_air
port z center = (z_min+z_max)/2
port height   = z_max-z_min
```

For symmetric finite side grounds of width `w_g`, keep the requested lateral edges inside those grounds. The reference still needs inspection after gridding:

```python
aperture = w + 2*s
if not aperture < W < aperture + 2*w_g:
    raise ValueError("The port sides must intersect the intended side grounds.")
z_min, z_max = -h-d_sub, t+d_air
wave_port = rf.WavePort(
    name="P1", center=(x_launch, y_signal, (z_min+z_max)/2),
    size=(0, W, z_max-z_min), direction="+",
)
```

An aperture-based starting heuristic is `d_air/b ≈ pi/(2*sqrt(6*epsilon))`, where `epsilon` is a fractional impedance-error target. Its proposed leading estimate is `|Delta Z|/|Z| ≈ (pi*b/(2*d_air))**2/6`: 5%, 2% and 1% give approximately `2.87b`, `4.53b` and `6.41b`. Treat these as trial clearances requiring numerical calibration, not certified error bounds. The coefficient has not been independently verified from the cited papers. Avoid extrapolating the perturbative expression into a very small window.

Start lower-side trials with `d_sub` around the larger of `3b` and a few substrate thicknesses, then test that side independently. Check air clearance, lower clearance and lateral width separately and jointly. A fixed multiple is accepted only after same-mode impedance convergence and mesh refinement over the requested band.

For grounded/conductor-backed CPW, place the lower edge on the actual backing-ground upper face when that is the intended reference. Model side-ground/backing connections and via fences faithfully; qualify its modes and window separately from unbacked CPW. A backing plane can change the modal spectrum and leakage.

See the [research report](sizing-study.md) for the tested aperture-clearance scan, mesh qualification and mode fields. It also distinguishes the eigensolve window from padded output coordinates; output padding alone does not locate the PEC boundary.

Sources: [Wave Ports](https://docs.flexcompute.com/rf/latest/user_guide/wave_ports/); [finite-ground CPW paper](https://doi.org/10.1049/iet-map.2011.0245) for the broader conformal-mapping context, not verification of the heuristic coefficient; [conductor-backed CPW analysis](https://ietresearch.onlinelibrary.wiley.com/doi/full/10.1049/iet-map.2012.0594).
