# Multimode hollow-guide protocol

## Define and identify the channels

State the requested physical modes, complete degenerate groups, frequency-dependent propagating/evanescent classification and cutoff guards. Request extra candidate modes, then match by analytic field/symmetry and overlap. In the study, 12 candidates qualify five rectangular/eight circular channels; increasing to 16 leaves their results stable. This is a tested candidate buffer, not a universal count rule.

For an initial field-only calculation, given the physical `sim`, `port_center`, `port_size`, `candidate_count` and `freqs`:

```python
field_modes = rf.ModeSolver(
    simulation=sim, plane=rf.Box(center=port_center, size=port_size),
    mode_spec=rf.ModeSpec(num_modes=candidate_count), freqs=freqs,
)
```

This constructs a standalone field/dispersion analysis; it does not solve or produce RF line-impedance data. Match its geometry, priority and grid to the intended port. For non-TEM line impedance, explicitly define a voltage and/or current integration path for each retained mode using `CustomImpedanceSpec`, then perform the port-derived calculation. An all-`None` tuple omits that prerequisite and is not a valid non-TEM line-impedance configuration; its failure is not evidence of a defective mode solver. Plain `ModeSpec` is appropriate when only fields/propagation are requested.

Use `wg_TE_fraction`/`wg_TM_fraction` or longitudinal E/H to distinguish waveguide families. Plain `TE_fraction`/`TM_fraction` describe transverse x/y electric polarization and can discard valid channels if used as TE/TM family filters. For a degenerate group, orthonormalize common-domain field columns and compare the smallest squared singular value of their cross-overlap matrix. Reject missing/rank-deficient groups. Individual-vector overlap can fall after a harmless basis rotation.

## Compare the intended impedance

In homogeneous lossless filling, the transverse field wave impedances are `Z_TE=omega*mu/beta` and `Z_TM=beta/(omega*epsilon)`. Recover a pure canonical TE/TM basis before evaluating them within mixed equal-cutoff groups. Transform E **and H** with the same basis coefficients. A raw hybrid vector need not have either pure-family impedance.

SDK `CustomImpedanceSpec` defines VI line impedance from both paths, PV from a voltage path, or PI from a current contour. Non-TEM line-impedance calculations require these explicit path definitions. A TE10 voltage line can cancel for higher modes; choose and verify nonzero per-mode paths over the band. Reproduce the same path convention analytically if comparing SDK `transmission_line_data.Z0`. The study's E/H wave impedance is a separate quantity, as is a chosen S-parameter reference resistance.

After identifying the complete propagating set, supply `selected_modes`, `required_modes` and `per_mode_impedance_specs` indexed in the actual candidate basis. Given those independently checked paths and `reference_impedance`:

```python
if (len(selected_modes) < required_modes
        or len(set(selected_modes)) != len(selected_modes)
        or any(i < 0 or i >= candidate_count for i in selected_modes)):
    raise ValueError("Select the complete verified physical channel set.")
if (len(per_mode_impedance_specs) != candidate_count
        or any(not isinstance(per_mode_impedance_specs[i], rf.CustomImpedanceSpec)
               or (per_mode_impedance_specs[i].voltage_spec is None
                   and per_mode_impedance_specs[i].current_spec is None)
               for i in selected_modes)):
    raise ValueError("Every retained non-TEM channel needs an explicit voltage or current path.")
port = rf.WavePort(
    name="WG", center=port_center, size=port_size, direction="+",
    mode_spec=rf.MicrowaveModeSpec(
        num_modes=candidate_count, impedance_specs=per_mode_impedance_specs,
    ),
    mode_selection=selected_modes, reference_impedance=reference_impedance,
    absorber=False, extrude_structures=False,
)
```

The constructor preserves the supplied choices; it does not prove paths, identity or cutoff validity. Keep mappings across the frequency band, and retain full group matrices if a numerical basis rotates. Use the current `mode_selection`; `mode_index` is deprecated in this fixture SDK.

## Convergence and 3D termination

For **every** retained channel/group, check analytic cutoff/propagation, intended impedance, grid/window sensitivity, candidate-count sensitivity and subspace overlap. Near cutoff, `delta_beta/beta` amplifies cutoff-wavenumber error by approximately `(kc/beta)^2`. Exact-cutoff TE/TM impedance limits are singular/zero; mark guarded points explicitly. Three sampled frequencies do not establish continuous-band convergence.

The verified default internal absorber currently selects only the first selected mode; the SDK warns that multimode absorption is incomplete. Therefore `num_modes>=5` with default `absorber=True` is not a five-mode matched termination. A candidate alternative is `absorber=False` with the **physical uniform guide explicitly extended into longitudinal PML**. This requires a separate all-mode reflection/extension-length/grid/PML study in 3D. In this SDK, `extrude_structures=True` with `absorber=False` is rejected, so it cannot substitute for that physical extension.

Preserve all selected port-mode channels and relevant coupling entries in the S-matrix; five retained modes at each of two ports imply ten modal channels, not an ordinary two-channel `.s2p`. Carry any basis transformation consistently through excitation, extraction, references and both ports. The [study](sizing-study.md) establishes 2D modal stability only; no multimode 3D absorption or S-matrix was validated.

Sources: [Flex RF Wave Ports](https://docs.flexcompute.com/rf/latest/user_guide/wave_ports/), [ModeSortSpec](https://docs.flexcompute.com/rf/v0.2.0.dev1/autogenerated/flexcompute/rf/tidy3d/modesortspec/), [principal-angle implementation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.subspace_angles.html).
