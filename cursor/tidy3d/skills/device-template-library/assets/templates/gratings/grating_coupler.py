from __future__ import annotations


TEMPLATE = {
    "id": "grating_coupler",
    "name": "Grating Coupler (FDTD)",
    "category": "gratings",
    "sim_type": "FDTD",
    "description": (
        "Uniform grating coupler on SOI for fiber-to-chip vertical coupling. "
        "Periodic partially-etched teeth on a silicon slab couple light from an "
        "angled fiber into the waveguide. The slab and teeth are infinite in Y; "
        "sim_y_span controls the finite simulated and monitored Y span. Includes BOX and substrate layers. "
        "Propagation along X, height in Z."
    ),
    "tags": ["grating", "coupler", "FDTD", "SOI", "fiber", "vertical coupling", "GC"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "sim_y_span":        {"default": 14.0,  "unit": "um", "label": "Simulation Y span"},
        "wg_height":         {"default": 0.22,  "unit": "um", "label": "Si layer thickness"},
        "etch_depth":        {"default": 0.07,  "unit": "um", "label": "Grating etch depth"},
        "num_periods":       {"default": 25,    "unit": "",   "label": "Number of grating periods"},
        "period":            {"default": 0.63,  "unit": "um", "label": "Grating period"},
        "fill_factor":       {"default": 0.5,   "unit": "",   "label": "Fill factor (tooth/period)"},
        "fiber_angle":       {"default": 10.0,  "unit": "deg", "label": "Fiber angle from vertical"},
        "box_thick":         {"default": 2.0,   "unit": "um", "label": "Buried oxide thickness"},
        "wavelength_center": {"default": 1.55,  "unit": "um", "label": "Center wavelength"},
        "wavelength_span":   {"default": 0.1,   "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 51,    "unit": "",   "label": "Number of frequency points"},
        "core_n":            {"default": 3.47,  "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":            {"default": 1.45,  "unit": "",   "label": "Cladding/BOX refractive index (SiO2)"},
    },
    "monitors": [
        {"name": "mode_wg", "type": "ModeMonitor", "purpose": "Waveguide output mode coupling efficiency"},
        {"name": "field_xz", "type": "FieldMonitor", "purpose": "Field cross-section through grating"},
        {"name": "flux_reflect", "type": "FluxMonitor", "purpose": "Back-reflection from grating"},
    ],
    "suggested_analyses": [
        "Coupling efficiency vs wavelength — mode_wg transmission",
        "1-dB bandwidth of the grating coupler",
        "Field profile (field_xz) — visualize diffraction and coupling",
        "Back-reflection — flux_reflect / input power",
        "Optimize period, fill_factor, etch_depth for peak coupling",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/v2.11.0.dev1/notebooks/FocusedApodGC.html",
    ],
    "notes": (
        "Full 3D FDTD: the default domain is about 24.75 x 14 x 7.2 um with PML on all "
        "sides, so runs are not cheap. The slab and grating teeth are infinite in Y - "
        "sim_y_span sets the simulation and mode-monitor Y span, not a finite "
        "tooth width. The GaussianBeam source represents the fiber mode incident at "
        "fiber_angle from vertical. Grating teeth are partially etched "
        "(etch_depth < wg_height). Output waveguide extends beyond PML in -X. Substrate "
        "extends well into PML in -Z. Reduce sim_y_span for a cheaper approximation."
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
    sim_y_span,
    wg_height,
    etch_depth,
    num_periods,
    period,
    fill_factor,
    fiber_angle,
    box_thick,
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

    grating_length = num_periods * period
    tooth_width = fill_factor * period
    wg_out_length = 5.0
    wg_extend = 10.0
    buffer_x = 2.0
    buffer_z_top = 3.0
    sub_thick = 2.0

    Lx = grating_length + wg_out_length + 2 * buffer_x
    Lz = wg_height + box_thick + sub_thick + buffer_z_top
    z_si = 0.0
    z_bot_si = z_si - wg_height / 2
    z_top_si = z_si + wg_height / 2
    z_box_bot = z_bot_si - box_thick
    z_sub_bot = z_box_bot - sub_thick

    # Domain spans [-(wg_out_length + buffer_x), grating_length + buffer_x] in X, so the last
    # grating etch (at x = grating_length) sits fully inside with buffer_x of clearance.
    sim_center_x = (grating_length - wg_out_length) / 2
    sim_center_z = (z_top_si + z_sub_bot) / 2 + buffer_z_top / 2

    structures = []

    si_slab = td.Structure(
        geometry=td.Box(
            center=(grating_length / 2, 0, z_si),
            size=(grating_length + wg_out_length + 2 * wg_extend, td.inf, wg_height),
        ),
        medium=si,
    )
    structures.append(si_slab)

    for i_p in range(num_periods):
        x_tooth_center = i_p * period + tooth_width / 2
        etch_width = period - tooth_width
        etch_box = td.Structure(
            geometry=td.Box(
                center=(x_tooth_center + period / 2, 0, z_top_si - etch_depth / 2),
                size=(etch_width, td.inf, etch_depth),
            ),
            medium=sio2,
        )
        structures.append(etch_box)

    box_layer = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(-50, -td.inf, z_box_bot),
            rmax=(50, td.inf, z_bot_si),
        ),
        medium=sio2,
    )
    structures.append(box_layer)

    substrate = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(-50, -td.inf, z_sub_bot - 10),
            rmax=(50, td.inf, z_box_bot),
        ),
        medium=td.Medium(permittivity=core_n**2),
    )
    structures.append(substrate)

    src_x = grating_length / 2
    src_z = z_top_si + buffer_z_top * 0.6
    theta_rad = fiber_angle * np.pi / 180.0
    spot_size = 10.4

    ly_sim = sim_y_span

    gaussian_source = td.GaussianBeam(
        center=(src_x, 0, src_z),
        size=(spot_size * 1.5, spot_size * 1.5, 0),
        source_time=td.GaussianPulse(freq0=freq_center, fwidth=fwidth),
        direction="-",
        angle_theta=theta_rad,
        # With direction "-", angle_phi=0 tilts the beam toward -x, the output waveguide. The
        # default period matches this tilt: period = wavelength / (n_eff - n_clad * sin(theta)).
        angle_phi=0,
        pol_angle=np.pi / 2,
        waist_radius=spot_size / 2,
        waist_distance=0,
        num_freqs=7,
    )

    mode_spec = td.ModeSpec(num_modes=1)
    mode_wg = td.ModeMonitor(
        center=(-wg_out_length / 2 - buffer_x / 2, 0, z_si),
        size=(0, ly_sim, 6 * wg_height),
        freqs=freqs,
        mode_spec=mode_spec,
        name="mode_wg",
    )

    field_xz = td.FieldMonitor(
        center=(sim_center_x, 0, sim_center_z),
        size=(td.inf, 0, td.inf),
        freqs=[freq_center],
        name="field_xz",
    )

    flux_reflect = td.FluxMonitor(
        center=(src_x, 0, src_z + 0.5),
        size=(grating_length, ly_sim, 0),
        freqs=freqs,
        name="flux_reflect",
    )

    sim = td.Simulation(
        center=(sim_center_x, 0, sim_center_z),
        size=(Lx, ly_sim, Lz),
        structures=structures,
        sources=[gaussian_source],
        monitors=[mode_wg, field_xz, flux_reflect],
        run_time=td.RunTimeSpec(quality_factor=1),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        medium=sio2,
    )

    return sim
