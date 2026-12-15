from __future__ import annotations


TEMPLATE = {
    "id": "euler_bend",
    "name": "Euler Waveguide Bend (FDTD)",
    "category": "waveguides",
    "sim_type": "FDTD",
    "description": (
        "90-degree Euler waveguide bend on SOI: curvature ramps linearly from zero to "
        "1/bend_radius at the 45-degree midpoint and back to zero, so the straight arms "
        "join with no curvature discontinuity. Input along +X at y=0, output along +Y at "
        "the Euler end point. Propagation along X at input, height in Z."
    ),
    "tags": ["bend", "euler", "clothoid", "FDTD", "SOI", "90-degree", "gdstk"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "wg_width":          {"default": 0.5,   "unit": "um", "label": "Waveguide width"},
        "wg_height":         {"default": 0.22,  "unit": "um", "label": "Waveguide height (Si layer)"},
        "bend_radius":       {"default": 5.0,   "unit": "um", "label": "Minimum bend radius (at the 45-degree midpoint)"},
        "wavelength_center": {"default": 1.55,  "unit": "um", "label": "Center wavelength"},
        "wavelength_span":   {"default": 0.1,   "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 51,    "unit": "",   "label": "Number of frequency points"},
        "core_n":            {"default": 3.47,  "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":            {"default": 1.45,  "unit": "",   "label": "Cladding refractive index (SiO2)"},
    },
    "monitors": [
        {"name": "mode_output", "type": "ModeMonitor", "purpose": "Output transmission mode"},
        {"name": "field_xy", "type": "FieldMonitor", "purpose": "Field at waveguide plane"},
    ],
    "suggested_analyses": [
        "Transmission vs wavelength — quantify bend loss",
        "Bend loss vs bend_radius — find minimum radius for target loss",
        "Field profile at bend — check for mode leakage and radiation",
        "Higher-order mode excitation at output — check mode purity",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/v2.11.0.dev1/notebooks/EulerWaveguideBend.html",
    ],
    "notes": (
        "Input arm along +X at y=0, 90-degree Euler (clothoid) bend, output arm along +Y "
        "at the Euler end point (about 1.9 x bend_radius from the origin, larger than a "
        "circular bend's footprint). bend_radius is the minimum radius, reached only at "
        "the midpoint; total curved path length is pi x bend_radius. Both arms extend "
        "beyond PML. For low loss at 1550 nm on SOI, bend_radius >= 3 um is typically "
        "sufficient, and the Euler profile removes the straight-to-arc junction loss."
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
    bend_radius,
    wavelength_center,
    wavelength_span,
    num_freqs,
    core_n,
    clad_n,
):
    if isinstance(num_freqs, bool) or not isinstance(num_freqs, int) or num_freqs < 1:
        raise ValueError("num_freqs must be a positive integer.")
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

    z0 = wg_height / 2
    wg_extend = 10.0
    arm_length = 1.0
    buffer = 1.0

    # Euler (clothoid) centerline: curvature ramps linearly 0 -> 1/bend_radius over the first
    # 45 degrees and back to 0 over the second, so bend_radius is the *minimum* radius and both
    # straight arms join the curve with zero curvature. Each half has path length
    # (pi/2) * bend_radius; the tangent angle integrates to exactly 90 degrees.
    half_length = np.pi * bend_radius / 2
    s_path = np.linspace(0.0, 2 * half_length, 801)
    curvature = np.where(s_path <= half_length, s_path, 2 * half_length - s_path) / (
        bend_radius * half_length
    )
    ds = np.diff(s_path)
    theta = np.concatenate(([0.0], np.cumsum((curvature[1:] + curvature[:-1]) / 2 * ds)))
    x_line = np.concatenate(([0.0], np.cumsum((np.cos(theta[1:]) + np.cos(theta[:-1])) / 2 * ds)))
    y_line = np.concatenate(([0.0], np.cumsum((np.sin(theta[1:]) + np.sin(theta[:-1])) / 2 * ds)))
    x_end = float(x_line[-1])
    y_end = float(y_line[-1])

    centerline = [(-arm_length - wg_extend, 0.0)]
    centerline += [(float(px), float(py)) for px, py in zip(x_line, y_line)]
    centerline += [(x_end, y_end + arm_length + wg_extend)]

    full_cell = gdstk.Cell("full_bend")
    full_cell.add(gdstk.FlexPath(centerline, wg_width, layer=1, datatype=0))

    bend_geo = td.PolySlab.from_gds(
        full_cell, gds_layer=1, axis=2,
        slab_bounds=(z0 - wg_height / 2, z0 + wg_height / 2),
    )
    bend_struct = td.Structure(
        geometry=td.GeometryGroup(geometries=bend_geo),
        medium=si,
    )

    x_min = -arm_length - buffer
    x_max = x_end + arm_length + buffer
    # Measure the buffer from the input arm's edge, not its centreline: Tidy3D warns
    # when a structure ends less than half a wavelength from a PML.
    y_min = -buffer - wg_width / 2
    y_max = y_end + arm_length + buffer
    Lx = x_max - x_min
    Ly = y_max - y_min
    Lz = wg_height + 2 * wavelength_center
    sim_cx = (x_min + x_max) / 2
    sim_cy = (y_min + y_max) / 2

    mode_spec = td.ModeSpec(num_modes=1)
    # The monitors need more than the injected mode: `suggested_analyses` asks for
    # higher-order excitation / mode purity, and mode_index > 0 only exists in the
    # recorded data if the monitor solved for it. The source still injects mode 0.
    monitor_mode_spec = td.ModeSpec(num_modes=2)
    mode_source = td.ModeSource(
        center=(-arm_length / 2, 0, z0),
        size=(0, 4 * wg_width, 6 * wg_height),
        source_time=td.GaussianPulse(freq0=freq_center, fwidth=fwidth),
        direction="+",
        mode_spec=mode_spec,
        mode_index=0,
    )

    mode_output = td.ModeMonitor(
        center=(x_end, y_end + arm_length / 2, z0),
        size=(4 * wg_width, 0, 6 * wg_height),
        freqs=freqs,
        mode_spec=monitor_mode_spec,
        name="mode_output",
    )

    field_xy = td.FieldMonitor(
        center=(sim_cx, sim_cy, z0),
        size=(td.inf, td.inf, 0),
        freqs=[freq_center],
        name="field_xy",
    )

    sim = td.Simulation(
        center=(sim_cx, sim_cy, z0),
        size=(Lx, Ly, Lz),
        structures=[bend_struct],
        sources=[mode_source],
        monitors=[mode_output, field_xy],
        run_time=td.RunTimeSpec(quality_factor=1),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        medium=sio2,
    )

    return sim
