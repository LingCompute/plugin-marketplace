from __future__ import annotations


TEMPLATE = {
    "id": "psr_fdtd",
    "name": "Bi-level Taper Polarization Splitter-Rotator (FDTD)",
    "category": "polarization",
    "sim_type": "FDTD",
    "description": (
        "Broadband polarization splitter-rotator (PSR) on SOI. A bi-level taper, a "
        "partially etched slab beside the input waveguide, breaks the vertical symmetry "
        "and converts the input TM0 mode into TE1. A long adiabatic coupler then moves "
        "the TE1 light into the bottom waveguide as TE0, while an input TE0 stays in "
        "the top waveguide. Circular-arc S-bends separate the two outputs. "
        "Propagation along X, height in Z."
    ),
    "tags": ["PSR", "polarization", "splitter", "rotator", "FDTD", "SOI", "bi-level taper",
             "adiabatic coupler", "broadband", "gdstk"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.58],
    "parameters": {
        "wg_width_input":     {"default": 0.45,  "unit": "um",  "label": "Input waveguide width"},
        "taper_width_mid":    {"default": 0.55,  "unit": "um",  "label": "Waveguide width at the middle of the bi-level taper"},
        "slab_width_max":     {"default": 1.55,  "unit": "um",  "label": "Widest part of the partially etched slab"},
        "taper_width_out":    {"default": 0.85,  "unit": "um",  "label": "Waveguide width at the end of the bi-level taper"},
        "bottom_width_start": {"default": 0.2,   "unit": "um",  "label": "Bottom waveguide width at the start of the coupler"},
        "top_width_out":      {"default": 0.65,  "unit": "um",  "label": "Top waveguide width at the end of the coupler"},
        "bottom_width_out":   {"default": 0.5,   "unit": "um",  "label": "Bottom waveguide width at the end of the coupler"},
        "gap":                {"default": 0.2,   "unit": "um",  "label": "Adiabatic-coupler gap"},
        "taper_length":       {"default": 100.0, "unit": "um",  "label": "Bi-level taper length"},
        "straight_length":    {"default": 5.0,   "unit": "um",  "label": "Straight section between the taper and the coupler"},
        "coupler_length":     {"default": 300.0, "unit": "um",  "label": "Adiabatic-coupler length"},
        "top_straight_length":{"default": 30.0,  "unit": "um",  "label": "Top waveguide section after the coupler, before its S-bend"},
        "bend_radius":        {"default": 300.0, "unit": "um",  "label": "S-bend arc radius"},
        "bend_angle":         {"default": 6.0,   "unit": "deg", "label": "S-bend arc angle"},
        "wg_height":          {"default": 0.22,  "unit": "um",  "label": "Silicon layer thickness"},
        "slab_height":        {"default": 0.09,  "unit": "um",  "label": "Partially etched slab thickness"},
        "sidewall_angle":     {"default": 10.0,  "unit": "deg", "label": "Sidewall angle"},
        "wavelength_center":  {"default": 1.54,  "unit": "um",  "label": "Center wavelength"},
        "wavelength_span":    {"default": 0.08,  "unit": "um",  "label": "Wavelength span"},
        "num_freqs":          {"default": 101,   "unit": "",    "label": "Number of frequency points"},
        "core_n":             {"default": 3.47,  "unit": "",    "label": "Core refractive index (Si)"},
        "clad_n":             {"default": 1.44,  "unit": "",    "label": "Cladding refractive index (SiO2)"},
    },
    "monitors": [
        {"name": "mode_top_te",    "type": "ModeMonitor", "purpose": "Top (bar) output, TE-dominant mode: an input TE0 arrives here"},
        {"name": "mode_top_tm",    "type": "ModeMonitor", "purpose": "Top (bar) output, TM-dominant mode: leakage"},
        {"name": "mode_bottom_te", "type": "ModeMonitor", "purpose": "Bottom (cross) output, TE-dominant mode: an input TM0 arrives here, rotated"},
        {"name": "mode_bottom_tm", "type": "ModeMonitor", "purpose": "Bottom (cross) output, TM-dominant mode: leakage"},
        {"name": "field_xy",       "type": "FieldMonitor", "purpose": "Field in the partially etched slab plane, over the whole device"},
    ],
    "suggested_analyses": [
        "TE0 input: top TE transmission (should be near 0 dB) and bottom TE crosstalk",
        "TM0 input (mode_index=1): bottom TE transmission (rotated) and top TM leakage",
        "PER (polarization extinction ratio) and IL (insertion loss) per port over 1.50-1.58 um",
        "Mode evolution along x with the local mode solver: TM0 -> TE1 in the taper, TE1 -> TE0 across the coupler",
        "Field |E|^2 in field_xy for both inputs",
    ],
    "references": [
        "https://www.flexcompute.com/tidy3d/examples/notebooks/BilevelPSR/",
        "https://doi.org/10.1364/OE.22.003777",
    ],
    "notes": (
        "Based on the Tidy3D broadband bi-level taper PSR example (Sacher et al., Opt. Express 22, "
        "3777 (2014)). The device is over 0.5 mm long, so a run is large: the example reports about "
        "30 FlexCredits for its two runs (TE and TM input). Estimate the cost before running. "
        "Run twice, once with the source mode_index=0 (TE0) and once with mode_index=1 (TM0), to "
        "fill the polarization transfer matrix. Each output monitor keeps only its named polarization. "
        "The grid uses 12 steps per wavelength, as in the example. Both waveguides run far past the "
        "domain faces, through the PML, and the S-bends put each output in its own monitor window."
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
    wg_width_input,
    taper_width_mid,
    slab_width_max,
    taper_width_out,
    bottom_width_start,
    top_width_out,
    bottom_width_out,
    gap,
    taper_length,
    straight_length,
    coupler_length,
    top_straight_length,
    bend_radius,
    bend_angle,
    wg_height,
    slab_height,
    sidewall_angle,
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
    freqs = td.C_0 / np.linspace(wavelength_start, wavelength_stop, num_freqs)
    # From the wavelength range, not from freqs, so one frequency point still gives a pulse.
    fwidth = 0.4 * (td.C_0 / wavelength_start - td.C_0 / wavelength_stop)

    theta = np.radians(bend_angle)
    sidewall = np.radians(sidewall_angle)
    # The waveguides run this far along x, far past the domain faces and through the PML.
    inf_eff = 1e5

    # Bi-level taper: the partially etched slab widens beside the waveguide, then narrows.
    slab = td.Structure(
        geometry=td.PolySlab(
            vertices=[
                (0, wg_width_input / 2),
                (taper_length / 2, slab_width_max / 2),
                (taper_length, taper_width_out / 2),
                (taper_length, -taper_width_out / 2),
                (taper_length / 2, -slab_width_max / 2),
                (0, -wg_width_input / 2),
            ],
            axis=2,
            slab_bounds=(0, slab_height),
            sidewall_angle=sidewall,
        ),
        medium=si,
        name="partially_etched_slab",
    )

    x_coupler = taper_length + straight_length  # start of the adiabatic coupler
    x_coupler_end = x_coupler + coupler_length

    # Top waveguide: input, taper, straight, coupler (its lower edge stays put, so the gap stays
    # constant), a straight section, then an S-bend up and out through the PML.
    top_path = gdstk.RobustPath((-inf_eff, 0), wg_width_input, layer=1, datatype=0)
    top_path.horizontal(0)
    top_path.horizontal(taper_length / 2, taper_width_mid)
    top_path.horizontal(taper_length, taper_width_out)
    top_path.horizontal(x_coupler)
    top_path.segment((x_coupler_end, (top_width_out - taper_width_out) / 2), top_width_out)
    top_path.horizontal(x_coupler_end + top_straight_length)
    top_path.arc(bend_radius, -np.pi / 2, -np.pi / 2 + theta)
    top_path.arc(bend_radius, np.pi / 2 + theta, np.pi / 2)
    top_path.horizontal(inf_eff)

    # Bottom waveguide: starts narrow beside the top one at the coupler, widens at a constant gap,
    # then bends down and out through the PML.
    bottom_path = gdstk.RobustPath(
        (x_coupler, -(bottom_width_start + taper_width_out + 2 * gap) / 2),
        bottom_width_start, layer=1, datatype=0,
    )
    bottom_path.segment(
        (x_coupler_end, -(taper_width_out + 2 * gap + bottom_width_out) / 2), bottom_width_out
    )
    bottom_path.arc(bend_radius, np.pi / 2, np.pi / 2 - theta)
    bottom_path.arc(bend_radius, -np.pi / 2 - theta, -np.pi / 2)
    bottom_path.horizontal(inf_eff)

    def waveguide(path, name):
        cell = gdstk.Cell(name)
        cell.add(path)
        (geometry,) = td.PolySlab.from_gds(
            cell, gds_layer=1, axis=2, slab_bounds=(0, wg_height), sidewall_angle=sidewall
        )
        return td.Structure(geometry=geometry, medium=si, name=name)

    top_wg = waveguide(top_path, "top_waveguide")
    bottom_wg = waveguide(bottom_path, "bottom_waveguide")

    # Output positions after the S-bends (each bend is two arcs of radius R and angle theta).
    bend_length = 2 * bend_radius * np.sin(theta)
    bend_offset = 2 * bend_radius * (1 - np.cos(theta))
    y_top = (top_width_out - taper_width_out) / 2 + bend_offset
    y_bottom = -(taper_width_out + 2 * gap + bottom_width_out) / 2 - bend_offset
    x_out = x_coupler_end + top_straight_length + bend_length  # the later of the two bends

    x_min, x_max = -5.0, x_out + 7.0
    y_min, y_max = y_bottom - 1.8, y_top + 1.8
    z_c = wg_height / 2
    sim_size = (x_max - x_min, y_max - y_min, 9 * wg_height)
    sim_center = ((x_min + x_max) / 2, (y_min + y_max) / 2, z_c)

    port_size = (0, 4 * wg_width_input, 6 * wg_height)
    mode_source = td.ModeSource(
        center=(-wavelength_center / 2, 0, z_c),
        size=port_size,
        source_time=td.GaussianPulse(freq0=freq_center, fwidth=fwidth),
        direction="+",
        mode_spec=td.ModeSpec(num_modes=2, target_neff=core_n),
        mode_index=0,  # TE0; set 1 for TM0
    )

    # Solve three modes at each output and keep the one with the named polarization, so a wider
    # output that also guides TE1 cannot take the TM slot.
    def output_spec(key):
        return td.ModeSpec(
            num_modes=3,
            target_neff=core_n,
            sort_spec=td.ModeSortSpec(
                filter_key=key, filter_reference=0.5, filter_order="over", keep_modes=1
            ),
        )

    x_mon = x_max - wavelength_center
    monitors = [
        td.ModeMonitor(
            center=(x_mon, y, z_c), size=port_size, freqs=freqs, mode_spec=output_spec(key), name=name
        )
        for name, y, key in (
            ("mode_top_te", y_top, "TE_fraction"),
            ("mode_top_tm", y_top, "TM_fraction"),
            ("mode_bottom_te", y_bottom, "TE_fraction"),
            ("mode_bottom_tm", y_bottom, "TM_fraction"),
        )
    ]
    field_xy = td.FieldMonitor(
        center=(0, 0, slab_height),
        size=(td.inf, td.inf, 0),
        freqs=[freq_center],
        interval_space=(2, 2, 1),
        name="field_xy",
    )

    return td.Simulation(
        center=sim_center,
        size=sim_size,
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=12, wavelength=wavelength_center),
        structures=[slab, top_wg, bottom_wg],
        sources=[mode_source],
        monitors=[*monitors, field_xy],
        run_time=15e-12,
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        medium=sio2,
    )
