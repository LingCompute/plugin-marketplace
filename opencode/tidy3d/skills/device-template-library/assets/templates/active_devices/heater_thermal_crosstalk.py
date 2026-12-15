from __future__ import annotations


TEMPLATE = {
    "id": "heater_thermal_crosstalk",
    "name": "Heater Thermal Crosstalk Between Two Waveguides (HEAT + mode)",
    "category": "active_devices",
    "sim_type": "HEAT_CHARGE",
    "description": (
        "Steady 2D heat solve of two SOI strip waveguides at a given pitch with a TiN heater "
        "over one of them, on the Cornerstone stack of Pant et al. (2021). Gives the "
        "temperature rise in the heated and in the neighbour waveguide; an optional air "
        "isolation trench between them cuts the oxide down to the substrate. The optical stage "
        "solves the neighbour (or the heated) waveguide (cloud batch by default) and gives the parasitic phase "
        "and the phase crosstalk ratio."
    ),
    "tags": ["thermal", "thermo-optic", "crosstalk", "heater", "trench", "HEAT_CHARGE", "TCAD", "SOI", "active"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "wavelength":           {"default": 1.55,   "unit": "um",        "label": "Optical wavelength of the mode solve"},
        "wg_width":             {"default": 0.5,    "unit": "um",        "label": "Strip core width (both waveguides)"},
        "wg_height":            {"default": 0.22,   "unit": "um",        "label": "Strip core height (Si layer)"},
        "pitch":                {"default": 4.0,    "unit": "um",        "label": "Centre-to-centre distance heated -> neighbour waveguide"},
        "box_thickness":        {"default": 2.0,    "unit": "um",        "label": "Buried oxide between substrate and cores"},
        "cladding_thickness":   {"default": 1.0,    "unit": "um",        "label": "Top oxide above the core top (heater sits on it)"},
        "heater_width":         {"default": 2.0,    "unit": "um",        "label": "Heater width (centred over the heated waveguide)"},
        "heater_thickness":     {"default": 0.15,   "unit": "um",        "label": "Heater thickness"},
        "heater_length":        {"default": 108.0,  "unit": "um",        "label": "Heater length along the waveguide"},
        "heater_power":         {"default": 0.013,  "unit": "W",         "label": "Total heater power in the heat solve"},
        "optical_powers":       {"default": [0.0, 0.013], "unit": "W",   "label": "Heater powers for the optical stage (0 = reference)"},
        "trench_width":         {"default": 0.0,    "unit": "um",        "label": "Air isolation trench width between the guides (0 = none)"},
        "substrate_thickness":  {"default": 5.0,    "unit": "um",        "label": "Si substrate kept in the domain; its bottom is the heat sink"},
        "domain_width":         {"default": 30.0,   "unit": "um",        "label": "Heat-domain width (x)"},
        "domain_center_x":      {"default": "midpoint", "unit": "um",    "label": "Heat-domain centre (x): 'midpoint' between the guides, or a number"},
        "include_heated_core":  {"default": True,   "unit": "",          "label": "Keep the Si core under the heater (False: heater over oxide only, as in Pant et al. setup 1)"},
        "ambient_temperature":  {"default": 300.0,  "unit": "K",         "label": "Heat-sink and ambient temperature"},
        "top_transfer_coeff":   {"default": 10.0,   "unit": "W/(m^2*K)", "label": "Convection coefficient at surfaces facing air (0 = insulating)"},
        "k_si":                 {"default": 148.0,  "unit": "W/(m*K)",   "label": "Si thermal conductivity (SI units; converted)"},
        "k_sio2":               {"default": 1.38,   "unit": "W/(m*K)",   "label": "SiO2 thermal conductivity (SI units; converted)"},
        "k_metal":              {"default": 28.0,   "unit": "W/(m*K)",   "label": "Heater (TiN) thermal conductivity (SI units; converted)"},
        "n_si":                 {"default": 3.48,   "unit": "",          "label": "Si refractive index at the wavelength"},
        "n_sio2":               {"default": 1.444,  "unit": "",          "label": "SiO2 refractive index at the wavelength"},
        "dn_dT_si":             {"default": 1.8e-4, "unit": "1/K",       "label": "Si thermo-optic coefficient"},
        "dn_dT_sio2":           {"default": 0.95e-5, "unit": "1/K",      "label": "SiO2 thermo-optic coefficient"},
        "optical_target":       {"default": "neighbor", "unit": "",      "label": "Waveguide solved in the optical stage: 'neighbor' or 'heated'"},
        "mode_plane_width":     {"default": 2.0,    "unit": "um",        "label": "Mode-solve plane width (x); keep it below the pitch"},
        "mode_plane_height":    {"default": 2.0,    "unit": "um",        "label": "Mode-solve plane height (z)"},
        "mesh_dl_interface":    {"default": 0.03,   "unit": "um",        "label": "Heat mesh size at material interfaces"},
        "mesh_dl_bulk":         {"default": 0.4,    "unit": "um",        "label": "Heat mesh size in the bulk"},
    },
    "monitors": [
        {"name": "T_heated", "type": "TemperatureMonitor", "purpose": "Temperature over the heated core"},
        {"name": "T_neighbor", "type": "TemperatureMonitor", "purpose": "Temperature over the neighbour core"},
        {"name": "T_field", "type": "TemperatureMonitor", "purpose": "Temperature over the whole x-z cross-section; input of optical_stage"},
        {"name": "T_heated_center", "type": "TemperatureMonitor", "purpose": "Temperature at the heated core centre (point)"},
        {"name": "T_neighbor_center", "type": "TemperatureMonitor", "purpose": "Temperature at the neighbour core centre (point), the quantity Pant et al. report"},
    ],
    "suggested_analyses": [
        "Thermal crosstalk: mean delta T in T_neighbor divided by mean delta T in T_heated",
        "Sweep pitch (for example 2-10 um) to find the spacing where crosstalk drops below a target",
        "Compare trench_width = 0 with a trench: how much the neighbour cools, how much hotter the heated guide gets",
        "optical_stage(data, optical_target='neighbor' and 'heated') -> one cloud web.Batch (run_local() only on request) -> figures_of_merit",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/notebooks/HeatDissipationSOI.html",
        "Pant et al., Opt. Express 29, 36461 (2021), DOI 10.1364/OE.426748",
    ],
    "notes": (
        "Needs tidy3d >= 2.12 and vtk for the optical stage. Coordinates: x across the guides "
        "(heated guide at x = 0, neighbour at x = pitch), z vertical, y along the guides; the heat "
        "simulation is 2D, so heater_power is spread over heater_length. The heater sits on the "
        "top oxide and faces air, as on the Cornerstone stack. The trench is air: heat is not "
        "solved inside a fluid, so its walls act as insulating surfaces. Billed stages: the heat "
        "solve, then the optical stage as one cloud batch by default (estimate and consent first): "
        "batch = web.Batch(simulations={f'P{P:g}': ms for P, ms in optical_stage(data, optical_target=...).items()}); batch.estimate_cost() (free: show it and ask); after the yes, res = batch.run(path_dir='optics'); "
        "n_eff[P] = complex(res[f'P{P:g}'].modes.n_complex.isel(f=0, mode_index=0)) (ms.run_local() only when the user asks). "
        "Keep "
        "mode_plane_width below the pitch, or the plane holds both cores and the solver returns "
        "coupled supermodes. The VALIDATION entries rebuild a published setup with seven overrides "
        "(their params), not the defaults: build each with build(**entry['params'])."
    ),
}

STAGES = ("heat", "optics")

# Each entry lists in "params" the parameters it was computed with: overrides of the
# defaults, and {} means the defaults. Reproduce an entry with build(**entry["params"]) and
# use the same params in every later stage. A run with other parameters is a different
# device: do not compare it with the entry.
VALIDATION = [
    {
        "metric": "delta_T_neighbor_center_K",
        "expected": 37.9,
        "rel_tol": 0.10,
        "params": {
            "include_heated_core": False, "pitch": 0.0, "domain_width": 6.0, "domain_center_x": 0.0,
            "cladding_thickness": 0.89, "substrate_thickness": 0.89, "top_transfer_coeff": 0.0,
        },
        "source": (
            "Pant et al., Opt. Express 29, 36461 (2021), setup 1 as built in the HeatDissipationSOI "
            "notebook: TiN 2 x 0.15 um on the oxide, 1 um above the guide centre, 13 mW over 108 um, "
            "2 um BOX, substrate held at 300 K 3 um below the guide centre, 6 um wide domain, point at "
            "the guide centre; measured 37.9 K at 0 um offset (paper simulation 38.05 K)"
        ),
    },
    {
        "metric": "delta_T_neighbor_center_K",
        "expected": 7.79,
        "rel_tol": 0.15,
        "params": {
            "include_heated_core": False, "pitch": 4.0, "domain_width": 14.0, "domain_center_x": 4.0,
            "cladding_thickness": 0.89, "substrate_thickness": 0.89, "top_transfer_coeff": 0.0,
        },
        "source": (
            "Same paper and notebook setup at 4 um heater offset (14 um wide domain centred on the "
            "guide): paper simulation 7.79 K (measured 6.93 K)"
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
    if values["optical_target"] not in ("neighbor", "heated"):
        raise ValueError("optical_target must be 'neighbor' or 'heated'")
    if values["include_heated_core"] and values["pitch"] <= values["wg_width"]:
        raise ValueError("pitch must exceed wg_width: the guides would overlap")
    if values["pitch"] < 0:
        raise ValueError("pitch must be >= 0")
    if not values["include_heated_core"] and values["optical_target"] == "heated":
        raise ValueError("optical_target='heated' needs include_heated_core=True")
    if values["top_transfer_coeff"] < 0:
        raise ValueError("top_transfer_coeff must be >= 0")
    center = values["domain_center_x"]
    if center != "midpoint" and not isinstance(center, (int, float)):
        raise ValueError("domain_center_x must be 'midpoint' or a number (um)")
    x_c = values["pitch"] / 2 if center == "midpoint" else float(center)
    half = values["domain_width"] / 2
    needed = (-values["heater_width"] / 2, values["pitch"] + values["wg_width"] / 2)
    if needed[0] < x_c - half or needed[1] > x_c + half:
        raise ValueError("the heat domain must contain the heater and both guides")
    if values["trench_width"] < 0:
        raise ValueError("trench_width must be >= 0")
    if values["trench_width"] > 0:
        gap = values["pitch"] - values["wg_width"]
        if values["trench_width"] >= gap:
            raise ValueError("trench_width must be smaller than the space between the guides")
        trench_x0 = values["pitch"] / 2 - values["trench_width"] / 2
        if trench_x0 < values["heater_width"] / 2:
            raise ValueError("the trench overlaps the heater; reduce trench_width or heater_width")
    return values


def build(**params):
    """Build the first stage: the 2D steady heat simulation."""
    return _build_heat(**_values(params))


def _layout(v):
    """Vertical positions (um): substrate top at z = 0."""
    core_z0 = v["box_thickness"]
    core_z1 = core_z0 + v["wg_height"]
    oxide_top = core_z1 + v["cladding_thickness"]
    heater_z1 = oxide_top + v["heater_thickness"]
    return {
        "substrate_bottom": -v["substrate_thickness"],
        "core_z0": core_z0,
        "core_z1": core_z1,
        "core_zc": 0.5 * (core_z0 + core_z1),
        "oxide_top": oxide_top,
        "heater_z0": oxide_top,
        "heater_z1": heater_z1,
        "domain_top": heater_z1 + 1.0,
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

    w = v["wg_width"]
    structures = [
        td.Structure(
            name="substrate",
            geometry=td.Box.from_bounds((-inf, -inf, z["substrate_bottom"]), (inf, inf, 0.0)),
            medium=si,
        ),
        td.Structure(
            name="oxide",
            geometry=td.Box.from_bounds((-inf, -inf, 0.0), (inf, inf, z["oxide_top"])),
            medium=sio2,
        ),
        td.Structure(
            name="core_neighbor",
            geometry=td.Box.from_bounds(
                (v["pitch"] - w / 2, -inf, z["core_z0"]), (v["pitch"] + w / 2, inf, z["core_z1"])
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
    if v["include_heated_core"]:
        structures.insert(
            2,
            td.Structure(
                name="core_heated",
                geometry=td.Box.from_bounds((-w / 2, -inf, z["core_z0"]), (w / 2, inf, z["core_z1"])),
                medium=si,
            ),
        )
    if v["trench_width"] > 0:
        xc = v["pitch"] / 2
        structures.append(
            td.Structure(
                name="trench",
                geometry=td.Box.from_bounds(
                    (xc - v["trench_width"] / 2, -inf, 0.0), (xc + v["trench_width"] / 2, inf, z["oxide_top"])
                ),
                medium=air,
            )
        )

    rate = v["heater_power"] / (v["heater_length"] * v["heater_width"] * v["heater_thickness"])
    sources = [td.HeatSource(structures=["heater"], rate=rate)]

    transfer = v["top_transfer_coeff"] * 1e-12  # W/(m^2 K) -> W/(um^2 K)
    boundary_spec = [
        td.HeatChargeBoundarySpec(
            placement=td.SimulationBoundary(surfaces=["z-"]),
            condition=td.TemperatureBC(temperature=v["ambient_temperature"]),
        ),
    ]
    if transfer > 0:  # 0 leaves the surfaces facing air insulating
        boundary_spec += [
            td.HeatChargeBoundarySpec(
                placement=td.MediumMediumInterface(mediums=[solid, "air"]),
                condition=td.ConvectionBC(ambient_temperature=v["ambient_temperature"], transfer_coeff=transfer),
            )
            for solid in ("SiO2", "TiN")
        ]

    bottom, top = z["substrate_bottom"], z["domain_top"]
    core_size = (w, 0.0, v["wg_height"])
    monitors = [
        td.TemperatureMonitor(name="T_heated", center=(0.0, 0.0, z["core_zc"]), size=core_size, unstructured=True),
        td.TemperatureMonitor(
            name="T_neighbor", center=(v["pitch"], 0.0, z["core_zc"]), size=core_size, unstructured=True
        ),
        td.TemperatureMonitor(
            name="T_field", center=(0.0, 0.0, 0.5 * (bottom + top)), size=(td.inf, 0.0, td.inf), unstructured=True
        ),
        td.TemperatureMonitor(name="T_heated_center", center=(0.0, 0.0, z["core_zc"]), size=(0, 0, 0), unstructured=True),
        td.TemperatureMonitor(
            name="T_neighbor_center", center=(v["pitch"], 0.0, z["core_zc"]), size=(0, 0, 0), unstructured=True
        ),
    ]

    center_x = v["pitch"] / 2 if v["domain_center_x"] == "midpoint" else float(v["domain_center_x"])
    return td.HeatChargeSimulation(
        center=(center_x, 0.0, 0.5 * (bottom + top)),
        size=(v["domain_width"], 0.0, top - bottom),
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

    def perturbable(n, coeff, name):
        return td.PerturbationMedium.from_unperturbed(
            medium=td.Medium(permittivity=n**2, name=name),
            perturbation_spec=td.IndexPerturbation(
                delta_n=td.ParameterPerturbation(
                    heat=td.LinearHeatPerturbation(coeff=coeff, temperature_ref=v["ambient_temperature"])
                ),
                freq=freq,
            ),
        )

    si = perturbable(v["n_si"], v["dn_dT_si"], "Si_opt")
    sio2 = perturbable(v["n_sio2"], v["dn_dT_sio2"], "SiO2_opt")
    xc = v["pitch"] if v["optical_target"] == "neighbor" else 0.0
    w = v["wg_width"]
    width, height = v["mode_plane_width"], v["mode_plane_height"]
    zc = z["core_zc"]
    structures = [
        td.Structure(
            name="cladding_opt",
            geometry=td.Box(center=(xc, 0.0, zc), size=(width, inf, height)),
            medium=sio2,
        ),
        td.Structure(
            name="core_opt",
            geometry=td.Box.from_bounds((xc - w / 2, -inf, z["core_z0"]), (xc + w / 2, inf, z["core_z1"])),
            medium=si,
        ),
    ]
    return td.ModeSimulation(
        center=(xc, 0.0, zc),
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
    """Return {heater power (W): ModeSimulation} for the optical_target guide on one pinned grid.

    tcad_data: the heat result (HeatChargeSimulationData), its "T_field" TemperatureData, or a
    temperature dataset (K). None returns {0.0: unperturbed reference}. optical_sim: an
    optional td.ModeSimulation of the same cross-section (x-z plane, size 0 along y) to use
    instead of the template's own; any other simulation raises ValueError. Its Si-like
    (index 3.3-3.6) and SiO2-like (1.38-1.55) media become thermo-optic, its background medium
    too (as a structure over the plane, under all others); other media stay unperturbed, and a
    simulation with no Si-like structure raises ValueError. Its freqs
    become [C_0 / wavelength]: for another wavelength, set wavelength (and the dn/dT values).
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


def figures_of_merit(
    n_eff_neighbor=None,
    n_eff_heated=None,
    *,
    heater_length=None,
    wavelength=None,
    delta_T_heated=None,
    delta_T_neighbor=None,
    delta_T_heated_center=None,
    delta_T_neighbor_center=None,
    **params,
):
    """Crosstalk metrics.

    n_eff_neighbor / n_eff_heated: {heater power (W): complex n_eff}, each with the 0.0
    reference. delta_T_*: mean core temperature rises (K) from T_heated / T_neighbor;
    delta_T_*_center: point rises (K) at the core centres from T_heated_center /
    T_neighbor_center (the quantity Pant et al. 2021 report). Returns the neighbour phase per
    mW (rad/mW) when n_eff_neighbor is given, and when both guides or both temperatures are
    given, the phase and thermal crosstalk ratios (linear and dB). heater_length and wavelength
    default to the template values with the same **params overrides as build().
    """
    import math

    values = _values(params)
    heater_length = values["heater_length"] if heater_length is None else heater_length
    wavelength = values["wavelength"] if wavelength is None else wavelength

    def phase_per_mW(n_eff):
        if 0.0 not in n_eff:
            raise ValueError("n_eff needs the 0.0 W reference")
        powers = [power for power in n_eff if power > 0]
        if not powers:
            raise ValueError("n_eff needs at least one heated power")
        reference = complex(n_eff[0.0]).real
        phases = {p: 2 * math.pi * (complex(n_eff[p]).real - reference) * heater_length / wavelength for p in powers}
        slope = sum(p * phases[p] for p in powers) / sum(p * p for p in powers)
        return slope * 1e-3

    result = {}
    if n_eff_neighbor is not None:
        result["neighbor_phase_per_mW_rad"] = phase_per_mW(n_eff_neighbor)
    if n_eff_neighbor is not None and n_eff_heated is not None:
        heated = phase_per_mW(n_eff_heated)
        ratio = result["neighbor_phase_per_mW_rad"] / heated if heated else math.inf
        result["heated_phase_per_mW_rad"] = heated
        result["phase_crosstalk_ratio"] = ratio
        result["phase_crosstalk_dB"] = 10 * math.log10(abs(ratio)) if ratio else -math.inf
    if delta_T_heated is not None and delta_T_neighbor is not None:
        ratio = delta_T_neighbor / delta_T_heated
        result["delta_T_heated_K"] = delta_T_heated
        result["delta_T_neighbor_K"] = delta_T_neighbor
        result["thermal_crosstalk_ratio"] = ratio
        result["thermal_crosstalk_dB"] = 10 * math.log10(ratio) if ratio > 0 else -math.inf
    if delta_T_heated_center is not None:
        result["delta_T_heated_center_K"] = delta_T_heated_center
    if delta_T_neighbor_center is not None:
        result["delta_T_neighbor_center_K"] = delta_T_neighbor_center
    return result
