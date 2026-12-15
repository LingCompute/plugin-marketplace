from __future__ import annotations


TEMPLATE = {
    "id": "mzi_fdtd",
    "name": "Mach-Zehnder Interferometer (FDTD)",
    "category": "interferometers",
    "sim_type": "FDTD",
    "description": (
        "Passive Mach-Zehnder interferometer with a Y-splitter / Y-combiner pair and "
        "two parallel arms. The splitter and the combiner use the y_junction template's "
        "layout: an optimized junction body and two sine S-bends. An arm-length difference (delta_L) introduces a path-length "
        "imbalance that produces cosine fringes in the output spectrum. Use this as the "
        "starting point for unbalanced MZI filters, sensors, demultiplexers, and as the "
        "passive backbone for modulator / phase-shifter integration (active versions "
        "drop in heater or PN-junction templates on the arms)."
    ),
    "tags": ["MZI", "interferometer", "Mach-Zehnder", "FDTD", "SOI", "Y-junction"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "wg_width":          {"default": 0.5,   "unit": "um", "label": "Access / arm waveguide width"},
        "wg_height":         {"default": 0.22,  "unit": "um", "label": "Waveguide height (Si layer)"},
        "junction_length":   {"default": 2.0,   "unit": "um", "label": "Y-junction body length"},
        "junction_width":    {"default": 1.2,   "unit": "um", "label": "Y-junction body width at the arms"},
        "bend_length":       {"default": 6.0,   "unit": "um", "label": "S-bend length (Y-junction output)"},
        "arm_separation":    {"default": 3.0,   "unit": "um", "label": "Lateral separation between arms"},
        "arm_length":        {"default": 20.0,  "unit": "um", "label": "Arm length along x (the lower arm is straight)"},
        "delta_L":           {"default": 5.0,   "unit": "um", "label": "Path-length difference between arms"},
        "delay_bend_radius": {"default": 5.0,   "unit": "um", "label": "Bend radius of the upper arm's detour"},
        "wavelength_center": {"default": 1.55,  "unit": "um", "label": "Center wavelength"},
        "wavelength_span":   {"default": 0.1,   "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 101,   "unit": "",   "label": "Number of frequency points"},
        "core_n":            {"default": 3.48,  "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":            {"default": 1.44,  "unit": "",   "label": "Cladding refractive index (SiO2)"},
    },
    "monitors": [
        {"name": "mode_output", "type": "ModeMonitor", "purpose": "Combiner output port — interference fringes"},
        {"name": "field_xy", "type": "FieldMonitor", "purpose": "Field at waveguide plane"},
    ],
    "suggested_analyses": [
        "Output transmission vs wavelength — cosine fringes with free spectral range FSR = c / (n_g · delta_L)",
        "Extract FSR; verify against n_g of the strip waveguide at wavelength_center",
        "Insertion loss at the bright peaks — total Y-splitter + Y-combiner loss",
        "Sweep delta_L to tune FSR for a target free-spectral range",
        "Field map at a dark fringe — verify destructive interference at combiner",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/notebooks/MachZehnderModulator.html",
    ],
    "notes": (
        "Passive MZI: no phase shifter, no electrodes. delta_L is implemented with an "
        "upper-arm detour of circular arcs of radius delay_bend_radius (an S-bend up and an "
        "S-bend down) whose centerline adds exactly delta_L while both arms still meet the "
        "same combiner plane. arm_length must fit the detour; a too-short arm is rejected "
        "with the minimum length. The splitter and the combiner are the "
        "y_junction template's junction body and sine S-bends; the combiner is a mirrored "
        "copy of the splitter. Every segment ends on the face of the next one, with no gap. Source on the input waveguide; "
        "ModeMonitor on the combined output. For an active MZI, drop the metal-heater "
        "or PN-junction phase-shifter template onto one arm."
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


def _upper_arm_centerline(
    *, x_start, y_start, arm_length, delta_L, bend_radius, samples_per_arc=128
):
    """Centerline of the upper arm, longer than arm_length by exactly delta_L.

    The detour is an S-bend up and an S-bend down, each two circular arcs of radius
    bend_radius, between two level straights. Arcs of angle theta add
    4 R (theta - sin theta); above theta = 90 degrees, vertical straights in the middle of
    each S-bend add the rest. Returns x, y, the heading (rad), and the detour height.
    """
    import numpy as np

    if arm_length <= 0:
        raise ValueError("arm_length must be positive")
    if delta_L < 0:
        raise ValueError("delta_L must be non-negative")
    if bend_radius <= 0:
        raise ValueError("delay_bend_radius must be positive")

    radius = bend_radius
    quarter_turn_extra = 4 * radius * (np.pi / 2 - 1)
    rise = 0.0
    if delta_L == 0:
        theta = 0.0
    elif delta_L <= quarter_turn_extra:
        lower, upper = 0.0, np.pi / 2
        for _ in range(80):
            theta = (lower + upper) / 2
            if 4 * radius * (theta - np.sin(theta)) < delta_L:
                lower = theta
            else:
                upper = theta
        theta = (lower + upper) / 2
    else:
        theta = np.pi / 2
        rise = (delta_L - quarter_turn_extra) / 2

    detour_width = 4 * radius * np.sin(theta) + 2 * rise * np.cos(theta)
    level = (arm_length - detour_width) / 2
    if level < -1e-12:
        raise ValueError(
            f"arm_length must be at least {detour_width:.4g} um for delta_L = {delta_L} um "
            f"and delay_bend_radius = {bend_radius} um"
        )
    level = max(level, 0.0)

    # Each segment: (turn angle, signed by direction: + left, - right; or None) and length.
    segments = [
        (None, level), (theta, None), (None, rise), (-theta, None),
        (-theta, None), (None, rise), (theta, None), (None, level),
    ]
    x, y, heading = [x_start], [y_start], [0.0]
    for turn, length in segments:
        x0, y0, h0 = x[-1], y[-1], heading[-1]
        if turn is None:
            if length <= 0:
                continue
            t = np.linspace(0.0, length, 3)[1:]
            x.extend(x0 + t * np.cos(h0))
            y.extend(y0 + t * np.sin(h0))
            heading.extend([h0] * len(t))
            continue
        if turn == 0:
            continue
        side = np.sign(turn)  # the arc centre lies on the left (+1) or right (-1)
        centre_x, centre_y = x0 - side * radius * np.sin(h0), y0 + side * radius * np.cos(h0)
        h = np.linspace(h0, h0 + turn, samples_per_arc + 1)[1:]
        x.extend(centre_x + side * radius * np.sin(h))
        y.extend(centre_y - side * radius * np.cos(h))
        heading.extend(h)

    x, y, heading = np.array(x), np.array(y), np.array(heading)
    # Land exactly on the combiner plane, level, so the end face meets the next segment.
    x[-1], y[-1], heading[-1] = x_start + arm_length, y_start, 0.0
    detour_height = 2 * radius * (1 - np.cos(theta)) + rise
    return x, y, heading, detour_height


def _build(
    *,
    wg_width,
    wg_height,
    junction_length,
    junction_width,
    bend_length,
    arm_separation,
    arm_length,
    delta_L,
    delay_bend_radius,
    wavelength_center,
    wavelength_span,
    num_freqs,
    core_n,
    clad_n,
):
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

    z0 = 0
    wg_extend = 5.0
    # The I/O waveguides run this far past the domain faces, through the PML,
    # so the guided mode leaves the domain without meeting a waveguide end.
    pml_overlap = 2.0

    # Y-junction layout from the y_junction template: an optimized body whose width goes from
    # wg_width to junction_width, then two sine S-bends whose outer edges start flush with the
    # body's end face.
    reference_widths = np.array(
        [0.5, 0.5, 0.6, 0.7, 0.9, 1.26, 1.4, 1.4, 1.4, 1.4, 1.31, 1.2, 1.2]
    )
    body_widths = wg_width + (reference_widths - 0.5) / (1.2 - 0.5) * (junction_width - wg_width)
    y_branch = junction_width / 2 - wg_width / 2  # arm centre at the body's end face
    if arm_separation / 2 < y_branch:
        raise ValueError("arm_separation must be at least junction_width - wg_width.")

    slab_bounds = (z0 - wg_height / 2, z0 + wg_height / 2)

    def polyslab(vertices, name):
        geometry = td.PolySlab(vertices=vertices, axis=2, slab_bounds=slab_bounds)
        return td.Structure(geometry=geometry, medium=si, name=name)

    def junction_body(x_start, widths, name):
        x = np.linspace(x_start, x_start + junction_length, len(widths))
        return polyslab(
            np.column_stack((np.concatenate((x, x[::-1])), np.concatenate((widths, -widths[::-1])) / 2)),
            name,
        )

    def ribbon(x, y, heading, name):
        """Waveguide of width wg_width around a centerline, offset along the exact normal.

        Every centerline here is level at both ends, so the end faces are exactly vertical
        and lie flat against the next segment.
        """
        normal_x, normal_y = -np.sin(heading), np.cos(heading)
        half = wg_width / 2
        left = np.column_stack((x + half * normal_x, y + half * normal_y))
        right = np.column_stack((x - half * normal_x, y - half * normal_y))
        return polyslab(np.concatenate((left, right[::-1])), name)

    def sine_bend(x_start, y_start, y_end, name, samples=50):
        t = np.linspace(0.0, 1.0, samples)
        x = x_start + bend_length * t
        y = y_start + (y_end - y_start) * (t - np.sin(2 * np.pi * t) / (2 * np.pi))
        slope = (y_end - y_start) / bend_length * (1 - np.cos(2 * np.pi * t))
        return ribbon(x, y, np.arctan(slope), name)

    def box(x_min, x_max, y_center, name):
        return td.Structure(
            geometry=td.Box.from_bounds(
                rmin=(x_min, y_center - wg_width / 2, slab_bounds[0]),
                rmax=(x_max, y_center + wg_width / 2, slab_bounds[1]),
            ),
            medium=si,
            name=name,
        )

    arm_start_x = -arm_length / 2
    arm_end_x = arm_length / 2
    y_arm = arm_separation / 2
    splitter_x_start = arm_start_x - bend_length - junction_length
    out_wg_x_start = arm_end_x + bend_length + junction_length

    arm_x, arm_y, arm_heading, detour_height = _upper_arm_centerline(
        x_start=arm_start_x,
        y_start=y_arm,
        arm_length=arm_length,
        delta_L=delta_L,
        bend_radius=delay_bend_radius,
    )
    upper_arm = ribbon(arm_x, arm_y, arm_heading, "arm_top")

    structures = [
        box(splitter_x_start - wg_extend - pml_overlap, splitter_x_start, 0, "input"),
        junction_body(splitter_x_start, body_widths, "splitter"),
        sine_bend(splitter_x_start + junction_length, y_branch, y_arm, "splitter_arm_top"),
        sine_bend(splitter_x_start + junction_length, -y_branch, -y_arm, "splitter_arm_bottom"),
        # Both arms meet the same combiner plane; only the upper centerline is longer.
        upper_arm,
        box(arm_start_x, arm_end_x, -y_arm, "arm_bottom"),
        sine_bend(arm_end_x, y_arm, y_branch, "combiner_arm_top"),
        sine_bend(arm_end_x, -y_arm, -y_branch, "combiner_arm_bottom"),
        junction_body(arm_end_x + bend_length, body_widths[::-1], "combiner"),
        box(out_wg_x_start, out_wg_x_start + wg_extend + pml_overlap, 0, "output"),
    ]

    total_length = (out_wg_x_start - splitter_x_start) + 2 * wg_extend
    sim_size = (total_length, arm_separation + detour_height + 4.0, 2.0)
    sim_center = (
        (splitter_x_start + out_wg_x_start) / 2,
        detour_height / 2,
        z0,
    )

    mode_spec = td.ModeSpec(num_modes=1)

    mode_source = td.ModeSource(
        center=(splitter_x_start - wg_extend * 0.5, 0, z0),
        size=(0, 6 * wg_width, 6 * wg_height),
        source_time=td.GaussianPulse(freq0=freq_center, fwidth=fwidth),
        direction="+",
        mode_spec=mode_spec,
        mode_index=0,
    )

    mode_output = td.ModeMonitor(
        center=(out_wg_x_start + wg_extend * 0.5, 0, z0),
        size=(0, 6 * wg_width, 6 * wg_height),
        freqs=freqs,
        mode_spec=mode_spec,
        name="mode_output",
    )

    field_xy = td.FieldMonitor(
        center=sim_center,
        size=(td.inf, td.inf, 0),
        freqs=[freq_center],
        name="field_xy",
    )

    sim = td.Simulation(
        size=sim_size,
        center=sim_center,
        structures=structures,
        sources=[mode_source],
        monitors=[mode_output, field_xy],
        run_time=td.RunTimeSpec(quality_factor=1),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        medium=sio2,
    )

    return sim
