from __future__ import annotations


TEMPLATE = {
    "id": "ridge_waveguide_mode",
    "name": "Ridge Waveguide (MODE)",
    "category": "waveguides",
    "sim_type": "MODE",
    "description": (
        "Ridge waveguide cross-section mode analysis. A rectangular silicon core sits on "
        "top of a SiO2 substrate. Unlike a strip waveguide (fully embedded in cladding), "
        "the ridge waveguide has an explicit substrate below and typically air above. "
        "Solves for guided modes to extract effective index, group index, and mode profiles. "
        "Standard 220 nm SOI platform at telecom C-band."
    ),
    "tags": ["waveguide", "ridge", "mode", "SOI", "effective index", "neff", "cross-section", "substrate"],
    "platform": "SOI",
    "wavelength_range": [1.45, 1.65],
    "parameters": {
        "ridge_width":       {"default": 0.5,   "unit": "um", "label": "Ridge width"},
        "ridge_height":      {"default": 0.22,  "unit": "um", "label": "Ridge height (Si core)"},
        "sub_height":        {"default": 1.0,   "unit": "um", "label": "Substrate height (SiO2)"},
        "wavelength_center": {"default": 1.55,  "unit": "um", "label": "Center wavelength"},
        "wavelength_span":   {"default": 0.2,   "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 21,    "unit": "",   "label": "Number of frequency points"},
        "num_modes":         {"default": 4,     "unit": "",   "label": "Number of modes to solve"},
        "core_n":            {"default": 3.47,  "unit": "",   "label": "Core refractive index (Si)"},
        "sub_n":             {"default": 1.45,  "unit": "",   "label": "Substrate refractive index (SiO2)"},
    },
    "monitors": [],
    "suggested_analyses": [
        "Effective index (n_eff) vs wavelength for each mode — identify TE/TM fundamental and higher-order modes",
        "Mode field profiles (Ex, Ey, Ez) at center wavelength — visualize confinement and substrate leakage",
        "Group index (n_group) vs wavelength — derive from n_eff dispersion",
        "TE/TM polarization fraction — classify modes by dominant field component",
        "Compare with strip waveguide — effect of air cladding vs symmetric SiO2 cladding",
    ],
    "references": [
        "https://flexcompute.com/tidy3d/examples/notebooks/ModeSolver",
    ],
    "notes": (
        "The Si core sits on a SiO2 substrate with air (background) above. The asymmetric "
        "cladding (air top, SiO2 bottom) breaks vertical symmetry compared to a strip waveguide. "
        "Substrate height should be thick enough (>= 1 um) to prevent leakage into the Si handle. "
        "Domain size adapts to ridge dimensions to capture evanescent tails."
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
    ridge_width,
    ridge_height,
    sub_height,
    wavelength_center,
    wavelength_span,
    num_freqs,
    num_modes,
    core_n,
    sub_n,
):
    if isinstance(num_freqs, bool) or not isinstance(num_freqs, int) or num_freqs < 1:
        raise ValueError("num_freqs must be a positive integer.")
    if isinstance(num_modes, bool) or not isinstance(num_modes, int) or num_modes < 1:
        raise ValueError("num_modes must be a positive integer.")
    import numpy as np
    import tidy3d as td

    # Materials
    si = td.Medium(permittivity=core_n**2)
    sio2 = td.Medium(permittivity=sub_n**2)

    # Frequency range
    freq_center = td.C_0 / wavelength_center
    wavelength_start = wavelength_center - wavelength_span / 2
    wavelength_stop = wavelength_center + wavelength_span / 2
    freq_start = td.C_0 / wavelength_stop
    freq_stop = td.C_0 / wavelength_start
    freqs = np.linspace(freq_start, freq_stop, num_freqs)

    # Mode solver domain — cross-section in xz plane, propagation along y
    domain_width = max(3.0, 6 * ridge_width)
    domain_height = max(2.0, sub_height + ridge_height + 1.0)

    # SiO2 substrate — from z=0 downward, extending 10 um beyond domain into PML
    margin = 10
    substrate = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(-domain_width / 2 - margin, -1, -sub_height),
            rmax=(domain_width / 2 + margin, 1, 0),
        ),
        medium=sio2,
    )

    # Si ridge core — sits on top of the substrate (z = 0 to ridge_height)
    ridge = td.Structure(
        geometry=td.Box(
            center=(0, 0, ridge_height / 2),
            size=(ridge_width, td.inf, ridge_height),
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

    # ModeSimulation — 2D cross-section solve (zero size along y = propagation direction)
    # Center at the core midpoint for best mode overlap
    sim = td.ModeSimulation(
        center=(0, 0, ridge_height / 2),
        size=(domain_width, 0, domain_height),
        structures=[substrate, ridge],
        freqs=freqs,
        mode_spec=mode_spec,
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
    )

    return sim
