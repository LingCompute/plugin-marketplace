from __future__ import annotations


TEMPLATE = {
    "id": "mmi_2x2",
    "name": "2x2 MMI Power Splitter (FDTD)",
    "category": "splitters",
    "sim_type": "FDTD",
    "description": (
        "2x2 multimode interference (MMI) coupler on SOI. Two input and two output "
        "waveguides connected via cosine S-bends to a multimode region. Self-imaging "
        "produces a 50/50 power split. Input side is a mirror of the output geometry. "
        "Propagation along X, height in Z."
    ),
    "tags": ["MMI", "splitter", "2x2", "FDTD", "SOI", "power splitter", "self-imaging", "gdstk"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "wg_width":          {"default": 0.4,   "unit": "um", "label": "Access waveguide width"},
        "wg_height":         {"default": 0.22,  "unit": "um", "label": "Waveguide height (Si layer)"},
        "mmi_width":         {"default": 1.0,   "unit": "um", "label": "MMI region width"},
        "mmi_length":        {"default": 3.0,   "unit": "um", "label": "MMI region length"},
        "gap":               {"default": 0.2,   "unit": "um", "label": "Gap between I/O waveguides at MMI"},
        "s_bend_offset":     {"default": 1.0,   "unit": "um", "label": "S-bend lateral offset"},
        "s_bend_length":     {"default": 4.0,   "unit": "um", "label": "S-bend length"},
        "wavelength_center": {"default": 1.55,  "unit": "um", "label": "Center wavelength"},
        "wavelength_span":   {"default": 0.1,   "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 51,    "unit": "",   "label": "Number of frequency points"},
        "core_n":            {"default": 3.48,  "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":            {"default": 1.44,  "unit": "",   "label": "Cladding refractive index (SiO2)"},
    },
    "monitors": [
        {"name": "mode_output_1", "type": "ModeMonitor", "purpose": "Output 1 (bar-port) mode decomposition"},
        {"name": "mode_output_2", "type": "ModeMonitor", "purpose": "Output 2 (cross-port) mode decomposition"},
        {"name": "field_xy", "type": "FieldMonitor", "purpose": "Field at waveguide plane"},
    ],
    "suggested_analyses": [
        "Output 1 and output 2 power vs wavelength — verify 50/50 splitting",
        "Total transmitted power — insertion loss",
        "Splitting imbalance — |P1 - P2| / (P1 + P2)",
        "Field profile in MMI region — visualize self-imaging pattern",
        "Fine-tuning, only when the user asks for it after the first result at the default mmi_length: "
        "a billed FDTD sweep of mmi_length for the best splitting ratio (estimate and consent first)",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/v2.11.0.dev1/notebooks/MMIPowerSplitter2x2.html",
    ],
    "notes": (
        "Based on the Tidy3D 2x2 MMI Power Splitter example. Cosine S-bends route "
        "waveguides from offset I/O positions to the MMI ports. Input side is created "
        "by reflecting the output geometry. Source on top input (+y, -x). "
        "Waveguides extend beyond PML."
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
    mmi_width,
    mmi_length,
    gap,
    s_bend_offset,
    s_bend_length,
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

    z0 = 0
    wg_extend = 10.0
    l_output = 1.0

    def cosine_sbend(x0, y0, z_c, wg_w, wg_t, bend_length, bend_height, medium):
        cell = gdstk.Cell("bend_" + str(abs(hash((x0, y0, bend_height)))))
        path = gdstk.RobustPath((x0, y0), wg_w, layer=1, datatype=0)
        path.segment(
            (x0 + bend_length, y0),
            offset=lambda u: -bend_height * np.cos(np.pi * u) / 2 + bend_height / 2,
        )
        cell.add(path)
        geo = td.PolySlab.from_gds(
            cell, gds_layer=1, axis=2,
            slab_bounds=(z_c - wg_t / 2, z_c + wg_t / 2),
        )
        return td.Structure(geometry=geo[0], medium=medium)

    mmi_section = td.Structure(
        geometry=td.Box(center=(0, 0, z0), size=(mmi_length, mmi_width, wg_height)),
        medium=si,
    )

    y_port_top = wg_width / 2 + gap / 2
    y_port_bot = -wg_width / 2 - gap / 2

    out_sbend_1 = cosine_sbend(
        x0=mmi_length / 2, y0=y_port_top, z_c=z0,
        wg_w=wg_width, wg_t=wg_height,
        bend_length=s_bend_length, bend_height=s_bend_offset,
        medium=si,
    )

    out_sbend_2 = cosine_sbend(
        x0=mmi_length / 2, y0=y_port_bot, z_c=z0,
        wg_w=wg_width, wg_t=wg_height,
        bend_length=s_bend_length, bend_height=-s_bend_offset,
        medium=si,
    )

    y_out_top = y_port_top + s_bend_offset
    y_out_bot = y_port_bot - s_bend_offset

    x_out_start = mmi_length / 2 + s_bend_length
    out_wg_1 = td.Structure(
        geometry=td.Box(
            center=(x_out_start + (l_output + wg_extend) / 2, y_out_top, z0),
            size=(l_output + wg_extend, wg_width, wg_height),
        ),
        medium=si,
    )
    out_wg_2 = td.Structure(
        geometry=td.Box(
            center=(x_out_start + (l_output + wg_extend) / 2, y_out_bot, z0),
            size=(l_output + wg_extend, wg_width, wg_height),
        ),
        medium=si,
    )

    in_wg_1 = td.Structure(geometry=out_wg_1.geometry.reflected(normal=(1, 0, 0)), medium=si)
    in_wg_2 = td.Structure(geometry=out_wg_2.geometry.reflected(normal=(1, 0, 0)), medium=si)
    in_sbend_1 = td.Structure(geometry=out_sbend_1.geometry.reflected(normal=(1, 0, 0)), medium=si)
    in_sbend_2 = td.Structure(geometry=out_sbend_2.geometry.reflected(normal=(1, 0, 0)), medium=si)

    structures = [
        in_sbend_1, in_wg_1, in_sbend_2, in_wg_2,
        mmi_section,
        out_sbend_1, out_wg_1, out_sbend_2, out_wg_2,
    ]

    total_length = 2 * (l_output + s_bend_length) + mmi_length
    total_width = mmi_width + 4.0
    total_height = 2.0
    sim_size = (total_length, total_width, total_height)

    mode_spec = td.ModeSpec(num_modes=1)
    x_src = -(mmi_length / 2 + s_bend_length + l_output * 0.5)
    mode_source = td.ModeSource(
        center=(x_src, y_out_top, z0),
        size=(0, 6 * wg_width, 6 * wg_height),
        source_time=td.GaussianPulse(freq0=freq_center, fwidth=fwidth),
        direction="+",
        mode_spec=mode_spec,
        mode_index=0,
    )

    x_mon = mmi_length / 2 + s_bend_length + l_output * 0.5
    mode_output_1 = td.ModeMonitor(
        center=(x_mon, y_out_top, z0),
        size=(0, 6 * wg_width, 6 * wg_height),
        freqs=freqs,
        mode_spec=mode_spec,
        name="mode_output_1",
    )
    mode_output_2 = td.ModeMonitor(
        center=(x_mon, y_out_bot, z0),
        size=(0, 6 * wg_width, 6 * wg_height),
        freqs=freqs,
        mode_spec=mode_spec,
        name="mode_output_2",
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
        monitors=[mode_output_1, mode_output_2, field_xy],
        run_time=td.RunTimeSpec(quality_factor=1),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        medium=sio2,
    )

    return sim
