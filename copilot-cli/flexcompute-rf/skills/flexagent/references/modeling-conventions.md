# Modeling conventions

Read when constructing a new model or changing its common assumptions. Component edits can use the existing model's conventions.

## Inputs and ownership

State the frequency band, requested quantities, dimension convention, and device interfaces. An S-matrix, characteristic impedance, input impedance, and realized gain are different outputs.

Current is in amperes. SDK constants use the same micrometer convention: `C_0` in um/s, `EPSILON_0` in F/um, `MU_0` in H/um, and `ETA_0` in ohms. Derived result datasets can use SI units; inspect their units rather than assuming all per-length results are per micrometer.

Use the `flexcompute.rf` namespace:

```python
import numpy as np
import flexcompute.rf.tidy3d as rf
import flexcompute.rf.web as web

mm = 1000
freqs = np.linspace(2e9, 6e9, 41)
f_max = float(freqs[-1])
```

Choose frequencies before auto-mesh wavelength, monitor frequencies, material fits, and run duration. Requested frequency-monitor samples must lie within the TCM sweep's minimum/maximum; intermediate points are allowed. Ordinary field monitors need not share its exact grid. If the target SDK requires radiation samples in `TCM.freqs`, merge those in-band points into the TCM grid and state the additions. Ask before changing a user-fixed grid. Align samples for cross-comparison and use sparse recordings where appropriate.

| Object | Owns |
| --- | --- |
| `Structure` | Geometry and medium |
| `Simulation` | Domain, structures, grid, boundaries, ordinary monitors, passive lumped elements, run time |
| `TerminalComponentModeler` | Base simulation, ports, frequency sweep, radiation monitors, port-derived simulations |
| `ModeSolver` | Cross-section plane, mode settings, frequencies, base simulation |

Use TCM for finite port-driven 3D S-parameters, mode analysis for a uniform section, and bare `Simulation` for non-port problems such as scattering/RCS, absorber characterization, periodic metasurfaces or pulse propagation. A wave-port preflight does not characterize the complete device.

## Assembly and inspection

Define materials before structures; combine only the components the physical model needs. Reuse `Simulation.from_scene()` when the user already has a Scene; otherwise direct construction is enough.

For overlapping structures, inspect ownership in slices. Non-default `structure_priority_mode` belongs on the TCM: it overrides the base model unless `None`. For structures without explicit priority, conductor mode orders PEC > lossy metal > other media, then list order; equal mode follows structure order. Verify available values in the target SDK.

Inspect critical layers, feed gaps, vias, port planes, and final grid with `plot_sim`, `plot_port`, `plot_sim_grid`, and `simulation.plot_grid`. The base grid plot exposes layer-refinement markers; the TCM grid plot shows the final grid. Zoom in with axis limits; use `monitor_alpha=0` or `fill_structures=False` when overlays obscure features.

Set `plot_length_units` for readable axes and check the displayed scale before choosing zoom limits; the default is micrometers. If available, the base simulation's `plot_3d` provides additional geometry inspection, alongside the critical 2D slices.

Done when geometry, output ownership, units, frequencies, and solver choice agree. For execution read web lifecycle; for credibility read results validation.

Source: [RF overview](https://docs.flexcompute.com/rf/latest/user_guide/overview/), [structures and scene](https://docs.flexcompute.com/rf/latest/user_guide/structure_and_scene/).
