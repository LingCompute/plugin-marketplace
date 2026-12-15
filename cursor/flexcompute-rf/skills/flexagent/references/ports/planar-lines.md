# Microstrip, stripline, and CPW

Read with shared port decisions. Inputs: stackup, signal and ground topology, launch plane, shield boundaries, conductor thickness, band, and single-ended or coupled-line measurement.

For measured sizing examples, convergence criteria or the distinction between solve bounds and output padding, consult the [planar-port research report](planar/sizing-study.md). Its tested dimensions are examples, not universal defaults.

| Family | Set up | Check before accepting |
| --- | --- | --- |
| [Microstrip](planar/microstrip.md) | Wave-port lower edge meets the ground top; sweep full width and upper air clearance | Electrically small lumped fallback is available for a genuine discrete feed |
| [Stripline](planar/stripline.md) | Wave-port height spans the facing ground surfaces; sweep full width | Preserve both ground connections; a lumped fallback is an approximate discrete launch |
| [CPW / grounded CPW](planar/cpw.md) | Use a wave-port family; connect the intended side-ground reference and size from slot aperture | Inspect the intended CPW mode; qualify ordinary and conductor-backed sections separately |

For coupled or differential lines, `TerminalWavePort` is useful when terminal voltages/currents and mixed-mode S-parameters are the requested quantities. Modal `WavePort` remains appropriate when named electromagnetic modes are the measurement basis. Determine this from the requested result.

Given `rf` and after identifying physical terminals:

```python
port = rf.TerminalWavePort(
    name="P1", center=(-2000, 0, 0), size=(0, 3000, 2000),
    direction="+", differential_pairs=(("T0", "T1"),),
)
```

The pair is illustrative: first inspect the actual terminal mapping. Its first terminal is positive and its second negative. Preserve unpaired terminals and inspect the returned common/differential labels; do not assume pair number equals a geometric index. For differential impedance, inspect the coupled terminal matrix rather than doubling an arbitrary modal scalar.

Place the launch in a translationally uniform segment, away from a via, bend or taper. For sizing, use `port.to_mode_solver(simulation=sim, freqs=freqs)` and solve the resulting mode study through the verified local or authorized web route. Keep physical geometry, material, impedance convention and near-conductor mesh fixed while varying the artificial window; inspect actual gridded ground contacts.

Compare complex characteristic impedance against a larger-window reference over the band: `max_f |Z_case-Z_ref|/|Z_ref|`. A practical study target is at most 1% window change plus an independent mesh-refinement check (for example 0.5%). State the chosen tolerances and require a further enlarged reference to support them. Record effective bounds at each mesh level: match them where possible, or identify the refinement difference as including boundary snapping. Confirm the same physical mode through fields; neither a fixed 50-ohm S reference nor one plausible `n_eff` establishes convergence. Inspect fields inside the truncation boundary, where decay can be assessed, rather than accepting a field component forced to zero exactly on PEC. See mode analysis.

Sources: [Wave ports](https://docs.flexcompute.com/rf/latest/user_guide/wave_ports/), [CPW example](https://docs.flexcompute.com/rf/latest/examples/cpw-rf-photonics-1/).
