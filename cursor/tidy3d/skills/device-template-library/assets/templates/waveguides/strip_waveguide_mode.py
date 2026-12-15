from __future__ import annotations


TEMPLATE = {
    "id": "strip_waveguide_mode",
    "name": "Strip Waveguide (MODE)",
    "category": "waveguides",
    "sim_type": "MODE",
    "description": (
        "SOI strip waveguide cross-section mode analysis. Solves for guided modes "
        "across a wavelength range to extract effective index, group index, and "
        "mode field profiles. Standard 220 nm SOI platform at telecom C-band."
    ),
    "tags": ["waveguide", "strip", "mode", "SOI", "effective index", "neff", "cross-section"],
    "platform": "SOI",
    "wavelength_range": [1.45, 1.65],
    "parameters": {
        "wg_width":          {"default": 0.5,   "unit": "um", "label": "Waveguide width"},
        "wg_height":         {"default": 0.22,  "unit": "um", "label": "Waveguide height (Si layer)"},
        "wavelength_center": {"default": 1.55,  "unit": "um", "label": "Center wavelength"},
        "wavelength_span":   {"default": 0.2,   "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 21,    "unit": "",   "label": "Number of frequency points"},
        "num_modes":         {"default": 4,     "unit": "",   "label": "Number of modes to solve"},
        "core_n":            {"default": 3.47,  "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":            {"default": 1.45,  "unit": "",   "label": "Cladding refractive index (SiO2)"},
    },
    "monitors": [],
    "suggested_analyses": [
        "Effective index (n_eff) vs wavelength for each mode — identify TE/TM fundamental and higher-order modes",
        "Mode field profiles (Ex, Ey, Ez) at center wavelength — visualize confinement",
        "Group index (n_group) vs wavelength — derive from n_eff dispersion",
        "TE/TM polarization fraction — classify modes by dominant field component",
    ],
    "references": [
        "https://flexcompute.com/tidy3d/examples/notebooks/ModeSolver",
    ],
    "notes": (
        "The domain size (3 x 2 um) provides sufficient space for evanescent tails. "
        "For narrow waveguides (< 0.35 um), the fundamental TE mode may be weakly guided — "
        "check that n_eff > n_clad. For bent waveguides, add bend_radius and bend_axis to ModeSpec. "
        "The mode solver center is at the waveguide core center (z = wg_height/2) for optimal mode overlap."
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
    wavelength_center,
    wavelength_span,
    num_freqs,
    num_modes,
    core_n,
    clad_n,
):
    if isinstance(num_freqs, bool) or not isinstance(num_freqs, int) or num_freqs < 1:
        raise ValueError("num_freqs must be a positive integer.")
    if isinstance(num_modes, bool) or not isinstance(num_modes, int) or num_modes < 1:
        raise ValueError("num_modes must be a positive integer.")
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

    # Mode solver domain — cross-section in xz plane, propagation along y
    domain_width = max(3.0, 6 * wg_width)
    domain_height = max(2.0, 10 * wg_height)

    # Waveguide core — extends infinitely along propagation (y)
    waveguide = td.Structure(
        geometry=td.Box(
            center=(0, 0, wg_height / 2),
            size=(wg_width, td.inf, wg_height),
        ),
        medium=si,
    )

    # Mode specification
    # The mode plane terminates in PEC regardless of the FDTD BoundarySpec; num_pml gives the
    # solver absorbing layers so near-cutoff and substrate-leaky modes are not artificially confined.
    mode_spec = td.ModeSpec(
        num_modes=num_modes,
        num_pml=(12, 12),
    )

    # ModeSimulation — 2D cross-section solve (zero size along y)
    sim = td.ModeSimulation(
        center=(0, 0, wg_height / 2),
        size=(domain_width, 0, domain_height),
        structures=[waveguide],
        medium=sio2,
        freqs=freqs,
        mode_spec=mode_spec,
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
    )

    return sim
