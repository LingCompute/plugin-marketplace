from __future__ import annotations


TEMPLATE = {
    "id": "taper_fdtd",
    "name": "Waveguide Taper / Size Converter (FDTD)",
    "category": "waveguides",
    "sim_type": "FDTD",
    "description": (
        "Linear or Euler taper between two waveguide widths. SOI strip taper built "
        "with gdstk RobustPath segment width transition. Measures transmission of the "
        "fundamental mode to verify adiabaticity vs taper length. Use this as the "
        "starting point for spot-size converters, mode-area matching, and impedance "
        "matching across waveguide families."
    ),
    "tags": ["taper", "size converter", "FDTD", "SOI", "adiabatic", "gdstk"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "wg_width_in":       {"default": 0.4,   "unit": "um", "label": "Input waveguide width"},
        "wg_width_out":      {"default": 1.0,   "unit": "um", "label": "Output waveguide width"},
        "wg_height":         {"default": 0.22,  "unit": "um", "label": "Waveguide height (Si layer)"},
        "taper_length":      {"default": 10.0,  "unit": "um", "label": "Taper length"},
        "taper_profile":     {"default": "linear", "unit": "", "label": "Profile: 'linear' or 'euler'"},
        "wavelength_center": {"default": 1.55,  "unit": "um", "label": "Center wavelength"},
        "wavelength_span":   {"default": 0.1,   "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 51,    "unit": "",   "label": "Number of frequency points"},
        "core_n":            {"default": 3.48,  "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":            {"default": 1.44,  "unit": "",   "label": "Cladding refractive index (SiO2)"},
    },
    "monitors": [
        {"name": "mode_input", "type": "ModeMonitor", "purpose": "Input port mode amplitude (normalization)"},
        {"name": "mode_output", "type": "ModeMonitor", "purpose": "Output port mode amplitude — taper transmission"},
        {"name": "field_xy", "type": "FieldMonitor", "purpose": "Field at waveguide plane to inspect adiabaticity"},
    ],
    "suggested_analyses": [
        "Mode transmission |S21|^2 vs wavelength — adiabaticity bandwidth",
        "Sweep taper_length to find shortest adiabatic length (transmission > 99%)",
        "Compare linear vs euler profiles for the same length",
        "Inspect field_xy for mode-shape evolution along taper",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/notebooks/WaveguideSizeConverter.html",
    ],
    "notes": (
        "Linear profile uses a single RobustPath segment with constant-rate width change. "
        "Euler profile uses a Bezier-equivalent slow-start/slow-end width function "
        "approximated with offset interpolation, which is gentler at the ends and "
        "typically reaches adiabaticity in shorter length. Source on input side, "
        "monitor on output side; both extend into PML."
    ),
}


def _default_parameters() -> dict[str, object]:
    return {
        name: parameter["default"]
        for name, parameter in TEMPLATE["parameters"].items()
    }


def build(**params):
    """Build the Tidy3D object described by this template."""
    values = _default_parameters()
    unexpected = sorted(set(params) - set(values))
    if unexpected:
        raise ValueError(f"Unknown template parameter(s): {', '.join(unexpected)}")
    values.update(params)
    return _build(**values)


def _build(
    *,
    wg_width_in,
    wg_width_out,
    wg_height,
    taper_length,
    taper_profile,
    wavelength_center,
    wavelength_span,
    num_freqs,
    core_n,
    clad_n,
):
    import numpy as np
    import gdstk
    import tidy3d as td

    si = td.Medium(permittivity=core_n**2)
    sio2 = td.Medium(permittivity=clad_n**2)

    freq_center = td.C_0 / wavelength_center
    wavelength_start = wavelength_center - wavelength_span / 2
    wavelength_stop = wavelength_center + wavelength_span / 2
    freq_start = td.C_0 / wavelength_stop
    freq_stop = td.C_0 / wavelength_start
    fwidth = 0.5 * (freq_stop - freq_start)
    freqs = np.linspace(freq_start, freq_stop, num_freqs)

    z0 = 0
    wg_extend = 5.0
    # The I/O waveguides run this far past the domain faces, through the PML,
    # so the guided mode leaves the domain without meeting a waveguide end.
    pml_overlap = 2.0

    cell = gdstk.Cell("taper")
    path = gdstk.RobustPath((-taper_length / 2, 0), wg_width_in, layer=1, datatype=0)
    if taper_profile == "linear":
        path.segment((taper_length / 2, 0), width=wg_width_out)
    else:
        # Euler-like smooth width profile: cubic Hermite slow-start/slow-end
        path.segment(
            (taper_length / 2, 0),
            width=lambda u: wg_width_in + (wg_width_out - wg_width_in) * (3 * u**2 - 2 * u**3),
        )
    cell.add(path)
    polys = cell.get_polygons()
    taper_geo = td.PolySlab(
        vertices=polys[0].points,
        axis=2,
        slab_bounds=(z0 - wg_height / 2, z0 + wg_height / 2),
    )
    taper = td.Structure(geometry=taper_geo, medium=si)

    in_wg = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(-taper_length / 2 - wg_extend - pml_overlap, -wg_width_in / 2, z0 - wg_height / 2),
            rmax=(-taper_length / 2,             wg_width_in / 2,  z0 + wg_height / 2),
        ),
        medium=si,
    )
    out_wg = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(taper_length / 2,             -wg_width_out / 2, z0 - wg_height / 2),
            rmax=(taper_length / 2 + wg_extend + pml_overlap,  wg_width_out / 2, z0 + wg_height / 2),
        ),
        medium=si,
    )

    structures = [in_wg, taper, out_wg]

    sim_length = taper_length + 2 * wg_extend
    sim_width = max(wg_width_in, wg_width_out) + 4.0
    sim_height = 2.0
    sim_size = (sim_length, sim_width, sim_height)

    mode_spec = td.ModeSpec(num_modes=1)

    x_src = -taper_length / 2 - wg_extend * 0.5
    mode_source = td.ModeSource(
        center=(x_src, 0, z0),
        size=(0, 6 * max(wg_width_in, wg_width_out), 6 * wg_height),
        source_time=td.GaussianPulse(freq0=freq_center, fwidth=fwidth),
        direction="+",
        mode_spec=mode_spec,
        mode_index=0,
    )

    mode_input = td.ModeMonitor(
        center=(x_src + 0.5, 0, z0),
        size=(0, 6 * max(wg_width_in, wg_width_out), 6 * wg_height),
        freqs=freqs,
        mode_spec=mode_spec,
        name="mode_input",
    )
    mode_output = td.ModeMonitor(
        center=(taper_length / 2 + wg_extend * 0.5, 0, z0),
        size=(0, 6 * max(wg_width_in, wg_width_out), 6 * wg_height),
        freqs=freqs,
        mode_spec=mode_spec,
        name="mode_output",
    )

    field_xy = td.FieldMonitor(
        center=(0, 0, z0),
        size=(td.inf, td.inf, 0),
        freqs=[freq_center],
        name="field_xy",
    )

    sim = td.Simulation(
        size=sim_size,
        center=(0, 0, z0),
        structures=structures,
        sources=[mode_source],
        monitors=[mode_input, mode_output, field_xy],
        run_time=td.RunTimeSpec(quality_factor=1),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        medium=sio2,
    )

    return sim
