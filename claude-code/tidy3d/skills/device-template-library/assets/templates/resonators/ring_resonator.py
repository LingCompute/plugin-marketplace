from __future__ import annotations


TEMPLATE = {
    "id": "ring_resonator",
    "name": "Ring Resonator (FDTD)",
    "category": "resonators",
    "sim_type": "FDTD",
    "description": (
        "All-pass ring resonator: a ring coupled to a straight bus waveguide, built "
        "using the gdstk ring_resonator and straight_waveguide helpers. The through-port "
        "transmission shows resonance dips. Propagation along X, height in Z."
    ),
    "tags": ["ring", "resonator", "FDTD", "SOI", "filter", "WDM", "gdstk"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "ring_radius":       {"default": 5.0,  "unit": "um", "label": "Ring radius"},
        "wg_width":          {"default": 0.5,  "unit": "um", "label": "Waveguide width"},
        "wg_height":         {"default": 0.22, "unit": "um", "label": "Waveguide height (Si layer)"},
        "gap":               {"default": 0.2,  "unit": "um", "label": "Coupling gap between bus and ring"},
        "wavelength_center": {"default": 1.55, "unit": "um", "label": "Center wavelength"},
        "wavelength_span":   {"default": 0.1,  "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 201,  "unit": "",   "label": "Number of frequency points"},
        "core_n":            {"default": 3.47, "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":            {"default": 1.45, "unit": "",   "label": "Cladding refractive index (SiO2)"},
    },
    "monitors": [
        {"name": "mode_through", "type": "ModeMonitor", "purpose": "Through-port mode decomposition"},
        {"name": "field_xy", "type": "FieldMonitor", "purpose": "Field at ring plane"},
    ],
    "suggested_analyses": [
        "Through-port transmission (|amps|^2) vs wavelength — identify resonance dips and FSR",
        "Q-factor from resonance linewidth — FWHM of dip",
        "Field distribution at resonance vs off-resonance — visualize coupling and buildup",
        "Higher-order mode excitation — check mode_index > 0 at through-port",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/notebooks/PICComponents.html",
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/notebooks/RingResonator.html",
    ],
    "notes": (
        "Uses the gdstk ring_resonator and straight_waveguide helpers from PIC Components "
        "notebook. Ring center at origin, bus below (-y). Propagation along X, height in Z. "
        "Run time is td.RunTimeSpec(quality_factor=200): Tidy3D derives the duration from "
        "the source duration, the maximum index and the largest domain dimension, so it "
        "scales with the geometry and is typically far longer than a fixed 5 ps. Raise "
        "quality_factor for a higher-Q ring; do not budget from a fixed number. "
        "Use 201+ frequency points to resolve narrow resonances."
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

    # Materials
    si = td.Medium(permittivity=core_n**2)
    sio2 = td.Medium(permittivity=clad_n**2)

    # --- PIC Component helper: ring_resonator ---
    def make_ring(x0, y0, z0, R, wg_w, wg_t, medium, sidewall_angle=0):
        cell = gdstk.Cell("top")
        path_top = gdstk.RobustPath(
            (x0 + R, y0),
            wg_w - wg_t * np.tan(np.abs(sidewall_angle)),
            layer=1, datatype=0,
        )
        path_top.arc(R, 0, np.pi)
        cell.add(path_top)
        if sidewall_angle >= 0:
            reference_plane = "top"
        else:
            reference_plane = "bottom"
        ring_top_geo = td.PolySlab.from_gds(
            cell, gds_layer=1, axis=2,
            slab_bounds=(z0 - wg_t / 2, z0 + wg_t / 2),
            sidewall_angle=sidewall_angle,
            reference_plane=reference_plane,
        )
        cell = gdstk.Cell("bottom")
        path_bottom = gdstk.RobustPath(
            (x0 + R, y0),
            wg_w - wg_t * np.tan(np.abs(sidewall_angle)),
            layer=1, datatype=0,
        )
        path_bottom.arc(R, 0, -np.pi)
        cell.add(path_bottom)
        ring_bottom_geo = td.PolySlab.from_gds(
            cell, gds_layer=1, axis=2,
            slab_bounds=(z0 - wg_t / 2, z0 + wg_t / 2),
            sidewall_angle=sidewall_angle,
            reference_plane=reference_plane,
        )
        return td.Structure(
            geometry=td.GeometryGroup(geometries=ring_bottom_geo + ring_top_geo),
            medium=medium,
        )

    # --- PIC Component helper: straight_waveguide ---
    def straight_waveguide(x0, y0, z0, x1, y1, wg_w, wg_t, medium, sidewall_angle=0):
        cell = gdstk.Cell("waveguide")
        path = gdstk.RobustPath((x0, y0), wg_w, layer=1, datatype=0)
        path.segment((x1, y1))
        cell.add(path)
        wg_geo = td.PolySlab.from_gds(
            cell, gds_layer=1, axis=2,
            slab_bounds=(z0 - wg_t / 2, z0 + wg_t / 2),
            sidewall_angle=sidewall_angle,
        )
        return td.Structure(geometry=wg_geo[0], medium=medium)

    # Frequency range
    freq_center = td.C_0 / wavelength_center
    wavelength_start = wavelength_center - wavelength_span / 2
    wavelength_stop = wavelength_center + wavelength_span / 2
    freq_start = td.C_0 / wavelength_stop
    freq_stop = td.C_0 / wavelength_start
    fwidth = 0.5 * (freq_stop - freq_start)
    freqs = np.linspace(freq_start, freq_stop, num_freqs)

    # Layout — ring centered at (0, 0), bus below
    z0 = wg_height / 2
    bus_y = -(ring_radius + wg_width / 2 + gap + wg_width / 2)
    buffer = 0.7 * wavelength_center

    # Ring structure (gdstk)
    ring = make_ring(x0=0, y0=0, z0=z0, R=ring_radius,
                     wg_w=wg_width, wg_t=wg_height, medium=si)

    # Bus waveguide — extends well beyond domain along X
    bus_extent = ring_radius + buffer + 2.0
    bus = straight_waveguide(
        x0=-bus_extent, y0=bus_y, z0=z0,
        x1=bus_extent, y1=bus_y,
        wg_w=wg_width, wg_t=wg_height, medium=si,
    )

    # Domain
    l_x = 2 * ring_radius + wg_width + 2 * buffer
    l_y = 2 * (ring_radius + wg_width + gap) + wg_width + 2 * buffer
    l_z = wg_height + 2 * buffer

    # Mode source on bus input (-x side)
    mode_spec = td.ModeSpec(num_modes=1)
    # The monitors need more than the injected mode: `suggested_analyses` asks for
    # higher-order excitation / mode purity, and mode_index > 0 only exists in the
    # recorded data if the monitor solved for it. The source still injects mode 0.
    monitor_mode_spec = td.ModeSpec(num_modes=2)
    mode_source = td.ModeSource(
        size=(0, 4 * wg_width, 6 * wg_height),
        center=(-ring_radius, bus_y, z0),
        source_time=td.GaussianPulse(freq0=freq_center, fwidth=fwidth),
        direction="+",
        mode_spec=mode_spec,
        mode_index=0,
        num_freqs=7,
    )

    # Mode monitor on bus output (+x side, through-port)
    mode_through = td.ModeMonitor(
        size=(0, 4 * wg_width, 6 * wg_height),
        center=(ring_radius, bus_y, z0),
        freqs=freqs,
        mode_spec=monitor_mode_spec,
        name="mode_through",
    )

    # Field monitor at ring plane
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
        structures=[ring, bus],
        sources=[mode_source],
        monitors=[mode_through, field_xy],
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
