from __future__ import annotations


TEMPLATE = {
    "id": "metal_heater_phase_shifter",
    "name": "Metal-Heater Thermo-Optic Phase Shifter (HEAT + mode)",
    "category": "active_devices",
    "sim_type": "HEAT_CHARGE",
    "description": (
        "Steady 2D heat solve of a TiN heater above an SOI strip waveguide, on the "
        "MetalHeaterPhaseShifter stack: a Si wafer held at ambient temperature, a 2 um buried "
        "oxide, the strip core, and the heater embedded in the top oxide. The optical stage "
        "turns the temperature into an index change of Si and SiO2, solves the mode (cloud batch by default) "
        "on a pinned grid, and gives delta n_eff, the phase over the heater length and the "
        "heater power for a pi phase shift (P_pi)."
    ),
    "tags": ["thermal", "thermo-optic", "phase shifter", "heater", "HEAT_CHARGE", "TCAD", "SOI", "active"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "wavelength":           {"default": 1.55,   "unit": "um",        "label": "Optical wavelength of the mode solve"},
        "wg_width":             {"default": 0.5,    "unit": "um",        "label": "Strip core width"},
        "wg_height":            {"default": 0.22,   "unit": "um",        "label": "Strip core height (Si layer)"},
        "box_thickness":        {"default": 2.0,    "unit": "um",        "label": "Buried oxide between wafer and core"},
        "cladding_thickness":   {"default": 2.58,   "unit": "um",        "label": "Top oxide above the core top"},
        "cladding_gap":         {"default": 2.0,    "unit": "um",        "label": "Oxide between core top and heater bottom"},
        "heater_width":         {"default": 2.0,    "unit": "um",        "label": "Heater width"},
        "heater_thickness":     {"default": 0.14,   "unit": "um",        "label": "Heater thickness"},
        "heater_length":        {"default": 100.0,  "unit": "um",        "label": "Heater length along the waveguide (sets power per length)"},
        "heater_power":         {"default": 0.015,  "unit": "W",         "label": "Total heater power in the heat solve"},
        "optical_powers":       {"default": [0.0, 0.0075, 0.015], "unit": "W", "label": "Heater powers for the optical stage (0 = reference)"},
        "wafer_thickness":      {"default": 0.5,    "unit": "um",        "label": "Si wafer kept in the domain; its bottom is the heat sink"},
        "domain_width":         {"default": 16.0,   "unit": "um",        "label": "Heat-domain width (x)"},
        "ambient_temperature":  {"default": 300.0,  "unit": "K",         "label": "Heat-sink and ambient temperature"},
        "top_transfer_coeff":   {"default": 10.0,   "unit": "W/(m^2*K)", "label": "Convection coefficient at the top oxide surface"},
        "k_si":                 {"default": 148.0,  "unit": "W/(m*K)",   "label": "Si thermal conductivity (SI units; converted)"},
        "k_sio2":               {"default": 1.38,   "unit": "W/(m*K)",   "label": "SiO2 thermal conductivity (SI units; converted)"},
        "k_metal":              {"default": 28.0,   "unit": "W/(m*K)",   "label": "Heater (TiN) thermal conductivity (SI units; converted)"},
        "n_si":                 {"default": 3.48,   "unit": "",          "label": "Si refractive index at the wavelength"},
        "n_sio2":               {"default": 1.444,  "unit": "",          "label": "SiO2 refractive index at the wavelength"},
        "dn_dT_si":             {"default": 1.8e-4, "unit": "1/K",       "label": "Si thermo-optic coefficient"},
        "dn_dT_sio2":           {"default": 0.95e-5, "unit": "1/K",      "label": "SiO2 thermo-optic coefficient"},
        "mode_plane_width":     {"default": 3.0,    "unit": "um",        "label": "Mode-solve plane width (x)"},
        "mode_plane_height":    {"default": 2.0,    "unit": "um",        "label": "Mode-solve plane height (z)"},
        "mesh_dl_interface":    {"default": 0.03,   "unit": "um",        "label": "Heat mesh size at material interfaces"},
        "mesh_dl_bulk":         {"default": 0.3,    "unit": "um",        "label": "Heat mesh size in the bulk"},
    },
    "monitors": [
        {"name": "T_core", "type": "TemperatureMonitor", "purpose": "Temperature over the core cross-section (delta T in the core)"},
        {"name": "T_field", "type": "TemperatureMonitor", "purpose": "Temperature over the whole x-z cross-section; input of optical_stage"},
    ],
    "suggested_analyses": [
        "Mean delta T in the core: data['T_core'].temperature, minus ambient_temperature",
        "optical_stage(data) -> {power: ModeSimulation}; solve them as one cloud web.Batch (estimate and consent first; .run_local() only when the user asks) and read n_eff",
        "figures_of_merit(n_eff, ...) -> delta n_eff, phase over heater_length, P_pi in mW",
        "Sweep cladding_gap: efficiency vs optical loss from the heater; the heat sink stays fixed",
        "Check: P_pi should not depend on heater_length in 2D (power per length scales with length)",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/notebooks/MetalHeaterPhaseShifter.html",
        "Komma et al., APL 101, 041905 (2012): dn/dT of Si 1.8e-4 /K at 1550 nm",
        "Arbabi and Goddard, Opt. Lett. 38, 3878 (2013): dn/dT of PECVD SiO2 0.95e-5 /K",
    ],
    "notes": (
        "Needs tidy3d >= 2.12 and the optional vtk package (pip install 'tidy3d[vtk]') for the "
        "optical stage. Coordinates: x across the waveguide, z vertical, y along the waveguide; "
        "the heat simulation is 2D (size y = 0), so its results are per unit length and "
        "heater_power is spread over heater_length (HeatSource rate = P / (L * w * t), W/um^3). "
        "Billed stages: the heat solve (one cloud run), then the optical stage as one cloud batch by default "
        "(estimate and consent first): stage = optical_stage(data); "
        "batch = web.Batch(simulations={f'P{P:g}': ms for P, ms in stage.items()}); batch.estimate_cost() (free: show it and ask); after the yes, res = batch.run(path_dir='optics'); "
        "n_eff[P] = complex(res[f'P{P:g}'].modes.n_complex.isel(f=0, mode_index=0)) (ms.run_local() only when the user asks); "
        "then figures_of_merit(n_eff, **params). "
        "Heat is linear in "
        "power (constant conductivities), so optical_stage rescales one solve to every power in "
        "optical_powers. The optical media are bare PerturbationMedium objects (a "
        "MultiPhysicsMedium wrapper is silently not perturbed) and every power shares one pinned "
        "grid, so the n_eff differences are not grid artefacts. A user's own ModeSimulation of "
        "the same cross-section (x-z plane, size 0 along y) can be passed as optical_sim: "
        "Si-like and SiO2-like media are swapped for perturbable copies (it must have a Si-like "
        "structure); a SiO2-like background medium, like the cladding of strip_waveguide_mode, "
        "becomes a perturbable structure over the plane, so it heats too; and its freqs become "
        "the template wavelength. The heat sink is the wafer bottom (TemperatureBC); the "
        "top oxide loses heat by weak convection; the side faces are insulating. The two "
        "VALIDATION heat targets use a 0.25 um wafer under a 2.25 um BOX (their params), not the "
        "defaults: to compare with them, build with build(**entry['params']) and pass the same "
        "params to optical_stage and figures_of_merit."
    ),
}

STAGES = ("heat", "optics")

# Each entry lists in "params" the parameters it was computed with: overrides of the
# defaults, and {} means the defaults. Reproduce an entry with build(**entry["params"]) and
# use the same params in every later stage. A run with other parameters is a different
# device: do not compare it with the entry.
VALIDATION = [
    {
        "metric": "P_pi_mW",
        "expected": 21.42,
        "rel_tol": 0.07,
        "params": {"wafer_thickness": 0.25, "box_thickness": 2.25},
        "source": (
            "Flexcompute reference heater simulation (this template with these params, tidy3d 2.12.0, "
            "the version in the Flexcompute ADE): 0.15 mW/um, dn/dT 1.8e-4. The params give a 0.25 um "
            "wafer under a 2.25 um BOX, the effective stack of the first reference setup, where the "
            "0.5 um wafer and the oxide overlapped from z = -0.25 to 0 and the oxide won"
        ),
    },
    {
        "metric": "delta_T_core_K",
        "expected": 27.98,
        "rel_tol": 0.05,
        "params": {"wafer_thickness": 0.25, "box_thickness": 2.25},
        "source": "Same reference simulation and stack: mean core temperature rise at 0.15 mW/um (mean of the T_core node values)",
    },
    {
        "metric": "delta_n_eff_per_mW_per_um",
        "expected": 0.0341,
        "rel_tol": 0.10,
        "params": {},
        "source": (
            "MetalHeaterPhaseShifter notebook: 3.761 rad over 320 um at 7.4 mA, i.e. delta n_eff "
            "2.90e-3 at 0.085 mW/um (dn/dT 1.86e-4, adiabatic top); derived per mW/um"
        ),
    },
]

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
    """Build the first stage: the 2D steady heat simulation."""
    return _build_heat(**_values(params))


def _layout(v):
    """Vertical positions (um): wafer top at z = 0."""
    core_z0 = v["box_thickness"]
    core_z1 = core_z0 + v["wg_height"]
    heater_z0 = core_z1 + v["cladding_gap"]
    heater_z1 = heater_z0 + v["heater_thickness"]
    oxide_top = max(core_z1 + v["cladding_thickness"], heater_z1)
    return {
        "wafer_bottom": -v["wafer_thickness"],
        "core_z0": core_z0,
        "core_z1": core_z1,
        "core_zc": 0.5 * (core_z0 + core_z1),
        "heater_z0": heater_z0,
        "heater_z1": heater_z1,
        "oxide_top": oxide_top,
        "domain_top": oxide_top + 1.0,
    }


def _build_heat(**v):
    import tidy3d as td

    z = _layout(v)
    inf = td.inf
    si = td.MultiPhysicsMedium(
        name="Si",
        heat=td.SolidMedium.from_si_units(conductivity=v["k_si"], capacity=711, density=2330),
    )
    sio2 = td.MultiPhysicsMedium(
        name="SiO2",
        heat=td.SolidMedium.from_si_units(conductivity=v["k_sio2"], capacity=709, density=2203),
    )
    metal = td.MultiPhysicsMedium(
        name="TiN",
        heat=td.SolidMedium.from_si_units(conductivity=v["k_metal"], capacity=598, density=5240),
    )
    air = td.MultiPhysicsMedium(name="air", heat=td.FluidMedium())

    structures = [
        td.Structure(
            name="wafer",
            geometry=td.Box.from_bounds((-inf, -inf, z["wafer_bottom"]), (inf, inf, 0.0)),
            medium=si,
        ),
        td.Structure(
            name="oxide",
            geometry=td.Box.from_bounds((-inf, -inf, 0.0), (inf, inf, z["oxide_top"])),
            medium=sio2,
        ),
        td.Structure(
            name="core",
            geometry=td.Box.from_bounds(
                (-v["wg_width"] / 2, -inf, z["core_z0"]), (v["wg_width"] / 2, inf, z["core_z1"])
            ),
            medium=si,
        ),
        td.Structure(
            name="heater",
            geometry=td.Box.from_bounds(
                (-v["heater_width"] / 2, -inf, z["heater_z0"]),
                (v["heater_width"] / 2, inf, z["heater_z1"]),
            ),
            medium=metal,
        ),
    ]

    # 2D: power per unit length over the heater cross-section, as a volumetric rate (W/um^3).
    rate = v["heater_power"] / (v["heater_length"] * v["heater_width"] * v["heater_thickness"])
    sources = [td.HeatSource(structures=["heater"], rate=rate)]

    boundary_spec = [
        td.HeatChargeBoundarySpec(
            placement=td.SimulationBoundary(surfaces=["z-"]),
            condition=td.TemperatureBC(temperature=v["ambient_temperature"]),
        ),
        td.HeatChargeBoundarySpec(
            placement=td.MediumMediumInterface(mediums=["SiO2", "air"]),
            condition=td.ConvectionBC(
                ambient_temperature=v["ambient_temperature"],
                transfer_coeff=v["top_transfer_coeff"] * 1e-12,  # W/(m^2 K) -> W/(um^2 K)
            ),
        ),
    ]

    domain_bottom, domain_top = z["wafer_bottom"], z["domain_top"]
    monitors = [
        td.TemperatureMonitor(
            name="T_core",
            center=(0.0, 0.0, z["core_zc"]),
            size=(v["wg_width"], 0.0, v["wg_height"]),
            unstructured=True,
        ),
        td.TemperatureMonitor(
            name="T_field",
            center=(0.0, 0.0, 0.5 * (domain_bottom + domain_top)),
            size=(td.inf, 0.0, td.inf),
            unstructured=True,
        ),
    ]

    return td.HeatChargeSimulation(
        center=(0.0, 0.0, 0.5 * (domain_bottom + domain_top)),
        size=(v["domain_width"], 0.0, domain_top - domain_bottom),
        medium=air,
        structures=structures,
        sources=sources,
        boundary_spec=boundary_spec,
        monitors=monitors,
        grid_spec=td.DistanceUnstructuredGrid(
            dl_interface=v["mesh_dl_interface"],
            dl_bulk=v["mesh_dl_bulk"],
            distance_interface=0.2,
            distance_bulk=1.5,
            relative_min_dl=0.0,
        ),
    )


# ---------------------------------------------------------------------------
# Optical stage (cloud mode solves by default; local only on request)
# ---------------------------------------------------------------------------


def _thermo_optic_medium(medium, dn_dT, freq, temperature_ref):
    """A bare perturbable copy of an optical medium with a linear dn/dT."""
    import tidy3d as td

    if isinstance(medium, td.MultiPhysicsMedium):
        medium = medium.optical
    if isinstance(medium, (td.PerturbationMedium, td.PerturbationPoleResidue)):
        return medium
    spec = td.IndexPerturbation(
        delta_n=td.ParameterPerturbation(
            heat=td.LinearHeatPerturbation(coeff=dn_dT, temperature_ref=temperature_ref)
        ),
        freq=freq,
    )
    if isinstance(medium, td.Medium):
        return td.PerturbationMedium.from_unperturbed(medium=medium, perturbation_spec=spec)
    if isinstance(medium, td.PoleResidue):
        return td.PerturbationPoleResidue.from_unperturbed(medium=medium, perturbation_spec=spec)
    if hasattr(medium, "pole_residue"):
        return td.PerturbationPoleResidue.from_unperturbed(
            medium=medium.pole_residue, perturbation_spec=spec
        )
    raise ValueError(f"Cannot make medium {type(medium).__name__} thermo-optic")


def _index_at(medium, freq):
    import numpy as np
    import tidy3d as td

    if isinstance(medium, td.MultiPhysicsMedium):
        medium = medium.optical
    if medium is None:
        return None
    try:
        n, _ = medium.nk_model(freq)
    except Exception:
        return None
    return float(np.real(np.squeeze(n)))


def _make_perturbable(optical_sim, v, freq):
    """Swap Si-like and SiO2-like media of a user's optical simulation for perturbable copies."""
    import tidy3d as td

    # The temperature field is 2D in the x-z plane: a mode plane in another plane would read it
    # on the wrong axes, and delta n_eff would be wrong without any error.
    if not isinstance(optical_sim, td.ModeSimulation) or optical_sim.size[1] != 0:
        raise ValueError(
            "optical_sim must be a td.ModeSimulation in the x-z plane (size 0 along y): "
            "the template's temperature field lies in that plane."
        )
    structures, silicon = [], 0
    for structure in optical_sim.structures:
        n = _index_at(structure.medium, freq)
        if n is not None and 3.3 < n < 3.6:
            coeff = v["dn_dT_si"]
            silicon += 1
        elif n is not None and 1.38 < n < 1.55:
            coeff = v["dn_dT_sio2"]
        else:
            structures.append(structure)
            continue
        medium = _thermo_optic_medium(structure.medium, coeff, freq, v["ambient_temperature"])
        structures.append(structure.updated_copy(medium=medium))
    if not silicon:
        raise ValueError(
            "optical_sim has no Si-like structure (index 3.3-3.6) to perturb; "
            "this template has thermo-optic coefficients for Si and SiO2 only."
        )
    background = _thermo_optic_background(optical_sim, v, freq)
    if background is not None:
        structures.insert(0, background)
    # Solve at the wavelength the index perturbation is built for, like the template's own mode simulation.
    return optical_sim.updated_copy(structures=structures, freqs=[freq])


def _thermo_optic_background(optical_sim, v, freq):
    """The background medium as a perturbable structure over the whole plane, or None.

    optical_stage perturbs structures only. A Si-like or SiO2-like background medium, such as
    the oxide cladding of rib_waveguide_mode and strip_waveguide_mode, would keep its index when
    heated; as a structure under all the others it heats like cladding_opt in the template's own
    mode simulation. Any other background medium (air, for example) stays as it is.
    """
    import tidy3d as td

    n = _index_at(optical_sim.medium, freq)
    if n is not None and 3.3 < n < 3.6:
        coeff = v["dn_dT_si"]
    elif n is not None and 1.38 < n < 1.55:
        coeff = v["dn_dT_sio2"]
    else:
        return None
    return td.Structure(
        name="background_opt",
        geometry=td.Box(center=optical_sim.center, size=(optical_sim.size[0], td.inf, optical_sim.size[2])),
        medium=_thermo_optic_medium(optical_sim.medium, coeff, freq, v["ambient_temperature"]),
    )


def _reference_optical_sim(v, freq):
    import tidy3d as td

    z = _layout(v)
    inf = td.inf
    si = td.PerturbationMedium.from_unperturbed(
        medium=td.Medium(permittivity=v["n_si"] ** 2, name="Si_opt"),
        perturbation_spec=td.IndexPerturbation(
            delta_n=td.ParameterPerturbation(
                heat=td.LinearHeatPerturbation(coeff=v["dn_dT_si"], temperature_ref=v["ambient_temperature"])
            ),
            freq=freq,
        ),
    )
    sio2 = td.PerturbationMedium.from_unperturbed(
        medium=td.Medium(permittivity=v["n_sio2"] ** 2, name="SiO2_opt"),
        perturbation_spec=td.IndexPerturbation(
            delta_n=td.ParameterPerturbation(
                heat=td.LinearHeatPerturbation(coeff=v["dn_dT_sio2"], temperature_ref=v["ambient_temperature"])
            ),
            freq=freq,
        ),
    )
    width, height = v["mode_plane_width"], v["mode_plane_height"]
    zc = z["core_zc"]
    structures = [
        td.Structure(
            name="cladding_opt",
            geometry=td.Box(center=(0.0, 0.0, zc), size=(width, inf, height)),
            medium=sio2,
        ),
        td.Structure(
            name="core_opt",
            geometry=td.Box.from_bounds(
                (-v["wg_width"] / 2, -inf, z["core_z0"]), (v["wg_width"] / 2, inf, z["core_z1"])
            ),
            medium=si,
        ),
    ]
    return td.ModeSimulation(
        center=(0.0, 0.0, zc),
        size=(width, 0.0, height),
        medium=td.Medium(permittivity=v["n_sio2"] ** 2),
        structures=structures,
        mode_spec=td.ModeSpec(num_modes=1, target_neff=v["n_si"], precision="double"),
        freqs=[freq],
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=30, wavelength=v["wavelength"]),
    )


def _pinned(optical_sim):
    """Fix the grid so every perturbed copy is solved on the reference grid."""
    import tidy3d as td

    boundaries = optical_sim.grid.boundaries
    return optical_sim.updated_copy(
        grid_spec=td.GridSpec(
            grid_x=td.CustomGridBoundaries(coords=list(boundaries.x)),
            grid_y=td.CustomGridBoundaries(coords=list(boundaries.y)),
            grid_z=td.CustomGridBoundaries(coords=list(boundaries.z)),
        )
    )


def _temperature_field(tcad_data, monitor="T_field"):
    """Accept HeatChargeSimulationData, TemperatureData or a temperature dataset."""
    if hasattr(tcad_data, "monitor_data") or hasattr(tcad_data, "simulation"):
        return tcad_data[monitor].temperature
    if hasattr(tcad_data, "temperature"):
        return tcad_data.temperature
    return tcad_data


def _scaled(temperature, factor, ambient):
    """T_amb + factor * (T - T_amb); valid because heat conduction is linear in power here."""
    if hasattr(temperature, "values") and hasattr(temperature, "points"):
        values = temperature.values
        return temperature.updated_copy(values=values * 0.0 + ambient + factor * (values - ambient))
    return ambient + factor * (temperature - ambient)


def optical_stage(tcad_data=None, optical_sim=None, **params):
    """Return {heater power (W): ModeSimulation} on one pinned grid.

    tcad_data: the heat result (HeatChargeSimulationData), its "T_field" TemperatureData, or a
    temperature dataset (TriangularGridDataset or SpatialDataArray, K). None returns
    {0.0: unperturbed reference}. optical_sim: an optional td.ModeSimulation of the same
    cross-section (same coordinates; x-z plane, size 0 along y) to use instead of the
    template's own; any other simulation raises ValueError. Its Si-like (index 3.3-3.6) and
    SiO2-like (1.38-1.55) media become thermo-optic, its background medium too (as a structure
    over the plane, under all others); other media stay unperturbed, and a simulation with no
    Si-like structure raises ValueError. Its freqs become
    [C_0 / wavelength]: for another wavelength, set wavelength (and the dn/dT values).
    """
    import tidy3d as td

    v = _values(params)
    freq = td.C_0 / v["wavelength"]
    if optical_sim is None:
        reference = _reference_optical_sim(v, freq)
    else:
        reference = _make_perturbable(optical_sim, v, freq)
    reference = _pinned(reference)
    if tcad_data is None:
        return {0.0: reference}

    temperature = _temperature_field(tcad_data)
    ambient = v["ambient_temperature"]
    stages = {}
    for power in v["optical_powers"]:
        factor = float(power) / float(v["heater_power"])
        field = _scaled(temperature, factor, ambient)
        scene = reference.scene.perturbed_mediums_copy(temperature=field)
        stages[float(power)] = reference.updated_copy(structures=scene.structures)
    return stages


def figures_of_merit(n_eff, *, heater_length=None, wavelength=None, delta_T_core=None, heater_power=None, **params):
    """Metrics from solved effective indices.

    n_eff: {heater power (W): complex n_eff}; must contain 0.0 (reference). heater_length and
    wavelength default to the template values with the same **params overrides as build().
    Returns delta_n_eff and phase per power, the phase slope, P_pi (mW), L_pi at the largest
    power (um), the change of propagation loss (dB/cm), and, when delta_T_core and heater_power
    are given, delta_n_eff per mW/um and the core heating per mW/um.
    """
    import math

    values = _values(params)
    heater_length = values["heater_length"] if heater_length is None else heater_length
    wavelength = values["wavelength"] if wavelength is None else wavelength
    if 0.0 not in n_eff:
        raise ValueError("n_eff needs the 0.0 W reference")
    reference = complex(n_eff[0.0])
    powers = sorted(power for power in n_eff if power > 0)
    if not powers:
        raise ValueError("n_eff needs at least one heated power")
    delta = {power: complex(n_eff[power]).real - reference.real for power in powers}
    phase = {power: 2 * math.pi * delta[power] * heater_length / wavelength for power in powers}
    # Phase is linear in power: least-squares slope through the origin.
    slope = sum(power * phase[power] for power in powers) / sum(power * power for power in powers)
    top = powers[-1]
    loss_db_per_cm = {
        power: 10 * math.log10(math.e) * 4 * math.pi * (complex(n_eff[power]).imag - reference.imag)
        / wavelength * 1e4
        for power in powers
    }
    result = {
        "delta_n_eff": delta,
        "phase_rad": phase,
        "phase_per_mW_rad": slope * 1e-3,
        "P_pi_mW": math.pi / slope * 1e3 if slope else math.inf,
        "L_pi_um": wavelength / (2 * abs(delta[top])) if delta[top] else math.inf,
        "delta_loss_dB_per_cm": loss_db_per_cm,
    }
    if heater_power:
        per_length = heater_power / heater_length * 1e3  # mW/um
        result["delta_n_eff_per_mW_per_um"] = delta[top] / (top / heater_length * 1e3)
        if delta_T_core is not None:
            result["delta_T_core_K"] = delta_T_core
            result["delta_T_core_per_mW_per_um"] = delta_T_core / per_length
    return result
