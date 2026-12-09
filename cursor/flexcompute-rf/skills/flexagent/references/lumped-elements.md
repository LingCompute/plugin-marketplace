# Passive lumped elements

Read for a discrete passive load, distinct from an excitation port. Inputs: connected conductors, terminal locations and polarity, frequency band, passive network values/topology, and physical element size.

Use a lumped approximation only when its spatial extent is electrically small over the relevant band. A larger physical package, distributed transmission line or resonant connector needs geometry or a validated reduced model.

Given `rf` from conventions:

```python
load = rf.LumpedResistor(
    name="load", center=(1000, 0, 100), size=(0, 200, 200),
    voltage_axis=2, resistance=100,
)
```

Place it in `Simulation(lumped_elements=[load], ...)`, not the TCM `ports`. The voltage axis must bridge the intended two conductors without shorting a third. `CoaxialLumpedResistor` needs matching analytic coaxial geometry.

For an RLC network, use the target SDK's `LumpedCircuitComponent`, `CircuitImpedanceModel`, and `LinearLumpedElement`. Confirm node labels, port nodes, SI values (ohms, henries, farads), passivity and series/parallel topology; then compare its impedance with a hand-calculated or circuit-model expectation across the band. A network that constructs successfully can still connect the wrong nodes.

Done when terminal contact, polarity, package-size approximation and impedance are verified. Check near-terminal grid resolution using mesh.

Source: [Lumped ports and elements](https://docs.flexcompute.com/rf/latest/user_guide/lumped_port_and_element/).
