from __future__ import annotations


TEMPLATE = {
    "id": "nanobeam_phc_fdtd",
    "name": "Nanobeam Photonic-Crystal Cavity (FDTD)",
    "category": "cavities",
    "sim_type": "FDTD",
    "description": (
        "1D photonic-crystal nanobeam cavity in SOI: a straight waveguide with a "
        "periodic line of air holes acting as Bragg mirrors, plus a tapered defect "
        "region in the middle that localizes a high-Q optical mode. Uses GeometryArray "
        "(v2.11+) to lay out the periodic mirror hole rows efficiently. Excited by a "
        "broadband dipole inside the defect; FieldTimeMonitor + harmonic inversion gives "
        "the Q factor. Use this template as the starting point for any photonic-crystal "
        "cavity (PhC L3, H1, nanobeam variants) — change the hole-row layout to switch "
        "lattice topology."
    ),
    "tags": ["nanobeam", "photonic crystal", "cavity", "PhC", "high-Q", "FDTD", "SOI", "GeometryArray"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "wg_width":             {"default": 0.5,   "unit": "um", "label": "Nanobeam width"},
        "wg_height":            {"default": 0.22,  "unit": "um", "label": "Si layer thickness"},
        "hole_radius":          {"default": 0.12,  "unit": "um", "label": "Mirror hole radius"},
        "period":               {"default": 0.42,  "unit": "um", "label": "Mirror lattice period"},
        "num_periods_mirror":   {"default": 12,    "unit": "",   "label": "Mirror hole count per side"},
        "num_periods_taper":    {"default": 5,     "unit": "",   "label": "Tapered hole count per side"},
        "taper_period_ratio":   {"default": 0.85,  "unit": "",   "label": "Innermost period / mirror period"},
        "wavelength_center":    {"default": 1.55,  "unit": "um", "label": "Center wavelength (Bragg gap)"},
        "wavelength_span":      {"default": 0.12,  "unit": "um", "label": "Broadband span for cavity excitation"},
        "core_n":               {"default": 3.48,  "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":               {"default": 1.0,   "unit": "",   "label": "Cladding refractive index (air for suspended beam)"},
    },
    "monitors": [
        {"name": "field_xy",      "type": "FieldMonitor", "purpose": "Steady-state field at cavity centerline — mode localization"},
        {"name": "field_t_center","type": "FieldTimeMonitor", "purpose": "Time-domain field at cavity center — harmonic inversion → Q"},
    ],
    "suggested_analyses": [
        "Spectral density at field_t_center via FFT → resonance frequency + linewidth → Q",
        "Field profile at resonance (field_xy) — should show Bessel-like localization in defect",
        "Sweep taper_period_ratio and num_periods_taper to maximize Q",
        "Sweep hole_radius (mirror strength) to balance Q vs mode volume",
        "Identify higher-order cavity modes by spectral peaks",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/notebooks/NanobeamCavity.html",
        "Quan & Loncar, Optics Express 19, 18529 (2011) — deterministic high-Q nanobeam design.",
    ],
    "notes": (
        "Defect region: tapered hole spacing decreases gradually from `period` to "
        "`period * taper_period_ratio` over `num_periods_taper` holes, then mirrors with "
        "`num_periods_mirror` uniform holes extend outward. Suspended beam by default "
        "(clad_n=1.0); set clad_n=1.44 for an oxide-clad variant. The mirror holes use "
        "GeometryArray for fast bulk replication."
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
    hole_radius,
    period,
    num_periods_mirror,
    num_periods_taper,
    taper_period_ratio,
    wavelength_center,
    wavelength_span,
    core_n,
    clad_n,
):
    import numpy as np
    import tidy3d as td

    si = td.Medium(permittivity=core_n**2)
    clad = td.Medium(permittivity=clad_n**2)

    freq_center = td.C_0 / wavelength_center
    wavelength_start = wavelength_center - wavelength_span / 2
    wavelength_stop = wavelength_center + wavelength_span / 2
    freq_start = td.C_0 / wavelength_stop
    freq_stop = td.C_0 / wavelength_start
    fwidth = 0.5 * (freq_stop - freq_start)

    z0 = 0
    wg_extend = 2.0

    # Layout the hole centers along x, symmetric about x = 0
    # Tapered section: period varies from (period * taper_period_ratio) at center to `period` at edge
    def taper_period(i):
        """Period of the i-th hole from the center (0 = innermost)."""
        if i < num_periods_taper:
            # Linear ramp from innermost ratio to 1.0
            return period * (taper_period_ratio + (1.0 - taper_period_ratio) * i / num_periods_taper)
        return period

    # Build hole x-positions on one side, then mirror
    x_positions = []
    x = 0.0
    for i in range(num_periods_taper):
        p = taper_period(i)
        x += p / 2 if i == 0 else (taper_period(i - 1) / 2 + p / 2)
        x_positions.append(x)
    # Continue with uniform mirror holes
    for j in range(num_periods_mirror):
        if j == 0 and num_periods_taper > 0:
            x += (taper_period(num_periods_taper - 1) + period) / 2
        else:
            x += period
        x_positions.append(x)

    # Mirror to negative x
    all_x = [-x for x in reversed(x_positions)] + x_positions

    # Nanobeam straight waveguide spanning the full hole layout + extensions. The
    # domain ends at beam_half_length; the beam runs pml_overlap further, through
    # the PML, so light leaking along the beam leaves without meeting its end.
    beam_half_length = max(all_x) + period + wg_extend
    pml_overlap = 2.0
    beam = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(-beam_half_length - pml_overlap, -wg_width / 2, z0 - wg_height / 2),
            rmax=( beam_half_length + pml_overlap,  wg_width / 2, z0 + wg_height / 2),
        ),
        medium=si,
    )

    # Air holes through the beam: cylinders aligned with z
    hole_template = td.Cylinder(
        center=(0, 0, z0),
        radius=hole_radius,
        length=wg_height + 0.1,
        axis=2,
    )

    # Use GeometryArray for the periodic mirror holes (uniform spacing on each side)
    # and explicit Cylinders for the tapered defect region (non-uniform spacing).
    taper_x_left = all_x[:num_periods_taper]                       # uniform-then-taper? Re-derive:
    # Re-split: first num_periods_taper of all_x[len/2:] are taper, rest mirror.
    half = len(all_x) // 2
    taper_xs = all_x[half:half + num_periods_taper]
    mirror_xs_right = all_x[half + num_periods_taper:]
    mirror_xs_left  = [-x for x in mirror_xs_right]

    taper_holes_right = [
        td.Structure(
            geometry=hole_template.updated_copy(center=(x, 0, z0)),
            medium=clad,
        )
        for x in taper_xs
    ]
    taper_holes_left = [
        td.Structure(
            geometry=hole_template.updated_copy(center=(-x, 0, z0)),
            medium=clad,
        )
        for x in taper_xs
    ]

    # GeometryArray for the uniform mirror holes (per side)
    if len(mirror_xs_right) > 0:
        offsets_right = np.array([(x - mirror_xs_right[0], 0, 0) for x in mirror_xs_right])
        seed_right = hole_template.updated_copy(center=(mirror_xs_right[0], 0, z0))
        mirror_right = td.Structure(
            geometry=seed_right.array(offsets=offsets_right),
            medium=clad,
        )
        offsets_left = np.array([(x - mirror_xs_left[0], 0, 0) for x in mirror_xs_left])
        seed_left = hole_template.updated_copy(center=(mirror_xs_left[0], 0, z0))
        mirror_left = td.Structure(
            geometry=seed_left.array(offsets=offsets_left),
            medium=clad,
        )
        mirror_structures = [mirror_left, mirror_right]
    else:
        mirror_structures = []

    structures = [beam] + taper_holes_left + taper_holes_right + mirror_structures

    # Source: y-oriented dipole at cavity center (TE-like polarization)
    source_time = td.GaussianPulse(freq0=freq_center, fwidth=fwidth)
    dipole = td.PointDipole(
        center=(0.0, 0.0, z0),
        source_time=source_time,
        polarization="Ey",
    )

    # Monitors
    field_xy = td.FieldMonitor(
        center=(0, 0, z0),
        size=(td.inf, td.inf, 0),
        freqs=[freq_center],
        name="field_xy",
    )
    field_t_center = td.FieldTimeMonitor(
        center=(0.05, 0.05, z0),  # offset slightly to avoid sitting on top of the dipole
        size=(0, 0, 0),
        fields=["Ey"],
        start=2 / fwidth,         # let the broadband transient decay before recording
        name="field_t_center",
    )

    # Simulation domain
    sim_length = 2 * beam_half_length
    sim_width = wg_width + 2.0
    sim_height = wg_height + 2.0
    sim_size = (sim_length, sim_width, sim_height)

    sim = td.Simulation(
        size=sim_size,
        center=(0, 0, z0),
        structures=structures,
        sources=[dipole],
        monitors=[field_xy, field_t_center],
        run_time=td.RunTimeSpec(quality_factor=200),  # high-Q resonator
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=24, wavelength=wavelength_start),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        medium=clad,
        symmetry=(0, -1, 0),   # Ey is odd in y for the fundamental cavity mode
    )

    return sim
