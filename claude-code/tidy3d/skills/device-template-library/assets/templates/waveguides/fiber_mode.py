from __future__ import annotations


TEMPLATE = {
    "id": "fiber_mode",
    "name": "Step-Index Fiber (MODE)",
    "category": "waveguides",
    "sim_type": "MODE",
    "description": (
        "Step-index optical fiber cross-section mode analysis. Circular core in a "
        "cladding medium. Solves for guided LP modes across a wavelength range to "
        "extract effective index, group index, and mode field profiles. "
        "Default parameters match SMF-28 single-mode fiber at telecom C-band."
    ),
    "tags": ["fiber", "mode", "step-index", "SMF-28", "effective index", "neff", "circular", "LP modes"],
    "platform": "fiber",
    "wavelength_range": [1.45, 1.65],
    "parameters": {
        "core_radius":       {"default": 4.1,    "unit": "um", "label": "Fiber core radius"},
        "core_n":            {"default": 1.4504,  "unit": "",   "label": "Core refractive index"},
        "clad_n":            {"default": 1.4447,  "unit": "",   "label": "Cladding refractive index"},
        "wavelength_center": {"default": 1.55,    "unit": "um", "label": "Center wavelength"},
        "wavelength_span":   {"default": 0.2,     "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 21,      "unit": "",   "label": "Number of frequency points"},
        "num_modes":         {"default": 6,       "unit": "",   "label": "Number of modes to solve"},
    },
    "monitors": [],
    "suggested_analyses": [
        "Effective index (n_eff) vs wavelength for each LP mode",
        "Mode field profiles (Ex, Ey) at center wavelength — verify Gaussian-like LP01",
        "Group index (n_group) vs wavelength from n_eff dispersion",
        "Mode field diameter (MFD) — 1/e^2 width of fundamental mode",
        "V-number check — V = (2*pi*a/lambda)*sqrt(n_core^2 - n_clad^2), single-mode when V < 2.405",
    ],
    "references": [
        "Corning SMF-28e+ specification sheet",
        "https://flexcompute.com/tidy3d/examples/notebooks/ModeSolver",
    ],
    "notes": (
        "Domain size is 6x core radius to capture evanescent tails in cladding. "
        "For SMF-28 at 1550 nm, V ~ 2.13 so only LP01 is guided. Increase core_radius "
        "or core_n to observe higher-order modes. The mode solver center is at the "
        "fiber axis (origin) for optimal mode overlap."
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
    core_radius,
    core_n,
    clad_n,
    wavelength_center,
    wavelength_span,
    num_freqs,
    num_modes,
):
    if isinstance(num_freqs, bool) or not isinstance(num_freqs, int) or num_freqs < 1:
        raise ValueError("num_freqs must be a positive integer.")
    if isinstance(num_modes, bool) or not isinstance(num_modes, int) or num_modes < 1:
        raise ValueError("num_modes must be a positive integer.")
    import numpy as np
    import tidy3d as td

    core_mat = td.Medium(permittivity=core_n**2)
    clad_mat = td.Medium(permittivity=clad_n**2)

    freq_center = td.C_0 / wavelength_center
    wavelength_start = wavelength_center - wavelength_span / 2
    wavelength_stop = wavelength_center + wavelength_span / 2
    freq_start = td.C_0 / wavelength_stop
    freq_stop = td.C_0 / wavelength_start
    freqs = np.linspace(freq_start, freq_stop, num_freqs)

    domain_size = max(30.0, 6.0 * core_radius)

    core = td.Structure(
        geometry=td.Cylinder(
            center=(0, 0, 0),
            radius=core_radius,
            # A real length along the mode-plane normal: a zero-length core makes the result
            # depend on the grid.
            length=10.0,
            axis=1,
        ),
        medium=core_mat,
    )

    # The mode plane terminates in PEC regardless of the FDTD BoundarySpec; num_pml gives the
    # solver absorbing layers so near-cutoff and substrate-leaky modes are not artificially confined.
    mode_spec = td.ModeSpec(
        num_modes=num_modes,
        num_pml=(12, 12),
    )

    sim = td.ModeSimulation(
        center=(0, 0, 0),
        size=(domain_size, 0, domain_size),
        structures=[core],
        medium=clad_mat,
        freqs=freqs,
        mode_spec=mode_spec,
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
    )

    return sim
