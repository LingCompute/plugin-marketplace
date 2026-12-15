from __future__ import annotations


TEMPLATE = {
    "id": "rib_waveguide_mode",
    "name": "Rib Waveguide (MODE)",
    "category": "waveguides",
    "sim_type": "MODE",
    "description": (
        "SOI rib waveguide cross-section mode analysis. A rib waveguide has a partially "
        "etched slab (unlike a strip waveguide which is fully etched). The cross-section "
        "consists of a slab layer (full width, partial height) and a rib on top (narrower, "
        "remaining height). Solves for guided modes to extract effective index, group index, "
        "and mode field profiles. Standard 220 nm SOI platform at telecom C-band."
    ),
    "tags": ["waveguide", "rib", "mode", "SOI", "effective index", "neff", "cross-section", "partial etch"],
    "platform": "SOI",
    "wavelength_range": [1.45, 1.65],
    "parameters": {
        "rib_width":         {"default": 0.5,   "unit": "um", "label": "Rib width"},
        "total_height":      {"default": 0.22, "unit": "um", "label": "Total Si layer height"},
        "slab_height":       {"default": 0.09, "unit": "um", "label": "Slab height (unetched slab)"},
        "wavelength_center": {"default": 1.55, "unit": "um", "label": "Center wavelength"},
        "wavelength_span":   {"default": 0.2,  "unit": "um", "label": "Wavelength span"},
        "num_freqs":         {"default": 21,   "unit": "",   "label": "Number of frequency points"},
        "num_modes":         {"default": 4,    "unit": "",   "label": "Number of modes to solve"},
        "core_n":            {"default": 3.47,  "unit": "",   "label": "Core refractive index (Si)"},
        "clad_n":            {"default": 1.45,  "unit": "",   "label": "Cladding refractive index (SiO2)"},
    },
    "monitors": [],
    "suggested_analyses": [
        "Effective index (n_eff) vs wavelength for each mode — identify TE/TM fundamental and higher-order modes",
        "Mode field profiles (Ex, Ey, Ez) at center wavelength — visualize confinement in rib vs slab",
        "Group index (n_group) vs wavelength — derive from n_eff dispersion",
        "TE/TM polarization fraction — classify modes by dominant field component",
        "Compare confinement factor between rib and strip waveguide at same total height",
    ],
    "references": [
        "https://flexcompute.com/tidy3d/examples/notebooks/ModeSolver",
    ],
    "notes": (
        "The domain size (3 x 2 um) accommodates evanescent tails. Rib waveguides have lower "
        "confinement than strip waveguides at the same rib width due to the slab layer. "
        "Ensure slab_height < total_height; typical SOI: 220 nm total, ~90 nm slab. "
        "Do NOT use filter_pol in ModeSpec — use symmetry instead."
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
    rib_width,
    total_height,
    slab_height,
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
    domain_width = max(3.0, 6 * rib_width)
    domain_height = max(2.0, 10 * total_height)

    # Slab layer — full width, partial height (z=0 to slab_height)
    slab = td.Structure(
        geometry=td.Box(
            center=(0, 0, slab_height / 2),
            size=(domain_width + 1.0, td.inf, slab_height),
        ),
        medium=si,
    )

    # Rib on top of slab — narrower, remaining height (z=slab_height to total_height)
    rib_height = total_height - slab_height
    rib = td.Structure(
        geometry=td.Box(
            center=(0, 0, slab_height + rib_height / 2),
            size=(rib_width, td.inf, rib_height),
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
    sim = td.ModeSimulation(
        center=(0, 0, total_height / 2),
        size=(domain_width, 0, domain_height),
        structures=[slab, rib],
        medium=sio2,
        freqs=freqs,
        mode_spec=mode_spec,
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=20, wavelength=wavelength_start),
    )

    return sim
