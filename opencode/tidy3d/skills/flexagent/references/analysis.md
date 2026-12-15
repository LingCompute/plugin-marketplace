# Analysis

## Analyses by Simulation Type

| Type | Suggested analyses |
|---|---|
| FDTD, `FluxMonitor` | transmission and reflection spectra, insertion loss (dB), 3 dB bandwidth, extinction ratio |
| FDTD, `ModeMonitor` | transmission per mode, coupling efficiency, effective index |
| FDTD, `FieldMonitor` | field maps (`plot_field`), cuts, confinement |
| FDTD, `DiffractionMonitor` | efficiency per order, zeroth-order transmission |
| FDTD, field projection | far-field pattern, directivity |
| MODE | `n_eff` against wavelength or width, mode profiles, TE/TM identification, group index `n_g = n_eff − λ·dn_eff/dλ`, confinement |
| EME | S11 and S21 spectra, insertion loss `−10·log10(|S21|²)`, port modes, length sweep |
| SMATRIX | all Sij (magnitude and phase), return loss, isolation |
| HEAT / CHARGE | temperature map, maximum temperature, carrier densities; Δn from ΔT (`dn/dT` ≈ 1.8e-4 /K for Si) or from carriers (Soref-Bennett) for a later FDTD |
| Sweep | value of interest against the parameter, optimum, second-metric overlay |

Device hints: MZI free spectral range = c / (n_g · ΔL); cavity Q from a `FieldTimeMonitor` spectrum; 1×N imbalance = (max − min) / mean of the outputs; fiber or edge coupling with a Gaussian-overlap monitor; taper loss against taper length.

## Normalization

```python
T = sim_data["out"].flux.values  # FluxMonitor: already normalized to the source power
IL_dB = -10 * np.log10(np.clip(T, 1e-20, None))
amps = sim_data["through"].amps.sel(direction="+", mode_index=0)
T_mode = np.abs(amps.values) ** 2  # ModeMonitor: power in that mode
wavelength_um = td.C_0 / sim_data["out"].flux.f.values
```

Select data by dimension name (`.sel`, `.isel`), never by array position: the order of the dimensions is not the order you expect. An EME S-matrix entry has the dimensions `f`, `sweep_index` (only with a `sweep_spec`), `mode_index_out`, and `mode_index_in`:

```python
s21 = sim_data.smatrix.S21.sel(mode_index_out=0, mode_index_in=0)  # port 1 to port 2, mode 0 to mode 0
T_eme = (s21.abs ** 2).sel(f=td.C_0 / 1.55, method="nearest")  # one value per sweep_index
print(T_eme.dims, T_eme.values)
scale = sim_data.simulation.sweep_spec.scale_factors  # a length sweep: the cell-length scale of each sweep_index
```

## Physics Symptoms

| Symptom | Likely cause |
|---|---|
| Fields not decayed; "shutoff not reached" | run time too short for the device Q; or unphysical reflections |
| No resonance dips | resonator outside the domain, gap too large, or the source misses the bus waveguide |
| Transmission above 1 or below 0 | normalization, or a monitor that collects light from the wrong port |
| Ripples or oscillations in a spectrum | a port waveguide that stops before the PML, or too few frequency points or too short a run |
| Wrong `n_eff` | wrong mode index or polarization, or reading data outside `.modes` |

## Plots

- With the report tools listed, the figures the user sees go in the study dashboard (`SKILL.md`, "Showing Setups and Results"), not in PNG files.
- Use matplotlib and Tidy3D's own `.plot*()` helpers. Always label axes with units and add a title; add a colorbar to field maps.
- Colormaps: `inferno` for magnitude, `RdBu` centered at zero for real, imaginary, and phase, `viridis` otherwise.
