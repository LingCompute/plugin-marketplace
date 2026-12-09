from __future__ import annotations


TEMPLATE = {
    "id": "structural_color",
    "name": "Dielectric Structural Color (FDTD)",
    "category": "metasurfaces",
    "sim_type": "FDTD",
    "description": (
        "All-dielectric structural color unit cell: a periodic arrangement of "
        "dielectric layers (Si3N4, TiO2, SiO2) on a glass substrate. "
        "PlaneWave excitation with periodic boundaries simulates an infinite array. "
        "Reflection spectrum in the visible range determines the perceived color."
    ),
    "tags": ["metasurface", "structural color", "FDTD", "dielectric", "periodic", "visible", "TiO2", "Si3N4"],
    "platform": "dielectric",
    "wavelength_range": [0.4, 0.7],
    "parameters": {
        "period":            {"default": 0.35,  "unit": "um", "label": "Unit cell period"},
        "gap":               {"default": 0.15,  "unit": "um", "label": "Gap between pillars"},
        "sio2_thick":        {"default": 0.10,  "unit": "um", "label": "SiO2 layer thickness"},
        "tio2_thick":        {"default": 0.14,  "unit": "um", "label": "TiO2 layer thickness"},
        "si3n4_thick":       {"default": 0.06,  "unit": "um", "label": "Si3N4 layer thickness"},
        "sub_thick":         {"default": 0.6,   "unit": "um", "label": "Substrate thickness"},
        "sub_n":             {"default": 1.52,  "unit": "",   "label": "Substrate refractive index (glass)"},
        "si3n4_n":           {"default": 2.02,  "unit": "",   "label": "Si3N4 refractive index"},
        "tio2_n":            {"default": 2.40,  "unit": "",   "label": "TiO2 refractive index"},
        "sio2_layer_n":      {"default": 1.45,  "unit": "",   "label": "SiO2 layer refractive index"},
        "wavelength_center": {"default": 0.55,  "unit": "um", "label": "Center wavelength (visible)"},
        "wavelength_span":   {"default": 0.3,   "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 101,   "unit": "",   "label": "Number of frequency points"},
    },
    "monitors": [
        {"name": "flux_reflect", "type": "FluxMonitor", "purpose": "Reflectance spectrum"},
        {"name": "flux_transmit", "type": "FluxMonitor", "purpose": "Transmittance spectrum"},
    ],
    "suggested_analyses": [
        "Reflectance and transmittance spectra — identify color from peak reflection",
        "CIE color coordinates from reflection spectrum",
        "Parametric sweep of layer thicknesses for color tuning",
        "Angular dependence — vary angle_theta for off-normal incidence",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/v2.11.0.dev1/notebooks/AllDielectricStructuralColor.html",
    ],
    "notes": (
        "Unit cell with periodic BCs in X and Y, PML in Z. PlaneWave source from above. "
        "This is not a PIC device, so flux monitors are used for reflectance/transmittance. "
        "The pillar width = period - gap. Stack order bottom-to-top: substrate, Si3N4, "
        "TiO2, SiO2. Visible wavelength range (400-700 nm)."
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
    period,
    gap,
    sio2_thick,
    tio2_thick,
    si3n4_thick,
    sub_thick,
    sub_n,
    si3n4_n,
    tio2_n,
    sio2_layer_n,
    wavelength_center,
    wavelength_span,
    num_freqs,
):
    if isinstance(num_freqs, bool) or not isinstance(num_freqs, int) or num_freqs < 1:
        raise ValueError("num_freqs must be a positive integer.")
    import numpy as np
    import tidy3d as td

    glass = td.Medium(permittivity=sub_n**2)
    si3n4 = td.Medium(permittivity=si3n4_n**2)
    tio2 = td.Medium(permittivity=tio2_n**2)
    sio2_mat = td.Medium(permittivity=sio2_layer_n**2)

    freq_center = td.C_0 / wavelength_center
    wavelength_start = wavelength_center - wavelength_span / 2
    wavelength_stop = wavelength_center + wavelength_span / 2
    freq_start = td.C_0 / wavelength_stop
    freq_stop = td.C_0 / wavelength_start
    fwidth = 0.5 * (freq_stop - freq_start)
    freqs = np.linspace(freq_start, freq_stop, num_freqs)

    pillar_width = period - gap
    air_thick = 1.0
    total_stack = si3n4_thick + tio2_thick + sio2_thick
    size_z = sub_thick + total_stack + air_thick

    z_sub_bot = -size_z / 2
    z_sub_top = z_sub_bot + sub_thick
    z_si3n4_top = z_sub_top + si3n4_thick
    z_tio2_top = z_si3n4_top + tio2_thick
    z_sio2_top = z_tio2_top + sio2_thick

    structures = []

    substrate = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(-td.inf, -td.inf, z_sub_bot - 10),
            rmax=(td.inf, td.inf, z_sub_top),
        ),
        medium=glass,
    )
    structures.append(substrate)

    si3n4_layer = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(-pillar_width / 2, -pillar_width / 2, z_sub_top),
            rmax=(pillar_width / 2, pillar_width / 2, z_si3n4_top),
        ),
        medium=si3n4,
    )
    structures.append(si3n4_layer)

    tio2_layer = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(-pillar_width / 2, -pillar_width / 2, z_si3n4_top),
            rmax=(pillar_width / 2, pillar_width / 2, z_tio2_top),
        ),
        medium=tio2,
    )
    structures.append(tio2_layer)

    sio2_layer = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(-pillar_width / 2, -pillar_width / 2, z_tio2_top),
            rmax=(pillar_width / 2, pillar_width / 2, z_sio2_top),
        ),
        medium=sio2_mat,
    )
    structures.append(sio2_layer)

    src_z = size_z / 2 - wavelength_center * 0.3
    plane_source = td.PlaneWave(
        center=(0, 0, src_z),
        size=(td.inf, td.inf, 0),
        source_time=td.GaussianPulse(freq0=freq_center, fwidth=fwidth),
        direction="-",
        pol_angle=0,
        angle_theta=0,
        angle_phi=0,
    )

    flux_reflect = td.FluxMonitor(
        center=(0, 0, src_z + wavelength_center * 0.15),
        size=(td.inf, td.inf, 0),
        freqs=freqs,
        name="flux_reflect",
    )

    flux_transmit = td.FluxMonitor(
        center=(0, 0, z_sub_bot + 0.1),
        size=(td.inf, td.inf, 0),
        freqs=freqs,
        name="flux_transmit",
    )

    sim = td.Simulation(
        center=(0, 0, 0),
        size=(period, period, size_z),
        structures=structures,
        sources=[plane_source],
        monitors=[flux_reflect, flux_transmit],
        run_time=td.RunTimeSpec(quality_factor=1),
        # The grid must resolve the shortest wavelength in the band, not the longest.
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
        boundary_spec=td.BoundarySpec(
            x=td.Boundary.periodic(),
            y=td.Boundary.periodic(),
            z=td.Boundary.pml(),
        ),
        symmetry=(-1, 1, 0),
    )

    return sim
