from __future__ import annotations


TEMPLATE = {
    "id": "edge_coupler_fdtd",
    "name": "Edge Coupler / Inverse Taper (FDTD)",
    "category": "couplers",
    "sim_type": "FDTD",
    "description": (
        "Inverse-taper edge coupler for fiber-to-chip coupling. A narrow waveguide "
        "tip (~150-200 nm) tapers up to the standard strip width over a long "
        "(~50-200 um) adiabatic transition; the cladding is large enough to "
        "support the fiber's mode-field diameter. Excited by a GaussianBeam source "
        "representing the input fiber; coupling efficiency measured at the strip "
        "waveguide output. Complements the grating-coupler template (vertical "
        "coupling) by covering the in-plane edge-coupling path."
    ),
    "tags": ["edge coupler", "inverse taper", "spot-size converter", "fiber-to-chip", "FDTD", "SOI"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "tip_width":          {"default": 0.18,  "unit": "um", "label": "Inverse-taper tip width (chip facet)"},
        "wg_width":           {"default": 0.5,   "unit": "um", "label": "Output strip waveguide width"},
        "wg_height":          {"default": 0.22,  "unit": "um", "label": "Waveguide height (Si layer)"},
        "taper_length":       {"default": 80.0,  "unit": "um", "label": "Inverse-taper length"},
        "cladding_thickness": {"default": 4.0,   "unit": "um", "label": "Symmetric oxide cladding thickness (top + bottom)"},
        "fiber_mfd":          {"default": 10.4,  "unit": "um", "label": "Input fiber mode-field diameter (1/e2)"},
        "wavelength_center":  {"default": 1.55,  "unit": "um", "label": "Center wavelength"},
        "wavelength_span":    {"default": 0.08,  "unit": "um", "label": "Wavelength span"},
        "num_freqs":          {"default": 41,    "unit": "",   "label": "Number of frequency points"},
        "core_n":             {"default": 3.48,  "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":             {"default": 1.44,  "unit": "",   "label": "Cladding refractive index (SiO2)"},
    },
    "monitors": [
        {"name": "mode_output", "type": "ModeMonitor", "purpose": "Coupling efficiency to fundamental TE mode of strip waveguide"},
        {"name": "gaussian_in", "type": "GaussianOverlapMonitor", "purpose": "Verify input-side fiber-mode overlap (sanity)"},
        {"name": "field_xy", "type": "FieldMonitor", "purpose": "Field at waveguide plane to inspect mode-shape evolution"},
    ],
    "suggested_analyses": [
        "Coupling efficiency (mode_output |S21|^2) vs wavelength — peak and bandwidth",
        "Insertion loss in dB at wavelength_center",
        "Sweep tip_width to find the lowest-loss taper tip",
        "Sweep taper_length to find adiabatic threshold",
        "Field profile along x — confirm gradual mode-area shrinkage",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/notebooks/BilayerSiNEdgeCoupler.html",
    ],
    "notes": (
        "The fiber is modeled as a Gaussian beam with the user's MFD. For a more "
        "accurate model use a step-index fiber MODE source (see the fiber_mode "
        "template). The cladding is symmetric SiO2 around the Si tip — large enough "
        "(several MFDs) to support the loosely-confined fiber-like mode at the chip facet. "
        "v2.11+: GaussianOverlapMonitor at the input plane verifies fiber-mode overlap "
        "before the run."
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
    tip_width,
    wg_width,
    wg_height,
    taper_length,
    cladding_thickness,
    fiber_mfd,
    wavelength_center,
    wavelength_span,
    num_freqs,
    core_n,
    clad_n,
):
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
    wg_extend = 5.0
    # The output waveguide runs this far past the +x domain face, through the PML,
    # so the guided mode leaves the domain without meeting a waveguide end.
    pml_overlap = 2.0
    in_air_extend = 6.0  # space between fiber source and chip facet (in cladding)

    # Inverse taper from tip_width -> wg_width
    cell = gdstk.Cell("inv_taper")
    path = gdstk.RobustPath((0, 0), tip_width, layer=1)
    path.segment((taper_length, 0), width=wg_width)
    cell.add(path)
    polys = cell.get_polygons()
    taper_geo = td.PolySlab(
        vertices=polys[0].points,
        axis=2,
        slab_bounds=(z0 - wg_height / 2, z0 + wg_height / 2),
    )
    taper = td.Structure(geometry=taper_geo, medium=si)

    # Output strip continuation
    out_wg = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(taper_length,             -wg_width / 2, z0 - wg_height / 2),
            rmax=(taper_length + wg_extend + pml_overlap,  wg_width / 2,  z0 + wg_height / 2),
        ),
        medium=si,
    )

    structures = [taper, out_wg]

    # Sim domain: a chunk before x=0 (free oxide where the fiber lives) + taper + strip extend
    sim_x_min = -in_air_extend
    sim_x_max = taper_length + wg_extend
    sim_length = sim_x_max - sim_x_min

    sim_y = max(wg_width, fiber_mfd * 1.6) + 2.0
    sim_z = cladding_thickness * 2 + wg_height + 1.0  # symmetric cladding
    sim_size = (sim_length, sim_y, sim_z)
    sim_center = ((sim_x_min + sim_x_max) / 2, 0, z0)

    # Gaussian source representing the fiber input at the chip facet (x = 0 plane)
    # w0 ≈ MFD/2 (1/e2 waist radius)
    source_time = td.GaussianPulse(freq0=freq_center, fwidth=fwidth)
    gaussian_src = td.GaussianBeam(
        center=(sim_x_min + 0.5, 0, z0),
        size=(0, fiber_mfd * 2.0, fiber_mfd * 2.0),
        source_time=source_time,
        direction="+",
        waist_radius=fiber_mfd / 2,
        waist_distance=0.0,
        pol_angle=0.0,
    )

    # Output strip mode monitor
    mode_spec = td.ModeSpec(num_modes=1)
    mode_output = td.ModeMonitor(
        center=(taper_length + wg_extend * 0.5, 0, z0),
        size=(0, 6 * wg_width, 6 * wg_height),
        freqs=freqs,
        mode_spec=mode_spec,
        name="mode_output",
    )

    # Input-side overlap with the same Gaussian profile (sanity check)
    gaussian_in = td.GaussianOverlapMonitor(
        center=(sim_x_min + 1.0, 0, z0),
        size=(0, fiber_mfd * 2.0, fiber_mfd * 2.0),
        freqs=freqs,
        waist_radius=fiber_mfd / 2,
        waist_distance=0.0,
        pol_angle=0.0,
        name="gaussian_in",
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
        sources=[gaussian_src],
        monitors=[mode_output, gaussian_in, field_xy],
        run_time=td.RunTimeSpec(quality_factor=1),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        medium=sio2,
    )

    return sim
