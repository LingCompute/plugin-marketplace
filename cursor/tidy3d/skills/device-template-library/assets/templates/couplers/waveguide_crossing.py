from __future__ import annotations


TEMPLATE = {
    "id": "waveguide_crossing",
    "name": "Waveguide Crossing (FDTD)",
    "category": "couplers",
    "sim_type": "FDTD",
    "description": (
        "Low-loss waveguide crossing using cosine-shaped tapers that expand "
        "the mode at the intersection to minimize diffraction loss and crosstalk. "
        "Four-port 90-degree crossing. Propagation along X, height in Z."
    ),
    "tags": ["crossing", "waveguide", "FDTD", "SOI", "low-loss", "cosine taper", "intersection"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "wg_width":          {"default": 0.5,   "unit": "um", "label": "Waveguide width"},
        "wg_height":         {"default": 0.22,  "unit": "um", "label": "Waveguide height (Si layer)"},
        "taper_width":       {"default": 1.1,   "unit": "um", "label": "Taper width at center"},
        "taper_length":      {"default": 5.0,   "unit": "um", "label": "Taper length"},
        "wavelength_center": {"default": 1.55,  "unit": "um", "label": "Center wavelength"},
        "wavelength_span":   {"default": 0.1,   "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 51,    "unit": "",   "label": "Number of frequency points"},
        "core_n":            {"default": 3.47,  "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":            {"default": 1.45,  "unit": "",   "label": "Cladding refractive index (SiO2)"},
    },
    "monitors": [
        {"name": "mode_through", "type": "ModeMonitor", "purpose": "Through-port transmission"},
        {"name": "mode_cross", "type": "ModeMonitor", "purpose": "Cross-port (90 deg) crosstalk"},
        {"name": "field_xy", "type": "FieldMonitor", "purpose": "Field at waveguide plane"},
    ],
    "suggested_analyses": [
        "Through-port insertion loss vs wavelength — target < 0.2 dB",
        "Crosstalk vs wavelength — target < -30 dB",
        "Field profile at crossing center — visualize taper expansion",
        "Parametric sweep of taper_length and taper_width for optimal IL/CT",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/v2.11.0.dev1/notebooks/WaveguideCrossing.html",
    ],
    "notes": (
        "Cosine taper profile: w(x) = w_m * cos(a*x + b) with a, b solved from boundary "
        "conditions w(0) = taper_width/2, w(taper_length) = wg_width/2. Four tapers in "
        "+/-X and +/-Y directions meet at a square junction. Waveguide arms extend "
        "beyond PML."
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
    taper_width,
    taper_length,
    wavelength_center,
    wavelength_span,
    num_freqs,
    core_n,
    clad_n,
):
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
    arm_length = 2.0

    w_in_half = taper_width / 2
    w_out_half = wg_width / 2
    n_pts = 80
    t_arr = np.linspace(0, 1, n_pts)
    w_profile = w_out_half + (w_in_half - w_out_half) * 0.5 * (1 + np.cos(np.pi * t_arr))
    x_pts = t_arr * taper_length

    def make_taper_polyslab(direction):
        if direction == '+x':
            top = [(x_pts[i], w_profile[i]) for i in range(n_pts)]
            bot = [(x_pts[i], -w_profile[i]) for i in range(n_pts - 1, -1, -1)]
        elif direction == '-x':
            top = [(-x_pts[i], w_profile[i]) for i in range(n_pts)]
            bot = [(-x_pts[i], -w_profile[i]) for i in range(n_pts - 1, -1, -1)]
        elif direction == '+y':
            top = [(w_profile[i], x_pts[i]) for i in range(n_pts)]
            bot = [(-w_profile[i], x_pts[i]) for i in range(n_pts - 1, -1, -1)]
        elif direction == '-y':
            top = [(w_profile[i], -x_pts[i]) for i in range(n_pts)]
            bot = [(-w_profile[i], -x_pts[i]) for i in range(n_pts - 1, -1, -1)]
        verts = np.array(top + bot)
        return td.PolySlab(
            vertices=verts,
            slab_bounds=(z0 - wg_height / 2, z0 + wg_height / 2),
            axis=2,
        )

    structures = []
    for d in ['+x', '-x', '+y', '-y']:
        structures.append(td.Structure(geometry=make_taper_polyslab(d), medium=si))

    junction = td.Structure(
        geometry=td.Box(
            center=(0, 0, z0),
            size=(taper_width, taper_width, wg_height),
        ),
        medium=si,
    )
    structures.append(junction)

    total_half_x = taper_length + arm_length
    wg_px = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(taper_length, -wg_width / 2, z0 - wg_height / 2),
            rmax=(total_half_x + wg_extend, wg_width / 2, z0 + wg_height / 2),
        ),
        medium=si,
    )
    wg_nx = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(-total_half_x - wg_extend, -wg_width / 2, z0 - wg_height / 2),
            rmax=(-taper_length, wg_width / 2, z0 + wg_height / 2),
        ),
        medium=si,
    )
    wg_py = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(-wg_width / 2, taper_length, z0 - wg_height / 2),
            rmax=(wg_width / 2, total_half_x + wg_extend, z0 + wg_height / 2),
        ),
        medium=si,
    )
    wg_ny = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(-wg_width / 2, -total_half_x - wg_extend, z0 - wg_height / 2),
            rmax=(wg_width / 2, -taper_length, z0 + wg_height / 2),
        ),
        medium=si,
    )
    structures.extend([wg_px, wg_nx, wg_py, wg_ny])

    Lx = 2 * total_half_x
    Ly = 2 * total_half_x
    Lz = wg_height + 2 * wavelength_center

    mode_spec = td.ModeSpec(num_modes=1)
    x_src = -total_half_x + arm_length / 2
    mode_source = td.ModeSource(
        center=(x_src, 0, z0),
        size=(0, 4 * wg_width, 6 * wg_height),
        source_time=td.GaussianPulse(freq0=freq_center, fwidth=fwidth),
        direction="+",
        mode_spec=mode_spec,
        mode_index=0,
    )

    x_mon = total_half_x - arm_length / 2
    mode_through = td.ModeMonitor(
        center=(x_mon, 0, z0),
        size=(0, 4 * wg_width, 6 * wg_height),
        freqs=freqs,
        mode_spec=mode_spec,
        name="mode_through",
    )

    y_mon = total_half_x - arm_length / 2
    mode_cross = td.ModeMonitor(
        center=(0, y_mon, z0),
        size=(4 * wg_width, 0, 6 * wg_height),
        freqs=freqs,
        mode_spec=mode_spec,
        name="mode_cross",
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
        monitors=[mode_through, mode_cross, field_xy],
        run_time=td.RunTimeSpec(quality_factor=1),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        medium=sio2,
    )

    return sim
