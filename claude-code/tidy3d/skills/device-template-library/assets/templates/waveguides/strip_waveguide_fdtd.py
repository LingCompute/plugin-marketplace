from __future__ import annotations


TEMPLATE = {
    "id": "strip_waveguide_fdtd",
    "name": "Strip Waveguide (FDTD)",
    "category": "waveguides",
    "sim_type": "FDTD",
    "description": (
        "Straight SOI strip waveguide FDTD simulation to measure mode transmission and "
        "insertion plus numerical loss. Built using the gdstk-based straight_waveguide helper. "
        "Propagation along X, waveguide height in Z. Standard 220 nm SOI at telecom C-band."
    ),
    "tags": ["waveguide", "strip", "FDTD", "SOI", "insertion loss", "transmission", "gdstk"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "wg_width":          {"default": 0.5,   "unit": "um", "label": "Waveguide width"},
        "wg_height":         {"default": 0.22,  "unit": "um", "label": "Waveguide height (Si layer)"},
        "wg_length":         {"default": 10.0,  "unit": "um", "label": "Waveguide length (propagation)"},
        "wavelength_center": {"default": 1.55,  "unit": "um", "label": "Center wavelength"},
        "wavelength_span":   {"default": 0.1,   "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 51,    "unit": "",   "label": "Number of frequency points"},
        "core_n":            {"default": 3.47,  "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":            {"default": 1.45,  "unit": "",   "label": "Cladding refractive index (SiO2)"},
    },
    "monitors": [
        {"name": "mode_input", "type": "ModeMonitor", "purpose": "Input reference mode decomposition"},
        {"name": "mode_output", "type": "ModeMonitor", "purpose": "Output transmission mode decomposition"},
        {"name": "field_xy", "type": "FieldMonitor", "purpose": "Field profile at waveguide plane"},
    ],
    "suggested_analyses": [
        "Fundamental transmission vs wavelength — define P_in = "
        "|mode_input.amps.sel(direction='+', mode_index=0)|^2, then compute "
        "|mode_output.amps.sel(direction='+', mode_index=0)|^2 / P_in",
        "Field profile (Ex, Ey, Ez) at center wavelength — verify mode confinement",
        "Insertion loss (dB) — -10*log10(T) vs wavelength for this fixed length",
        "Higher-order output-mode power — for each n > 0 compute "
        "|mode_output.amps.sel(direction='+', mode_index=n)|^2 / P_in",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/notebooks/PICComponents.html",
        "https://flexcompute.com/tidy3d/examples/notebooks/ModalSourcesMonitors",
    ],
    "notes": (
        "Not a propagation-loss measurement: the media are real and nondispersive and the "
        "guide is uniform over one fixed length, so -10*log10(T) is the insertion and "
        "numerical loss of this setup, not a dB/cm coefficient. For propagation loss, give "
        "the core a lossy medium (complex index) and sweep the guide length. "
        "Uses the gdstk straight_waveguide helper from PIC Components notebook. "
        "Propagation along X, width in Y, height in Z. Mode source and monitors placed "
        "at input and output. run_time uses RunTimeSpec(quality_factor=1) for automatic duration."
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
    wg_length,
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

    # --- PIC Component helper: straight_waveguide ---
    def straight_waveguide(x0, y0, z0, x1, y1, wg_w, wg_t, medium, sidewall_angle=0):
        cell = gdstk.Cell("waveguide")
        path = gdstk.RobustPath((x0, y0), wg_w, layer=1, datatype=0)
        path.segment((x1, y1))
        cell.add(path)
        wg_geo = td.PolySlab.from_gds(
            cell, gds_layer=1, axis=2,
            slab_bounds=(z0 - wg_t / 2, z0 + wg_t / 2),
            sidewall_angle=sidewall_angle,
        )
        return td.Structure(geometry=wg_geo[0], medium=medium)

    # Frequency range
    freq_center = td.C_0 / wavelength_center
    wavelength_start = wavelength_center - wavelength_span / 2
    wavelength_stop = wavelength_center + wavelength_span / 2
    freq_start = td.C_0 / wavelength_stop
    freq_stop = td.C_0 / wavelength_start
    freqs = np.linspace(freq_start, freq_stop, num_freqs)
    fwidth = 0.5 * (freq_stop - freq_start)

    # Waveguide geometry — propagation along X, centered at y=0, core at z=wg_height/2
    # Waveguide extends well beyond the domain so it passes through PML in X
    z0 = wg_height / 2
    wg_extend = 10.0
    waveguide = straight_waveguide(
        x0=-wg_length / 2 - wg_extend, y0=0, z0=z0,
        x1=wg_length / 2 + wg_extend, y1=0,
        wg_w=wg_width, wg_t=wg_height, medium=si,
    )

    # Domain — no padding in X (waveguide extends through PML)
    padding_y = 1.0
    padding_z = 5 * wg_height
    Lx = wg_length
    Ly = wg_width + 2 * padding_y
    Lz = wg_height + 2 * padding_z
    sim_center = (0, 0, z0)

    # Mode source at input (-x side), offset from domain edge to clear PML
    mode_spec = td.ModeSpec(num_modes=1)
    # The monitors need more than the injected mode: `suggested_analyses` asks for
    # higher-order excitation / mode purity, and mode_index > 0 only exists in the
    # recorded data if the monitor solved for it. The source still injects mode 0.
    monitor_mode_spec = td.ModeSpec(num_modes=2)
    monitor_margin = 1.0
    x_src = -wg_length / 2 + monitor_margin
    mode_source = td.ModeSource(
        center=(x_src, 0, z0),
        size=(0, 4 * wg_width, 6 * wg_height),
        source_time=td.GaussianPulse(freq0=freq_center, fwidth=fwidth),
        mode_spec=mode_spec,
        direction="+",
        mode_index=0,
    )

    # Mode monitors — input (reference) and output (transmission)
    mode_input = td.ModeMonitor(
        center=(x_src, 0, z0),
        size=(0, 4 * wg_width, 6 * wg_height),
        freqs=freqs,
        mode_spec=monitor_mode_spec,
        name="mode_input",
    )
    x_out = wg_length / 2 - monitor_margin
    mode_output = td.ModeMonitor(
        center=(x_out, 0, z0),
        size=(0, 4 * wg_width, 6 * wg_height),
        freqs=freqs,
        mode_spec=monitor_mode_spec,
        name="mode_output",
    )

    # Field monitor at waveguide mid-plane (z = z0)
    field_xy = td.FieldMonitor(
        center=(0, 0, z0),
        size=(td.inf, td.inf, 0),
        freqs=[freq_center],
        name="field_xy",
    )

    sim = td.Simulation(
        center=sim_center,
        size=(Lx, Ly, Lz),
        structures=[waveguide],
        sources=[mode_source],
        monitors=[mode_input, mode_output, field_xy],
        run_time=td.RunTimeSpec(quality_factor=1),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        medium=sio2,
    )

    return sim
