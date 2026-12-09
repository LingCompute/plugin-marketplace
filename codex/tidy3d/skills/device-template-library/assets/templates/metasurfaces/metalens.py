from __future__ import annotations


TEMPLATE = {
    "id": "metalens",
    "name": "Metalens Unit Cell (FDTD)",
    "category": "metasurfaces",
    "sim_type": "FDTD",
    "description": (
        "Metalens unit cell: a single dielectric nano-pillar on a SiO2 substrate "
        "with periodic boundary conditions. By sweeping pillar_radius, the "
        "transmitted phase can be mapped to design a phase-gradient metalens. "
        "PlaneWave excitation at visible wavelengths."
    ),
    "tags": ["metalens", "metasurface", "FDTD", "nano-pillar", "phase", "TiO2", "visible", "unit cell"],
    "platform": "dielectric",
    "wavelength_range": [0.45, 0.65],
    "parameters": {
        "pillar_radius":     {"default": 0.10,  "unit": "um", "label": "Pillar radius"},
        "pillar_height":     {"default": 0.60,  "unit": "um", "label": "Pillar height"},
        "period":            {"default": 0.40,  "unit": "um", "label": "Unit cell period"},
        "sub_thick":         {"default": 0.50,  "unit": "um", "label": "Substrate thickness"},
        "pillar_n":          {"default": 2.40,  "unit": "",   "label": "Pillar refractive index (TiO2)"},
        "sub_n":             {"default": 1.45,  "unit": "",   "label": "Substrate refractive index (SiO2)"},
        "wavelength_center": {"default": 0.55,  "unit": "um", "label": "Design wavelength"},
        "wavelength_span":   {"default": 0.1,   "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 21,    "unit": "",   "label": "Number of frequency points"},
    },
    "monitors": [
        {"name": "flux_transmit", "type": "FluxMonitor", "purpose": "Transmitted power"},
        {"name": "field_xz", "type": "FieldMonitor", "purpose": "Field cross-section for phase extraction"},
        {"name": "field_z_out", "type": "FieldMonitor", "purpose": "Transmitted field for phase/amplitude"},
    ],
    "suggested_analyses": [
        "Transmission efficiency vs pillar_radius — sweep for phase library",
        "Transmitted phase vs pillar_radius — extract from field_z_out",
        "Phase coverage — verify 0 to 2pi range is achievable",
        "Field profile (field_xz) — visualize waveguiding in pillar",
    ],
    "references": [
        "https://flexcompute.com/tidy3d/examples/notebooks/Metalens/",
    ],
    "notes": (
        "Single unit cell with periodic BCs in X and Y, PML in Z. Sweep pillar_radius "
        "from 0.03 to period/2 to build a phase-amplitude library. The pillar sits on "
        "top of the substrate. PlaneWave from below (+z direction). "
        "TiO2 pillars at 550 nm provide full 2pi phase coverage."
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
    pillar_radius,
    pillar_height,
    period,
    sub_thick,
    pillar_n,
    sub_n,
    wavelength_center,
    wavelength_span,
    num_freqs,
):
    if isinstance(num_freqs, bool) or not isinstance(num_freqs, int) or num_freqs < 1:
        raise ValueError("num_freqs must be a positive integer.")
    import numpy as np
    import tidy3d as td

    pillar_mat = td.Medium(permittivity=pillar_n**2)
    sub_mat = td.Medium(permittivity=sub_n**2)

    freq_center = td.C_0 / wavelength_center
    wavelength_start = wavelength_center - wavelength_span / 2
    wavelength_stop = wavelength_center + wavelength_span / 2
    freq_start = td.C_0 / wavelength_stop
    freq_stop = td.C_0 / wavelength_start
    fwidth = 0.5 * (freq_stop - freq_start)
    freqs = np.linspace(freq_start, freq_stop, num_freqs)

    air_buffer = 1.0
    size_z = sub_thick + pillar_height + 2 * air_buffer

    z_sub_bot = -size_z / 2
    z_sub_top = z_sub_bot + sub_thick
    z_pillar_top = z_sub_top + pillar_height

    substrate = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(-td.inf, -td.inf, z_sub_bot - 10),
            rmax=(td.inf, td.inf, z_sub_top),
        ),
        medium=sub_mat,
    )

    pillar = td.Structure(
        geometry=td.Cylinder(
            center=(0, 0, (z_sub_top + z_pillar_top) / 2),
            radius=pillar_radius,
            length=pillar_height,
            axis=2,
        ),
        medium=pillar_mat,
    )

    src_z = z_sub_bot + 0.3
    plane_source = td.PlaneWave(
        center=(0, 0, src_z),
        size=(td.inf, td.inf, 0),
        source_time=td.GaussianPulse(freq0=freq_center, fwidth=fwidth),
        direction="+",
        pol_angle=0,
        angle_theta=0,
        angle_phi=0,
    )

    flux_transmit = td.FluxMonitor(
        center=(0, 0, z_pillar_top + air_buffer * 0.5),
        size=(td.inf, td.inf, 0),
        freqs=freqs,
        name="flux_transmit",
    )

    field_xz = td.FieldMonitor(
        center=(0, 0, 0),
        size=(td.inf, 0, td.inf),
        freqs=[freq_center],
        name="field_xz",
    )

    field_z_out = td.FieldMonitor(
        center=(0, 0, z_pillar_top + air_buffer * 0.5),
        size=(td.inf, td.inf, 0),
        freqs=[freq_center],
        name="field_z_out",
    )

    sim = td.Simulation(
        center=(0, 0, 0),
        size=(period, period, size_z),
        structures=[substrate, pillar],
        sources=[plane_source],
        monitors=[flux_transmit, field_xz, field_z_out],
        run_time=td.RunTimeSpec(quality_factor=1),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
        boundary_spec=td.BoundarySpec(
            x=td.Boundary.periodic(),
            y=td.Boundary.periodic(),
            z=td.Boundary.pml(),
        ),
    )

    return sim
