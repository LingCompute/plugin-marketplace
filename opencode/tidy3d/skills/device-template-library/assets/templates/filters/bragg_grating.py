from __future__ import annotations


TEMPLATE = {
    "id": "bragg_grating",
    "name": "Waveguide Bragg Grating (FDTD)",
    "category": "filters",
    "sim_type": "FDTD",
    "description": (
        "Waveguide Bragg grating on SOI: a straight waveguide with periodic sidewall "
        "corrugations that create a distributed Bragg reflector. Produces a stop-band "
        "around the Bragg wavelength. Includes both through and reflection monitors. "
        "Propagation along X, height in Z."
    ),
    "tags": ["bragg", "grating", "filter", "FDTD", "SOI", "reflection", "corrugation", "stop-band"],
    "platform": "SOI",
    "wavelength_range": [1.48, 1.58],
    "parameters": {
        "wg_width":            {"default": 0.5,    "unit": "um", "label": "Waveguide width"},
        "wg_height":           {"default": 0.22,   "unit": "um", "label": "Waveguide height (Si layer)"},
        "corrugation_width":   {"default": 0.05,   "unit": "um", "label": "Corrugation width (per side)"},
        "period":              {"default": 0.324,  "unit": "um", "label": "Grating period"},
        "num_periods":         {"default": 100,    "unit": "",   "label": "Number of grating periods"},
        "wavelength_center":   {"default": 1.532,  "unit": "um", "label": "Center wavelength (Bragg)"},
        "wavelength_span":     {"default": 0.1,    "unit": "um", "label": "Wavelength span"},
        "num_freqs":           {"default": 201,    "unit": "",   "label": "Number of frequency points"},
        "core_n":              {"default": 3.47,   "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":              {"default": 1.45,   "unit": "",   "label": "Cladding refractive index (SiO2)"},
    },
    "monitors": [
        {"name": "mode_through", "type": "ModeMonitor", "purpose": "Transmission past grating"},
        {"name": "mode_reflect", "type": "ModeMonitor", "purpose": "Reflection from grating"},
        {"name": "field_xy", "type": "FieldMonitor", "purpose": "Field at waveguide plane"},
    ],
    "suggested_analyses": [
        "Transmission and reflection spectra — identify stop-band center and width",
        "Stop-band extinction ratio (dB)",
        "Bragg wavelength vs period — verify lambda_B = 2 * n_eff * period",
        "Field profile inside grating — standing wave pattern at Bragg condition",
        "Parametric sweep of num_periods — deeper stop-band with more periods",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/v2.11.0.dev1/notebooks/BraggGratings.html",
    ],
    "notes": (
        "Corrugations are placed on both sides of the waveguide (symmetric). Each "
        "corrugation tooth is a td.Box of width corrugation_width and length "
        "period * fill_factor (fixed 50%). Waveguide extends beyond PML in X. "
        "Run time 5 ps for Bragg grating with many periods. "
        "201+ frequency points to resolve sharp spectral features."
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
    wg_width,
    wg_height,
    corrugation_width,
    period,
    num_periods,
    wavelength_center,
    wavelength_span,
    num_freqs,
    core_n,
    clad_n,
):
    if isinstance(num_periods, bool) or not isinstance(num_periods, int) or num_periods < 1:
        raise ValueError("num_periods must be a positive integer.")
    if isinstance(num_freqs, bool) or not isinstance(num_freqs, int) or num_freqs < 1:
        raise ValueError("num_freqs must be a positive integer.")
    import numpy as np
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

    z0 = wg_height / 2
    wg_extend = 10.0
    fill = 0.5
    grating_length = num_periods * period
    tooth_length = fill * period
    margin = 1.0

    wg_total = grating_length + 2 * margin
    waveguide = td.Structure(
        geometry=td.Box(
            center=(0, 0, z0),
            size=(wg_total + 2 * wg_extend, wg_width, wg_height),
        ),
        medium=si,
    )

    structures = [waveguide]

    x_start = -grating_length / 2
    for i_p in range(num_periods):
        x_c = x_start + i_p * period + tooth_length / 2

        tooth_top = td.Structure(
            geometry=td.Box(
                center=(x_c, wg_width / 2 + corrugation_width / 2, z0),
                size=(tooth_length, corrugation_width, wg_height),
            ),
            medium=si,
        )
        tooth_bot = td.Structure(
            geometry=td.Box(
                center=(x_c, -wg_width / 2 - corrugation_width / 2, z0),
                size=(tooth_length, corrugation_width, wg_height),
            ),
            medium=si,
        )
        structures.append(tooth_top)
        structures.append(tooth_bot)

    padding_y = 1.0
    Lx = wg_total
    Ly = wg_width + 2 * corrugation_width + 2 * padding_y
    Lz = wg_height + 2 * wavelength_center

    mode_spec = td.ModeSpec(num_modes=1)
    x_src = -grating_length / 2 - margin / 2

    mode_source = td.ModeSource(
        center=(x_src, 0, z0),
        size=(0, 4 * (wg_width + 2 * corrugation_width), 6 * wg_height),
        source_time=td.GaussianPulse(freq0=freq_center, fwidth=fwidth),
        direction="+",
        mode_spec=mode_spec,
        mode_index=0,
    )

    x_through = grating_length / 2 + margin / 2
    mode_through = td.ModeMonitor(
        center=(x_through, 0, z0),
        size=(0, 4 * (wg_width + 2 * corrugation_width), 6 * wg_height),
        freqs=freqs,
        mode_spec=mode_spec,
        name="mode_through",
    )

    x_reflect = x_src - 0.3
    mode_reflect = td.ModeMonitor(
        center=(x_reflect, 0, z0),
        size=(0, 4 * (wg_width + 2 * corrugation_width), 6 * wg_height),
        freqs=freqs,
        mode_spec=mode_spec,
        name="mode_reflect",
    )

    field_xy = td.FieldMonitor(
        center=(0, 0, z0),
        size=(td.inf, td.inf, 0),
        freqs=[freq_center],
        name="field_xy",
    )

    sim = td.Simulation(
        center=(0, 0, z0),
        size=(Lx, Ly, Lz),
        structures=structures,
        sources=[mode_source],
        monitors=[mode_through, mode_reflect, field_xy],
        run_time=td.RunTimeSpec(quality_factor=10),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        medium=sio2,
    )

    return sim
