from __future__ import annotations


TEMPLATE = {
    "id": "add_drop_ring",
    "name": "Add-Drop Ring Resonator (FDTD)",
    "category": "resonators",
    "sim_type": "FDTD",
    "description": (
        "Add-drop ring resonator: a ring coupled to two bus waveguides (input/through "
        "on top, add/drop on bottom). The through-port shows resonance dips while "
        "the drop-port shows resonance peaks. Uses boolean Cylinder geometry for the "
        "ring. Propagation along X, height in Z."
    ),
    "tags": ["ring", "resonator", "add-drop", "FDTD", "SOI", "filter", "WDM", "4-port"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "ring_radius":       {"default": 5.0,   "unit": "um", "label": "Ring radius (center of waveguide)"},
        "wg_width":          {"default": 0.43,  "unit": "um", "label": "Waveguide width"},
        "wg_height":         {"default": 0.22,  "unit": "um", "label": "Waveguide height (Si layer)"},
        "gap":               {"default": 0.1,   "unit": "um", "label": "Coupling gap (edge-to-edge)"},
        "wavelength_center": {"default": 1.55,  "unit": "um", "label": "Center wavelength"},
        "wavelength_span":   {"default": 0.1,   "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 201,   "unit": "",   "label": "Number of frequency points"},
        "core_n":            {"default": 3.47,  "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":            {"default": 1.45,  "unit": "",   "label": "Cladding refractive index (SiO2)"},
    },
    "monitors": [
        {"name": "mode_through", "type": "ModeMonitor", "purpose": "Through-port mode decomposition"},
        {"name": "mode_drop", "type": "ModeMonitor", "purpose": "Drop-port mode decomposition"},
        {"name": "field_xy", "type": "FieldMonitor", "purpose": "Field at ring plane"},
    ],
    "suggested_analyses": [
        "Through-port and drop-port transmission vs wavelength — identify resonances, FSR",
        "Extinction ratio at resonance — depth of through-port dips",
        "Q-factor from resonance linewidth (FWHM) at drop-port peaks",
        "Field profile at resonance vs off-resonance — visualize coupling and buildup",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/v2.11.0.dev1/notebooks/RingResonator.html",
    ],
    "notes": (
        "Ring center at origin. Top bus at +y (input/through), bottom bus at -y (add/drop). "
        "Source on top bus input (-x, +y). Through-port at (+x, +y), drop-port at (-x, -y). "
        "Uses boolean Cylinder (outer - inner) for the ring. "
        "Run time >= 5 ps for high-Q resonances. Use 201+ frequency points."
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
    ring_radius,
    wg_width,
    wg_height,
    gap,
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

    def straight_waveguide(x0, y0, z0, x1, y1, wg_w, wg_t, medium):
        cell = gdstk.Cell("swg_" + str(abs(hash((x0, y0, x1, y1)))))
        path = gdstk.RobustPath((x0, y0), wg_w, layer=1, datatype=0)
        path.segment((x1, y1))
        cell.add(path)
        geo = td.PolySlab.from_gds(
            cell, gds_layer=1, axis=2,
            slab_bounds=(z0 - wg_t / 2, z0 + wg_t / 2),
        )
        return td.Structure(geometry=geo[0], medium=medium)

    freq_center = td.C_0 / wavelength_center
    wavelength_start = wavelength_center - wavelength_span / 2
    wavelength_stop = wavelength_center + wavelength_span / 2
    freq_start = td.C_0 / wavelength_stop
    freq_stop = td.C_0 / wavelength_start
    fwidth = 0.5 * (freq_stop - freq_start)
    freqs = np.linspace(freq_start, freq_stop, num_freqs)

    z0 = wg_height / 2
    buffer = 0.7 * wavelength_center

    bus_y_top = ring_radius + wg_width / 2 + gap + wg_width / 2
    bus_y_bot = -bus_y_top

    outer_cyl = td.Cylinder(
        center=(0, 0, z0),
        radius=ring_radius + wg_width / 2,
        length=wg_height,
        axis=2,
    )
    inner_cyl = td.Cylinder(
        center=(0, 0, z0),
        radius=ring_radius - wg_width / 2,
        length=wg_height,
        axis=2,
    )
    ring = td.Structure(
        geometry=outer_cyl - inner_cyl,
        medium=si,
    )

    bus_extent = ring_radius + buffer + 2.0
    bus_top = straight_waveguide(
        x0=-bus_extent, y0=bus_y_top, z0=z0,
        x1=bus_extent, y1=bus_y_top,
        wg_w=wg_width, wg_t=wg_height, medium=si,
    )
    bus_bot = straight_waveguide(
        x0=-bus_extent, y0=bus_y_bot, z0=z0,
        x1=bus_extent, y1=bus_y_bot,
        wg_w=wg_width, wg_t=wg_height, medium=si,
    )

    l_x = 2 * ring_radius + wg_width + 2 * buffer
    l_y = 2 * bus_y_top + wg_width + 2 * buffer
    l_z = wg_height + 2 * buffer

    mode_spec = td.ModeSpec(num_modes=1)

    mode_source = td.ModeSource(
        center=(-ring_radius, bus_y_top, z0),
        size=(0, 4 * wg_width, 6 * wg_height),
        source_time=td.GaussianPulse(freq0=freq_center, fwidth=fwidth),
        direction="+",
        mode_spec=mode_spec,
        mode_index=0,
        num_freqs=7,
    )

    mode_through = td.ModeMonitor(
        center=(ring_radius, bus_y_top, z0),
        size=(0, 4 * wg_width, 6 * wg_height),
        freqs=freqs,
        mode_spec=mode_spec,
        name="mode_through",
    )

    mode_drop = td.ModeMonitor(
        center=(-ring_radius, bus_y_bot, z0),
        size=(0, 4 * wg_width, 6 * wg_height),
        freqs=freqs,
        mode_spec=mode_spec,
        name="mode_drop",
    )

    field_xy = td.FieldMonitor(
        center=(0, 0, z0),
        size=(td.inf, td.inf, 0),
        freqs=[freq_center],
        name="field_xy",
    )

    sim = td.Simulation(
        center=(0, 0, z0),
        size=(l_x, l_y, l_z),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=15, wavelength=wavelength_center),
        structures=[ring, bus_top, bus_bot],
        sources=[mode_source],
        monitors=[mode_through, mode_drop, field_xy],
        run_time=td.RunTimeSpec(quality_factor=200),
        boundary_spec=td.BoundarySpec(
            x=td.Boundary(plus=td.Absorber(num_layers=60), minus=td.Absorber(num_layers=60)),
            y=td.Boundary.absorber(),
            z=td.Boundary.absorber(),
        ),
        medium=sio2,
        symmetry=(0, 0, 1),
    )

    return sim
