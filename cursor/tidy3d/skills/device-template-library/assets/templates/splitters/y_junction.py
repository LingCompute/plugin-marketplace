from __future__ import annotations


"""
Y-Junction Splitter (1x2) FDTD template.

A single input waveguide tapers into a wider junction that splits into two output
waveguides with S-bends. Uses PolySlab for junction and bends (no gdstk).
"""

TEMPLATE = {
    "id": "y_junction",
    "name": "Y-Junction Splitter (FDTD)",
    "category": "splitters",
    "sim_type": "FDTD",
    "description": (
        "1x2 Y-branch power splitter. A single input waveguide tapers into a wider "
        "junction region that splits into two output waveguides. The output arms "
        "separate using S-bends (Euler/sine bends). Fundamental PIC building block "
        "for power splitting and routing."
    ),
    "tags": ["splitter", "y-junction", "FDTD", "SOI", "1x2", "power splitter"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "wg_width":          {"default": 0.5,   "unit": "um", "label": "Waveguide width"},
        "wg_height":         {"default": 0.22,  "unit": "um", "label": "Waveguide height (Si layer)"},
        "junction_length":   {"default": 2.0,   "unit": "um", "label": "Junction taper length"},
        "bend_length":       {"default": 6.0,   "unit": "um", "label": "S-bend length"},
        "bend_offset":       {"default": 2.0,   "unit": "um", "label": "S-bend lateral offset"},
        "output_width":      {"default": 1.2,   "unit": "um", "label": "Junction output width (split span)"},
        "wavelength_center": {"default": 1.55,  "unit": "um", "label": "Center wavelength"},
        "wavelength_span":   {"default": 0.1,   "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 51,    "unit": "",   "label": "Number of frequency points"},
        "core_n":            {"default": 3.47,  "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":            {"default": 1.45,  "unit": "",   "label": "Cladding refractive index (SiO2)"},
    },
    "monitors": [
        {"name": "mode_input", "type": "ModeMonitor", "purpose": "Input reference mode decomposition"},
        {"name": "mode_top", "type": "ModeMonitor", "purpose": "Top arm output mode decomposition"},
        {"name": "mode_bottom", "type": "ModeMonitor", "purpose": "Bottom arm output mode decomposition"},
        {"name": "field_xy", "type": "FieldMonitor", "purpose": "Field at waveguide plane"},
    ],
    "suggested_analyses": [
        "Split ratio — |mode_top.amps|^2 / |mode_input.amps|^2 and same for bottom vs wavelength",
        "Power balance — |mode_top.amps|^2 / |mode_bottom.amps|^2 (ideally ~1 for 50/50 split)",
        "Excess loss — -10*log10((|top|^2 + |bottom|^2) / |input|^2)",
        "Higher-order mode excitation — check mode_index > 0 amplitudes at outputs",
        "Field profile — verify mode confinement and junction behavior",
    ],
    "references": [
        "https://flexcompute.com/tidy3d/examples/notebooks/ModalSourcesMonitors",
    ],
    "notes": (
        "Junction taper and S-bends use PolySlab with computed vertices (no gdstk). "
        "Euler/sine bend formula for smooth S-bends. run_time uses RunTimeSpec(quality_factor=1). "
        "Mode monitors on input (reference) and both output arms enable modal decomposition "
        "for split ratio, excess loss, and higher-order mode coupling analysis."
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
    junction_length,
    bend_length,
    bend_offset,
    output_width,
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

    # Materials
    si = td.Medium(permittivity=core_n**2)
    sio2 = td.Medium(permittivity=clad_n**2)

    # Frequency range
    freq_center = td.C_0 / wavelength_center
    wavelength_start = wavelength_center - wavelength_span / 2
    wavelength_stop = wavelength_center + wavelength_span / 2
    freq_start = td.C_0 / wavelength_stop
    freq_stop = td.C_0 / wavelength_start
    freqs = np.linspace(freq_start, freq_stop, num_freqs)
    fwidth = 0.5 * (freq_stop - freq_start)

    # Layout
    l_in = 1.0
    l_out = 1.0
    inf_eff = 100

    # --- Junction taper (PolySlab): wg_width -> output_width over junction_length ---
    reference_widths = np.array(
        [0.5, 0.5, 0.6, 0.7, 0.9, 1.26, 1.4, 1.4, 1.4, 1.4, 1.31, 1.2, 1.2]
    )
    reference_width_progress = (reference_widths - 0.5) / (1.2 - 0.5)
    widths = wg_width + reference_width_progress * (output_width - wg_width)
    x_j = np.linspace(l_in, l_in + junction_length, len(widths))
    x_vertices = np.concatenate((x_j, np.flipud(x_j)))
    y_vertices = np.concatenate((widths / 2, -np.flipud(widths / 2)))
    junction_vertices = np.column_stack((x_vertices, y_vertices))
    junction = td.Structure(
        geometry=td.PolySlab(vertices=junction_vertices, axis=2, slab_bounds=(0, wg_height)),
        medium=si,
    )

    # --- Input waveguide (Box) ---
    wg_in = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(-inf_eff, -wg_width / 2, 0),
            rmax=(l_in, wg_width / 2, wg_height),
        ),
        medium=si,
    )

    # --- S-bend output arms (PolySlab, Euler/sine bend) ---
    def path_to_polygon(x_path, y_path, path_w):
        """Convert centerline path to polygon vertices (offset by path_w/2 perpendicular to path)."""
        n = len(x_path)
        if n < 2:
            return np.zeros((0, 2))
        x, y = np.array(x_path), np.array(y_path)
        left, right = [], []
        for i in range(n):
            if i == 0:
                dx, dy = x[1] - x[0], y[1] - y[0]
            elif i == n - 1:
                dx, dy = x[-1] - x[-2], y[-1] - y[-2]
            else:
                dx, dy = x[i + 1] - x[i - 1], y[i + 1] - y[i - 1]
            norm = np.sqrt(dx * dx + dy * dy) + 1e-12
            perp_x, perp_y = -dy / norm, dx / norm
            half = path_w / 2
            left.append((x[i] + half * perp_x, y[i] + half * perp_y))
            right.append((x[i] - half * perp_x, y[i] - half * perp_y))
        verts = np.array(left + list(reversed(right)))
        return verts

    x_start = l_in + junction_length
    x_bend = np.linspace(x_start, x_start + bend_length, 50)
    # Top arm: centerline goes from (output_width/2 - wg_width/2) to (output_width/2 - wg_width/2 + bend_offset)
    t = (x_bend - x_start) / bend_length
    y_top = (output_width / 2 - wg_width / 2) + bend_offset * (t - np.sin(2 * np.pi * t) / (2 * np.pi))
    # Bottom arm: symmetric downward
    y_bottom = -(output_width / 2 - wg_width / 2) - bend_offset * (t - np.sin(2 * np.pi * t) / (2 * np.pi))

    # Extend paths to infinity for output waveguides
    x_top = np.append(x_bend, inf_eff)
    y_top = np.append(y_top, y_top[-1])
    x_bottom = np.append(x_bend, inf_eff)
    y_bottom = np.append(y_bottom, y_bottom[-1])

    verts_top = path_to_polygon(x_top, y_top, wg_width)
    verts_bottom = path_to_polygon(x_bottom, y_bottom, wg_width)

    wg_bend_top = td.Structure(
        geometry=td.PolySlab(vertices=verts_top, axis=2, slab_bounds=(0, wg_height)),
        medium=si,
    )
    wg_bend_bottom = td.Structure(
        geometry=td.PolySlab(vertices=verts_bottom, axis=2, slab_bounds=(0, wg_height)),
        medium=si,
    )

    structures = [wg_in, junction, wg_bend_top, wg_bend_bottom]

    # --- Domain ---
    Lx = l_in + junction_length + bend_length + l_out
    Ly = output_width + 2 * bend_offset + 1.5 * wavelength_stop
    Lz = 10 * wg_height
    sim_center = (Lx / 2, 0, 0)

    # --- Mode source at input ---
    mode_spec = td.ModeSpec(num_modes=1)
    mode_source = td.ModeSource(
        center=(l_in / 2, 0, wg_height / 2),
        size=(0, 4 * wg_width, 6 * wg_height),
        source_time=td.GaussianPulse(freq0=freq_center, fwidth=fwidth),
        direction="+",
        mode_spec=mode_spec,
        mode_index=0,
    )

    # --- Mode monitors: input (reference), top arm, bottom arm ---
    output_mode_spec = td.ModeSpec(num_modes=2)
    y_top_end = output_width / 2 - wg_width / 2 + bend_offset
    y_bottom_end = -(output_width / 2 - wg_width / 2 + bend_offset)

    mode_input = td.ModeMonitor(
        center=(l_in / 2, 0, wg_height / 2),
        size=(0, 4 * wg_width, 6 * wg_height),
        freqs=freqs,
        mode_spec=mode_spec,
        name="mode_input",
    )
    mode_top = td.ModeMonitor(
        center=(l_in + junction_length + bend_length + l_out / 2, y_top_end, wg_height / 2),
        size=(0, 4 * wg_width, 6 * wg_height),
        freqs=freqs,
        mode_spec=output_mode_spec,
        name="mode_top",
    )
    mode_bottom = td.ModeMonitor(
        center=(l_in + junction_length + bend_length + l_out / 2, y_bottom_end, wg_height / 2),
        size=(0, 4 * wg_width, 6 * wg_height),
        freqs=freqs,
        mode_spec=output_mode_spec,
        name="mode_bottom",
    )

    # --- Field monitor at waveguide plane ---
    field_xy = td.FieldMonitor(
        center=(sim_center[0], 0, wg_height / 2),
        size=(td.inf, td.inf, 0),
        freqs=[freq_center],
        name="field_xy",
    )

    # --- Simulation ---
    sim = td.Simulation(
        center=sim_center,
        size=(Lx, Ly, Lz),
        structures=structures,
        sources=[mode_source],
        monitors=[mode_input, mode_top, mode_bottom, field_xy],
        run_time=td.RunTimeSpec(quality_factor=1),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        medium=sio2,
    )

    return sim
