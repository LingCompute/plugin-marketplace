from __future__ import annotations


TEMPLATE = {
    "id": "directional_coupler",
    "name": "Directional Coupler (FDTD)",
    "category": "couplers",
    "sim_type": "FDTD",
    "description": (
        "Symmetric directional coupler with S-bend input/output arms built using the gdstk "
        "directional_coupler helper. Two waveguides are brought into close proximity over a "
        "coupling region with cosine S-bends. Propagation along X, height in Z."
    ),
    "tags": ["coupler", "directional", "FDTD", "SOI", "evanescent", "coupling", "gdstk"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "wg_width":          {"default": 0.45,  "unit": "um", "label": "Waveguide width"},
        "wg_height":         {"default": 0.22,  "unit": "um", "label": "Waveguide height (Si layer)"},
        "gap":               {"default": 0.1,   "unit": "um", "label": "Coupling gap"},
        "coupling_length":   {"default": 5.0,   "unit": "um", "label": "Coupling region length"},
        "wg_spacing_in":     {"default": 3.0,   "unit": "um", "label": "Input waveguide spacing"},
        "bend_length":       {"default": 6.0,   "unit": "um", "label": "S-bend length"},
        "arm_length":        {"default": 2.0,   "unit": "um", "label": "Straight arm length (I/O)"},
        "wavelength_center": {"default": 1.55,  "unit": "um", "label": "Center wavelength"},
        "wavelength_span":   {"default": 0.1,   "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 51,    "unit": "",   "label": "Number of frequency points"},
        "core_n":            {"default": 3.47,  "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":            {"default": 1.45,  "unit": "",   "label": "Cladding refractive index (SiO2)"},
    },
    "monitors": [
        {"name": "mode_through", "type": "ModeMonitor", "purpose": "Through-port mode decomposition"},
        {"name": "mode_cross", "type": "ModeMonitor", "purpose": "Cross-port mode decomposition"},
        {"name": "field_xy", "type": "FieldMonitor", "purpose": "Field at waveguide plane"},
    ],
    "suggested_analyses": [
        "Through-port vs cross-port transmission (|amps|^2) vs wavelength — find 50/50 splitting wavelength",
        "Fine-tuning for a target splitting ratio, only when the user asks for it after the first result "
        "(see notes): a billed mode solve of the coupled cross-section, or a billed FDTD sweep of "
        "coupling_length or gap",
        "Higher-order mode excitation — check mode_index > 0 at output ports",
        "Field profile (field_xy) — visualize evanescent coupling",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/notebooks/PICComponents.html",
        "https://flexcompute.com/tidy3d/examples/notebooks/DirectionalCoupler",
    ],
    "notes": (
        "Uses the gdstk directional_coupler helper from PIC Components notebook. "
        "Input on top waveguide (+y). Through-port is same waveguide output (+x); "
        "cross-port is the bottom waveguide output (+x). Cosine S-bends connect the wide "
        "input spacing to the narrow coupling gap. Propagation along X, height in Z. "
        "Build and show the coupler at its default coupling_length first, with no extra billed step. "
        "In the follow-up suggestions, offer to fine-tune it for a target split. Only when the user "
        "wants it, list the options with their costs, each run after its own estimate and consent: "
        "(a) a billed cloud mode solve of the two-guide cross-section at the gap: its even and odd "
        "supermodes give the full cross-over length L_x = lambda / (2 (n_even - n_odd)), and a 50/50 "
        "split needs about L_x / 2, minus the coupling in the S-bends; (b) a billed FDTD sweep of "
        "coupling_length or gap, one FDTD run per point."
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
    gap,
    coupling_length,
    wg_spacing_in,
    bend_length,
    arm_length,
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

    # --- PIC Component helper: directional_coupler ---
    def make_directional_coupler(x0, y0, z0, wg_w, wg_t, wg_spacing_in, wg_spacing_coup,
                                  wg_len, coup_len, bend_len, medium, sidewall_angle=0):
        cell = gdstk.Cell("dc")
        coup = gdstk.RobustPath(
            (-wg_len - bend_len - coup_len / 2 + x0, wg_spacing_in / 2 + y0),
            wg_w, layer=1, datatype=0,
        )
        coup.segment((-bend_len - coup_len / 2 + x0, wg_spacing_in / 2 + y0))
        A = (wg_spacing_in - wg_spacing_coup - wg_w) / 4
        coup.segment(
            (-coup_len / 2 + x0, wg_spacing_in / 2 + y0),
            offset=lambda u: A * np.cos(np.pi * u) - A,
        )
        coup.segment((coup_len / 2 + x0, wg_spacing_in / 2 + y0))
        coup.segment(
            (bend_len + coup_len / 2 + x0, wg_spacing_in / 2 + y0),
            offset=lambda u: -A * np.cos(np.pi * u) - A,
        )
        coup.segment((wg_len + bend_len + coup_len / 2 + x0, wg_spacing_in / 2 + y0))
        cell.add(coup)
        cell.add(coup.copy().mirror((x0 + 1, y0), (x0, y0)))
        dc_geo = td.PolySlab.from_gds(
            cell, gds_layer=1, axis=2,
            slab_bounds=(z0 - wg_t / 2, z0 + wg_t / 2),
            sidewall_angle=sidewall_angle,
        )
        return td.Structure(geometry=td.GeometryGroup(geometries=dc_geo), medium=medium)

    # Frequency range
    freq_center = td.C_0 / wavelength_center
    wavelength_start = wavelength_center - wavelength_span / 2
    wavelength_stop = wavelength_center + wavelength_span / 2
    freq_start = td.C_0 / wavelength_stop
    freq_stop = td.C_0 / wavelength_start
    fwidth = 0.5 * (freq_stop - freq_start)
    freqs = np.linspace(freq_start, freq_stop, num_freqs)

    # Build coupler — centered at origin, propagation along X
    # wg_spacing_coup is the edge-to-edge gap in the coupling region
    # Extend I/O arms well beyond the domain so they pass through PML
    z0 = wg_height / 2
    wg_extend = 10.0
    dc = make_directional_coupler(
        x0=0, y0=0, z0=z0,
        wg_w=wg_width, wg_t=wg_height,
        wg_spacing_in=wg_spacing_in,
        wg_spacing_coup=gap,
        wg_len=arm_length + wg_extend, coup_len=coupling_length,
        bend_len=bend_length, medium=si,
    )

    # Domain — no padding in X (waveguides extend through PML)
    total_length = 2 * arm_length + 2 * bend_length + coupling_length
    Lx = total_length
    Ly = wg_spacing_in + wg_width + 2.0
    Lz = wg_height + 2 * wavelength_center
    sim_center = (0, 0, z0)

    # I/O y-positions (input/output arms at +/- wg_spacing_in/2)
    y_bottom = -wg_spacing_in / 2
    y_top = wg_spacing_in / 2

    # Mode source on top waveguide (+y) at input (-x side)
    mode_spec = td.ModeSpec(num_modes=1)
    # The monitors need more than the injected mode: `suggested_analyses` asks for
    # higher-order excitation / mode purity, and mode_index > 0 only exists in the
    # recorded data if the monitor solved for it. The source still injects mode 0.
    monitor_mode_spec = td.ModeSpec(num_modes=2)
    x_src = -total_length / 2 + arm_length / 2
    mode_source = td.ModeSource(
        center=(x_src, y_top, z0),
        size=(0, 4 * wg_width, 6 * wg_height),
        source_time=td.GaussianPulse(freq0=freq_center, fwidth=fwidth),
        direction="+",
        mode_spec=mode_spec,
        mode_index=0,
    )

    # Mode monitors at output (+x side)
    x_mon = total_length / 2 - arm_length / 2
    mode_through = td.ModeMonitor(
        center=(x_mon, y_top, z0),
        size=(0, 4 * wg_width, 6 * wg_height),
        freqs=freqs,
        mode_spec=monitor_mode_spec,
        name="mode_through",
    )
    mode_cross = td.ModeMonitor(
        center=(x_mon, y_bottom, z0),
        size=(0, 4 * wg_width, 6 * wg_height),
        freqs=freqs,
        mode_spec=monitor_mode_spec,
        name="mode_cross",
    )

    # Field monitor at waveguide mid-plane
    field_xy = td.FieldMonitor(
        center=(0, 0, z0),
        size=(td.inf, td.inf, 0),
        freqs=[freq_center],
        name="field_xy",
    )

    sim = td.Simulation(
        size=(Lx, Ly, Lz),
        center=sim_center,
        structures=[dc],
        medium=sio2,
        sources=[mode_source],
        monitors=[mode_through, mode_cross, field_xy],
        run_time=td.RunTimeSpec(quality_factor=1),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
    )

    return sim
