from __future__ import annotations


TEMPLATE = {
    "id": "mmi_1xN_fdtd",
    "name": "1xN MMI Power Splitter (FDTD)",
    "category": "splitters",
    "sim_type": "FDTD",
    "description": (
        "Generic 1xN multimode interference power splitter on SOI. One input waveguide "
        "feeds an MMI section of length set by the N-fold self-imaging condition; N "
        "output waveguides at uniform spacing collect the imaged copies. Linear tapers "
        "join each access waveguide to the MMI. Use this "
        "template for any 1-to-N power split where MMI is appropriate. N=2 reduces "
        "to a classic 1x2 MMI, N=4 gives a 1x4 and N=8 a 1x8; the outputs spread along the multimode axis."
    ),
    "tags": ["MMI", "splitter", "1xN", "FDTD", "SOI", "self-imaging", "power splitter"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "N":                 {"default": 4,     "unit": "",   "label": "Number of output ports"},
        "wg_width":          {"default": 0.5,   "unit": "um", "label": "Access waveguide width"},
        "wg_height":         {"default": 0.22,  "unit": "um", "label": "Waveguide height (Si layer)"},
        "mmi_width":         {"default": 6.0,   "unit": "um", "label": "MMI region width"},
        "mmi_length":        {"default": 0.0,   "unit": "um", "label": "MMI length (0 = analytic estimate, see analytic_length)"},
        "output_separation": {"default": 1.5,   "unit": "um", "label": "Output port lateral spacing"},
        "taper_width":       {"default": 1.0,   "unit": "um", "label": "Taper width at the MMI face (wider than wg_width)"},
        "taper_length":      {"default": 5.0,   "unit": "um", "label": "Length of each linear taper (0 = no taper)"},
        "wavelength_center": {"default": 1.55,  "unit": "um", "label": "Center wavelength"},
        "wavelength_span":   {"default": 0.1,   "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 51,    "unit": "",   "label": "Number of frequency points"},
        "core_n":             {"default": 3.48, "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":             {"default": 1.44, "unit": "",   "label": "Cladding refractive index (SiO2)"},
    },
    "monitors": [
        {"name": "mode_in", "type": "ModeMonitor", "purpose": "Input guide between source and taper; direction '-' is the light reflected back"},
        {"name": "mode_out_{i}", "type": "ModeMonitor", "purpose": "Per-output-port mode amplitude — uniformity check"},
        {"name": "field_xy", "type": "FieldMonitor", "purpose": "Field at waveguide plane to inspect self-imaging"},
    ],
    "suggested_analyses": [
        "Per-port transmission vs wavelength: |mode_out_i.amps.sel(direction='+', mode_index=0)|^2 — splitting uniformity",
        "Total transmitted power — overall insertion loss",
        "Reflection into the input guide: |mode_in.amps.sel(direction='-', mode_index=0)|^2",
        "Imbalance = (max - min) / mean across ports",
        "Fine-tuning, only when the user asks for it after the first result: a billed cloud mode solve "
        "(mmi_mode_simulation(**params), then length_from_modes(n0, n1, N, wavelength)), or a billed FDTD "
        "sweep of mmi_length from about 0.9x to 1.0x of the default length",
        "Field map in MMI region — count the self-imaged spots at L_mmi",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/notebooks/MMI1x4.html",
        "Soldano, L. B. and Pennings, E. C. M., J. Lightwave Technol. 13, 615 (1995) — MMI self-imaging theory.",
    ],
    "notes": (
        "Self-imaging: the MMI guides several modes; they interfere and form images of the input. "
        "L_pi = lambda / (2 (n_eff0 - n_eff1)) is the beat length of the two lowest modes, and a "
        "centre-fed 1xN splitter forms N images at L = 3 L_pi / (4N). "
        "Default length: mmi_length = 0 uses analytic_length(), free: the effective index n_r of "
        "the Si slab (1D slab equation, TE) and the effective width "
        "W_e = W + (lambda/pi) (n_c/n_r)^2 (n_r^2 - n_c^2)^(-1/2) give L_pi = 4 n_r W_e^2 / (3 lambda) "
        "(Soldano). Build and show the device at this length first, with no extra billed step. In the "
        "follow-up suggestions, offer to fine-tune the length. Only when the user wants it, list the "
        "options with their costs, each run after its own estimate and consent: (a) the free closed-form "
        "estimate, already used; (b) a billed cloud mode solve of the MMI cross-section, "
        "ms = mmi_mode_simulation(**params) (about 0.005 FC for the cross-sections below), then "
        "n = data.modes.n_eff.isel(f=0).values, L = length_from_modes(n[0], n[1], N, wavelength_center), "
        "build(mmi_length=L, ...): within a few percent of (a); (c) a billed FDTD sweep of mmi_length "
        "from about 0.9x to 1.0x, one FDTD run per point: a modal estimate (W = 3 um and 6 um, 1 um "
        "taper ends) puts the best length about 6 % below 3 L_pi / (4N). "
        "Tapers: each access guide widens linearly from wg_width to taper_width over taper_length "
        "at the MMI face; taper_length = 0 means no taper. Without tapers the bare MMI end faces reflect light back into the device "
        "and the spectrum ripples. Outputs are placed at y = (i - (N-1)/2) * output_separation for "
        "i in 0..N-1; the images of a centre-fed MMI sit at a spacing of about W_e / N. "
        "mode_in sits between the source and the input taper: its direction '-' amplitude is the "
        "reflection. Run time: RunTimeSpec(quality_factor=5) with shutoff 1e-5, so the fields "
        "decay before the run ends; the run stops early at the shutoff and is billed for the steps "
        "it ran. The PML covers all faces and every access guide runs through it. "
        "Flexcompute reference simulation (tidy3d 2.12.0): N=2, mmi_width=3, "
        "mmi_length=8.321 um from the cloud mode solve (n_eff0 2.8367, n_eff1 2.8018; "
        "analytic_length gives 8.56 um), default tapers: transmission 0.462 per port at 1550 nm "
        "(0.34 dB excess loss, balanced), 0.857-0.974 in total over 1.50-1.60 um, reflection "
        "1.1e-4 at 1550 nm (at most 5.8e-4 over the band); the run stopped at the shutoff after 32 % "
        "of run_time (field decay 8.6e-6). The spectrum is smooth: within 0.9 % peak to peak of a "
        "quadratic trend, where the untapered, 10.1 um long version rippled with a 20 nm period. "
        "For the default 1x4 (mmi_width=6) the cloud mode solve gives 16.63 um and analytic_length "
        "16.84 um."
    ),
}


def _default_parameters() -> dict[str, object]:
    return {
        name: parameter["default"]
        for name, parameter in TEMPLATE["parameters"].items()
    }


def _values(params: dict[str, object]) -> dict[str, object]:
    values = _default_parameters()
    unexpected = sorted(set(params) - set(values))
    if unexpected:
        raise ValueError(f"Unknown template parameter(s): {', '.join(unexpected)}")
    values.update(params)
    return values


def build(**params):
    """Build the Tidy3D object described by this template."""
    return _build(**_values(params))


def _slab_te_index(core_n, clad_n, thickness, wavelength):
    """Effective index of the fundamental TE mode of a symmetric slab (E parallel to the slab).

    Solves u tan(u) = sqrt(V^2 - u^2) by bisection, with u = kappa * t / 2 and
    V = (pi t / lambda) sqrt(core_n^2 - clad_n^2). The fundamental mode always exists.
    """
    import math

    k0 = 2 * math.pi / wavelength
    v = 0.5 * k0 * thickness * math.sqrt(core_n**2 - clad_n**2)
    low, high = 0.0, min(v, 0.5 * math.pi) * (1 - 1e-12)
    for _ in range(200):
        u = 0.5 * (low + high)
        if u * math.tan(u) - math.sqrt(max(v * v - u * u, 0.0)) > 0:
            high = u
        else:
            low = u
    kappa = 2 * u / thickness
    return math.sqrt(core_n**2 - (kappa / k0) ** 2)


def analytic_length(**params):
    """Free estimate of the self-imaging length (no solver).

    Returns {"n_slab", "width_eff", "L_pi", "mmi_length"} in um. n_slab is the TE index of the
    Si slab; width_eff is the effective MMI width for the in-plane (quasi-TE) polarisation.
    """
    import math

    v = _values(params)
    lam, n_c = v["wavelength_center"], v["clad_n"]
    n_r = _slab_te_index(v["core_n"], n_c, v["wg_height"], lam)
    # Soldano: sigma = 1 for E normal to the MMI side walls (the in-plane, quasi-TE mode).
    width_eff = v["mmi_width"] + (lam / math.pi) * (n_c / n_r) ** 2 / math.sqrt(n_r**2 - n_c**2)
    l_pi = 4 * n_r * width_eff**2 / (3 * lam)
    return {"n_slab": n_r, "width_eff": width_eff, "L_pi": l_pi, "mmi_length": 3 * l_pi / (4 * v["N"])}


def length_from_modes(n_eff0, n_eff1, N, wavelength):
    """Centre-fed 1xN self-imaging length (um) from the two lowest TE modes of the MMI section."""
    l_pi = wavelength / (2 * (float(n_eff0) - float(n_eff1)))
    return 3 * l_pi / (4 * N)


def mmi_mode_simulation(**params):
    """ModeSimulation of the MMI cross-section (y-z plane, propagation along x).

    Billed when run in the cloud (estimate and consent first). Four modes; the TE modes (E mostly
    along y, the in-plane polarisation) come first, by decreasing n_eff, so modes 0 and 1 give
    L_pi. Read them with data.modes.n_eff.isel(f=0).values.
    """
    import tidy3d as td

    v = _values(params)
    si = td.Medium(permittivity=v["core_n"] ** 2)
    sio2 = td.Medium(permittivity=v["clad_n"] ** 2)
    section = td.Structure(
        geometry=td.Box(center=(0, 0, 0), size=(td.inf, v["mmi_width"], v["wg_height"])),
        medium=si,
        name="mmi_section",
    )
    return td.ModeSimulation(
        center=(0, 0, 0),
        size=(0, v["mmi_width"] + 3.0, v["wg_height"] + 2.0),
        structures=[section],
        medium=sio2,
        freqs=[td.C_0 / v["wavelength_center"]],
        mode_spec=td.ModeSpec(
            num_modes=4,
            target_neff=v["core_n"],
            precision="double",
            sort_spec=td.ModeSortSpec(filter_key="TE_fraction", filter_reference=0.5, filter_order="over"),
        ),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=30, wavelength=v["wavelength_center"]),
    )


def _build(
    *,
    N,
    wg_width,
    wg_height,
    mmi_width,
    mmi_length,
    output_separation,
    taper_width,
    taper_length,
    wavelength_center,
    wavelength_span,
    num_freqs,
    core_n,
    clad_n,
):
    if isinstance(N, bool) or not isinstance(N, int) or N < 1:
        raise ValueError("N must be a positive integer.")
    if taper_length < 0:
        raise ValueError("taper_length must be zero or positive.")
    # No taper has one spelling, taper_length = 0; taper_width is then not used.
    if taper_length > 0 and not wg_width < taper_width <= mmi_width:
        raise ValueError(
            "taper_width must be wider than wg_width and at most mmi_width; for no taper, set taper_length=0."
        )
    if taper_length > 0 and N > 1 and taper_width >= output_separation:
        raise ValueError("taper_width must be smaller than output_separation, or the output tapers touch.")
    output_ys = [(i - (N - 1) / 2) * output_separation for i in range(N)]
    port_width = taper_width if taper_length > 0 else wg_width
    if max(abs(y) for y in output_ys) + port_width / 2 > mmi_width / 2:
        raise ValueError("The outer output ports run past the MMI edge: reduce output_separation or taper_width.")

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
    z_min, z_max = z0 - wg_height / 2, z0 + wg_height / 2
    io_length = 2.0  # straight access guide between the taper and the source or monitor region
    wg_extend = 3.0  # source and output monitors sit in the middle of this last stretch
    # The I/O waveguides run this far past the domain faces, through the PML,
    # so the guided mode leaves the domain without meeting a waveguide end.
    pml_overlap = 2.0

    if mmi_length == 0.0:
        mmi_length_eff = analytic_length(
            N=N, wg_height=wg_height, mmi_width=mmi_width,
            wavelength_center=wavelength_center, core_n=core_n, clad_n=clad_n,
        )["mmi_length"]
    else:
        mmi_length_eff = mmi_length

    x_mmi = mmi_length_eff / 2
    x_port = x_mmi + taper_length  # where each straight access guide meets its taper
    port_length = taper_length + io_length + wg_extend
    x_face = x_mmi + port_length

    mmi_section = td.Structure(
        geometry=td.Box(center=(0, 0, z0), size=(mmi_length_eff, mmi_width, wg_height)),
        medium=si,
        name="mmi",
    )

    def straight(x0, x1, y):
        return td.Box.from_bounds(rmin=(x0, y - wg_width / 2, z_min), rmax=(x1, y + wg_width / 2, z_max))

    def taper(x_narrow, x_wide, y):
        vertices = [
            (x_narrow, y - wg_width / 2), (x_wide, y - taper_width / 2),
            (x_wide, y + taper_width / 2), (x_narrow, y + wg_width / 2),
        ]
        return td.PolySlab(vertices=vertices, axis=2, slab_bounds=(z_min, z_max))

    structures = [
        td.Structure(geometry=straight(-x_face - pml_overlap, -x_port, 0.0), medium=si, name="input"),
    ]
    if taper_length > 0:
        structures.append(td.Structure(geometry=taper(-x_port, -x_mmi, 0.0), medium=si, name="input_taper"))
    structures.append(mmi_section)
    for i, y in enumerate(output_ys):
        if taper_length > 0:
            structures.append(td.Structure(geometry=taper(x_port, x_mmi, y), medium=si, name=f"output_taper_{i}"))
        structures.append(
            td.Structure(geometry=straight(x_port, x_face + pml_overlap, y), medium=si, name=f"output_{i}")
        )

    total_length = 2 * x_face
    total_width = mmi_width + 4.0
    sim_size = (total_length, total_width, 2.0)

    mode_spec = td.ModeSpec(num_modes=1)

    x_src = -(x_port + io_length + wg_extend * 0.5)
    mode_source = td.ModeSource(
        center=(x_src, 0, z0),
        size=(0, 6 * wg_width, 6 * wg_height),
        source_time=td.GaussianPulse(freq0=freq_center, fwidth=fwidth),
        direction="+",
        mode_spec=mode_spec,
        mode_index=0,
    )

    # Between the source and the input taper: '+' is the injected mode, '-' the reflection.
    input_monitor = td.ModeMonitor(
        center=(x_src + 1.0, 0, z0),
        size=(0, 3 * wg_width, 6 * wg_height),
        freqs=freqs,
        mode_spec=mode_spec,
        name="mode_in",
    )

    x_mon_out = x_port + io_length + wg_extend * 0.5
    # Three waveguide widths wide, so each output window holds its own guide only.
    output_monitors = [
        td.ModeMonitor(
            center=(x_mon_out, y, z0),
            size=(0, 3 * wg_width, 6 * wg_height),
            freqs=freqs,
            mode_spec=mode_spec,
            name=f"mode_out_{i}",
        )
        for i, y in enumerate(output_ys)
    ]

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
        monitors=[input_monitor] + output_monitors + [field_xy],
        # Long enough for the fields to decay; the shutoff ends the run early, and the
        # billed cost follows the steps that ran.
        run_time=td.RunTimeSpec(quality_factor=5),
        shutoff=1e-5,
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        medium=sio2,
    )

    return sim
