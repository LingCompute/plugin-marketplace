# Port decisions

Read for port selection or changes; then read only the relevant family: [planar lines](ports/planar-lines.md), [hollow waveguides](ports/hollow-waveguides.md), [SIW](ports/siw.md), or [cables](ports/cables.md).

Inputs: physical cross section, propagation direction, conductor connectivity, frequency band, desired modes, single-ended/differential measurement, reference impedance, and reference/de-embedding plane.

## Select the representation

| Physical measurement | Candidate |
| --- | --- |
| Electrically small discrete feed gap | `LumpedPort` |
| Circular coaxial transmission line | `WavePort` first; `CoaxialLumpedPort` only for a matching electrically small approximate annular feed |
| Guided modal excitation, including TE/TM waveguides | `WavePort` |
| Multiconductor terminal quantities or mixed-mode line measurements | `TerminalWavePort` |

Use the electrical size at the highest relevant frequency and in the relevant medium when assessing a lumped approximation. A waveguide name alone does not determine a port class. Verify the target SDK's lumped-port shape and impedance restrictions; they change across versions. In the verified development SDK a reactive `LumpedPort` uses `ImpedanceSpec(impedance=..., frequency=...)`, not a bare complex scalar; coaxial lumped ports remain purely resistive. Keep excitation ports separate from passive elements.

## Connectivity, window, and basis

Wave-port windows are axis-aligned. Their frame acts as PEC and connects conductors that touch it. Plot the gridded port and identify its reference conductor before assigning terminal pairs. Size the window using the waveguide family's ground contact and clearance rules, then check field identity and impedance convergence against window and mesh changes. Enclose the physical cross section of a shielded guide and maintain contact with its outer conductor.

`WavePort` reports a modal basis and takes `mode_spec`; `TerminalWavePort` reports a terminal basis and takes `terminal_specs`. Both default to `reference_impedance="Z0"`, which uses the solved characteristic impedance. Their absorber defaults differ. Inspect the actual configuration and identified terminal positions and labels before assigning pairs. Pair order defines polarity, and a terminal can appear in at most one pair.

## Impedance and verification

TEM/quasi-TEM conductor paths can use `AutoImpedanceSpec`; non-TEM SDK line impedance requires explicit voltage and/or current paths in `CustomImpedanceSpec`. Both paths define VI impedance; specifying only one uses power to infer the other (PV or PI). These definitions need not agree for non-TEM modes. For TE/TM, verify nonzero paths for each retained mode and compare the same convention with references. Field/dispersion-only analysis with plain `ModeSpec` does not supply SDK line impedance.

```python
port = rf.WavePort(
    name="P1", center=(-2000, 0, 0), size=(0, 3000, 2000),
    direction="+", mode_spec=rf.MicrowaveModeSpec(num_modes=1),
)
```

This is a construction example, not a validated cross section. Before a new 3D wave-port run, build `port.to_mode_solver(simulation=sim, freqs=freqs)` and verify field identity, impedance, propagation and window convergence through mode analysis. A cloud preflight needs its own covered execution authorization. After checking target-version support, use `ModeSortSpec` for physically justified sorting/filtering and consider `ModeInterpSpec` to reduce broadband mode solves; verify tracking, smoothness and interpolation accuracy first.

Sources: [Wave ports](https://docs.flexcompute.com/rf/latest/user_guide/wave_ports/), [lumped ports](https://docs.flexcompute.com/rf/latest/user_guide/lumped_port_and_element/).
