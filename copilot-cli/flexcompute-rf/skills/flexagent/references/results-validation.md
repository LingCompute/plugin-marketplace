# Results and validation

Read when interpreting data or deciding whether a result is credible. Inputs: requested quantity, actual returned labels, frequency samples, reference impedance/phase convention, and validation reference.

## Extract by identity

Inspect `tcm_data.smatrix().data` coordinates before `.sel(port_in=..., port_out=...)`. Typical excitation labels are a lumped port name, `WP1@0` for a modal port, `TWP1@T0` for a terminal, or `TWP1@Diff0@comm` / `TWP1@Diff0@diff` for mixed modes. Inspect actual labels and pairing instead of guessing them. Per-excitation fields and logs are in `tcm_data.data[excitation_label]`; identify its monitor name and output fields. Renormalization changes the reference impedance; de-embedding changes the reference plane. Neither repairs a bad launch or wrong mode.

Physics `exp(-i*omega*t)` and EE `exp(+i*omega*t)` conventions conjugate complex S/Z/Y and characteristic impedance. For the documented propagation convention, convert `gamma` with negative conjugation; confirm the definition used by the comparison tool. For complex reference impedances, `pseudo`, `power`, and `symmetric_pseudo` S definitions differ; identify the reference convention before comparison. For real references they agree.

Antenna directivity, gain and realized gain include different loss/mismatch factors. Inspect `get_antenna_metrics_data()` and its actual fields in the installed SDK; select the correct radiation monitor and excitation amplitudes. Show matching (`S11`) with radiation performance. Interpret polarization and angular cuts consistently; use linear power for lobe metrics before dB conversion.

For polarization requests, inspect `axial_ratio` and linear/circular components from the selected antenna result; check `partial_gain(pol_basis="linear"/"circular")` support and the RHCP/LHCP observation convention. Axial ratio is an amplitude ratio, so convert it with `20*log10`, unlike power/gain's `10*log10`. Compare the requested frequency and direction, not a differently selected main lobe.

For distributed RLCG or a custom field-based impedance check, read [transmission-line postprocessing](results/transmission-lines.md). It preserves the original RLCG and `ImpedanceCalculator` capabilities with explicit phase, path and per-length units.

## Credibility checks

- Inspect structure, port and grid slices before execution; compare solved mode fields/impedance before a new wave-port 3D run.
- Use an independent expectation: transmission-line/cutoff theory, a circuit model (for example scikit-rf when available), measurement, or a published benchmark.
- Refine mesh and artificial boundaries against the target metric; preserve the physical definition while comparing.
- For low-frequency, high-Q or deep-notch results, inspect each excitation's `SimulationData.log` and residual field energy. Content below roughly 1 GHz or near -60 to -70 dB merits inspection. Oscillatory S-parameters can indicate inadequate decay. Extend `Simulation.run_time` or lower `Simulation.shutoff` if decay is inadequate. For a new TCM with a sweep minimum below 1 GHz, default to `remove_dc_component=False` unless the user has specified a setting. Check low-frequency source power and field decay.
- Monitor data must correspond to the intended excitation, frequency and sweep member. Failure or missing data is not a zero response.

Report material, mesh, port, boundary, decay and convention limits that affect the requested conclusion. Local model construction does not establish solver accuracy. For cloud task recovery use web lifecycle.

Where exported, `RunTimeSpec` can set `Simulation.run_time` from an expected quality factor and source-duration factor. Inspect its evaluated duration and the actual energy decay; automatic runtime selection is not convergence evidence. Actual cost close to the estimate can suggest the full requested runtime was used, but does not prove under-decay.

Sources: [Working with results](https://docs.flexcompute.com/rf/latest/user_guide/working_with_results/), [S-parameter definitions](https://docs.flexcompute.com/rf/latest/user_guide/advanced_topics/sparameter_definitions/).
