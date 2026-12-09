from __future__ import annotations


TEMPLATE = {
    "id": "thermo_optic_ring_tuning",
    "name": "Thermo-Optic Ring Resonator Tuning (HEAT + bent mode)",
    "category": "active_devices",
    "sim_type": "HEAT_CHARGE",
    "description": (
        "Steady 2D heat solve of the cross-section of a heated ring: a TiN heater above an SOI "
        "ring waveguide, on the ThermallyTunedRingResonator stack. The optical stage solves the "
        "bent mode of the ring (bend radius set; cloud batch by default) and gives delta n_eff and the group "
        "index; figures_of_merit turns them into the resonance shift per mW (pm/mW), per kelvin "
        "of core heating, the free spectral range and the power for a shift of one FSR."
    ),
    "tags": ["thermal", "thermo-optic", "ring resonator", "tuning", "heater", "HEAT_CHARGE", "TCAD", "SOI", "active"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "wavelength":           {"default": 1.55,   "unit": "um",        "label": "Resonance wavelength of interest"},
        "wg_width":             {"default": 0.5,    "unit": "um",        "label": "Ring waveguide width"},
        "wg_height":            {"default": 0.22,   "unit": "um",        "label": "Ring waveguide height (Si layer)"},
        "ring_radius":          {"default": 10.0,   "unit": "um",        "label": "Ring radius (waveguide centre line)"},
        "heated_fraction":      {"default": 1.0,    "unit": "",          "label": "Fraction of the ring circumference under the heater"},
        "box_thickness":        {"default": 2.0,    "unit": "um",        "label": "Buried oxide between wafer and ring"},
        "cladding_thickness":   {"default": 2.58,   "unit": "um",        "label": "Top oxide above the ring top"},
        "cladding_gap":         {"default": 2.0,    "unit": "um",        "label": "Oxide between ring top and heater bottom"},
        "heater_width":         {"default": 2.0,    "unit": "um",        "label": "Heater width"},
        "heater_thickness":     {"default": 0.14,   "unit": "um",        "label": "Heater thickness"},
        "heater_power":         {"default": 0.005,  "unit": "W",         "label": "Total heater power in the heat solve"},
        "optical_powers":       {"default": [0.0, 0.005], "unit": "W",   "label": "Heater powers for the optical stage (0 = reference)"},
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
        {"name": "T_core", "type": "TemperatureMonitor", "purpose": "Temperature over the ring core cross-section"},
        {"name": "T_field", "type": "TemperatureMonitor", "purpose": "Temperature over the whole x-z cross-section; input of optical_stage"},
    ],
    "suggested_analyses": [
        "optical_stage(data) -> {power: ModeSimulation with bend radius}; one cloud web.Batch (run_local() only on request); read n_eff and n_group",
        "figures_of_merit(n_eff, n_group=..., ...) -> resonance shift (pm/mW), FSR (nm), power per FSR (mW), pm/K",
        "Sweep heater_width or cladding_gap to trade tuning efficiency against heater loss",
        "For thermal locking: shift per kelvin of core heating should be about 65-85 pm/K at 1550 nm",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/notebooks/ThermallyTunedRingResonator.html",
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/notebooks/MetalHeaterPhaseShifter.html",
    ],
    "notes": (
        "Needs tidy3d >= 2.12 and vtk for the optical stage. The heat solve is the 2D "
        "cross-section of the ring waveguide with heater_power spread over the heated arc "
        "(heated_fraction * 2 pi ring_radius); this is accurate when the ring radius is large "
        "compared with the heat spreading (several um) and underestimates the heating of small "
        "rings, whose whole interior warms. The resonance shift is "
        "delta_lambda = wavelength * heated_fraction * delta n_eff / n_group. The full-ring "
        "alternative (3D heat, then 3D FDTD with the perturbed media) is far more expensive "
        "(the ThermallyTunedRingResonator notebook uses more than 10 FlexCredits). Billed stages: "
        "the heat solve, then the optical stage as one cloud batch by default (estimate and consent first): "
        "batch = web.Batch(simulations={f'P{P:g}': ms for P, ms in optical_stage(data).items()}); batch.estimate_cost() (free: show it and ask); after the yes, res = batch.run(path_dir='optics'); "
        "modes = res[f'P{P:g}'].modes (ms.run_local().modes only when the user asks); n_eff[P] = complex(modes.n_complex.isel(f=0, mode_index=0)); "
        "n_group = float(modes.n_group.isel(f=0, mode_index=0)) (group index from group_index_step). "
        "The VALIDATION heat target uses a 0.25 um wafer under a 2.25 um BOX (its params), not the "
        "defaults: to compare with it, build with build(**entry['params']) and pass the same params "
        "to optical_stage and figures_of_merit."
    ),
}

STAGES = ("heat", "optics")

# Each entry lists in "params" the parameters it was computed with: overrides of the
# defaults, and {} means the defaults. Reproduce an entry with build(**entry["params"]) and
# use the same params in every later stage. A run with other parameters is a different
# device: do not compare it with the entry.
VALIDATION = [
    {
        "metric": "shift_per_K_pm",
        "expected": 75.0,
        "rel_tol": 0.15,
        "params": {},
        "source": "Si microring thermal shift at 1550 nm of about 65-85 pm/K (physics research report, ring section); analytic range check",
    },
    {
        "metric": "delta_n_eff_per_mW_per_um",
        "expected": 0.0362,
        "rel_tol": 0.12,
        "params": {"wafer_thickness": 0.25, "box_thickness": 2.25},
        "source": (
            "Flexcompute reference heater simulation (straight guide): "
            "5.43e-3 at 0.15 mW/um. Its 0.5 um wafer and oxide "
            "overlap, so the effective stack is a 0.25 um wafer under a 2.25 um BOX (params); the bent "
            "mode of a 10 um ring should be within about 10 %"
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
    if not 0 < values["heated_fraction"] <= 1:
        raise ValueError("heated_fraction must be in (0, 1]")
    if values["ring_radius"] <= values["wg_width"]:
        raise ValueError("ring_radius must exceed wg_width")
    return values


def build(**params):
    """Build the first stage: the 2D steady heat simulation of the ring cross-section."""
    return _build_heat(**_values(params))


def heater_length(ring_radius, heated_fraction):
    """Heated arc length (um) over which heater_power is spread."""
    import math

    return heated_fraction * 2 * math.pi * ring_radius


def _layout(v):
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
            # Past the domain bottom, so the wafer does not end exactly on the simulation edge.
            geometry=td.Box.from_bounds((-inf, -inf, z["wafer_bottom"] - 1.0), (inf, inf, 0.0)),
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

    length = heater_length(v["ring_radius"], v["heated_fraction"])
    rate = v["heater_power"] / (length * v["heater_width"] * v["heater_thickness"])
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

    bottom, top = z["wafer_bottom"], z["domain_top"]
    monitors = [
        td.TemperatureMonitor(
            name="T_core",
            center=(0.0, 0.0, z["core_zc"]),
            size=(v["wg_width"], 0.0, v["wg_height"]),
            unstructured=True,
        ),
        td.TemperatureMonitor(
            name="T_field",
            center=(0.0, 0.0, 0.5 * (bottom + top)),
            size=(td.inf, 0.0, td.inf),
            unstructured=True,
        ),
    ]

    return td.HeatChargeSimulation(
        center=(0.0, 0.0, 0.5 * (bottom + top)),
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
    # Solve at the wavelength the index perturbation is built for, like the template's own mode simulation,
    # and compute the group index: figures_of_merit needs n_group for the shift and the FSR.
    mode_spec = optical_sim.mode_spec
    if not mode_spec.group_index_step:
        mode_spec = mode_spec.updated_copy(group_index_step=True)
    return optical_sim.updated_copy(structures=structures, freqs=[freq], mode_spec=mode_spec)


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

    width, height = v["mode_plane_width"], v["mode_plane_height"]
    zc = z["core_zc"]
    structures = [
        td.Structure(
            name="cladding_opt",
            geometry=td.Box(center=(0.0, 0.0, zc), size=(width, inf, height)),
            medium=perturbable(v["n_sio2"], v["dn_dT_sio2"], "SiO2_opt"),
        ),
        td.Structure(
            name="core_opt",
            geometry=td.Box.from_bounds(
                (-v["wg_width"] / 2, -inf, z["core_z0"]), (v["wg_width"] / 2, inf, z["core_z1"])
            ),
            medium=perturbable(v["n_si"], v["dn_dT_si"], "Si_opt"),
        ),
    ]
    # The plane's tangential axes are (x, z); the ring lies in the x-y plane, so it bends about z
    # (index 1). A positive radius puts the ring centre at x = -ring_radius.
    mode_spec = td.ModeSpec(
        num_modes=1,
        target_neff=v["n_si"],
        precision="double",
        bend_radius=v["ring_radius"],
        bend_axis=1,
        group_index_step=True,
    )
    return td.ModeSimulation(
        center=(0.0, 0.0, zc),
        size=(width, 0.0, height),
        medium=td.Medium(permittivity=v["n_sio2"] ** 2),
        structures=structures,
        mode_spec=mode_spec,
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
    """Return {heater power (W): bent-mode ModeSimulation} on one pinned grid.

    tcad_data: the heat result, its "T_field" TemperatureData, or a temperature dataset (K).
    None returns {0.0: unperturbed reference}. optical_sim: an optional td.ModeSimulation of
    the same ring cross-section (x-z plane, size 0 along y) to use instead of the template's
    own (set its bend radius); any other simulation raises ValueError. Its Si-like
    (index 3.3-3.6) and SiO2-like (1.38-1.55) media become thermo-optic, its background medium
    too (as a structure over the plane, under all others); other media stay unperturbed, and a
    simulation with no Si-like structure raises ValueError. Its freqs
    become [C_0 / wavelength]: for another wavelength, set wavelength (and the dn/dT values).
    Its mode_spec gets group_index_step=True unless it already sets a step, so the solve
    gives modes.n_group for figures_of_merit.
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
    n_eff,
    *,
    n_group,
    ring_radius=None,
    heated_fraction=None,
    wavelength=None,
    delta_T_core=None,
    **params,
):
    """Ring tuning metrics.

    n_eff: {heater power (W): complex n_eff of the bent mode}, with the 0.0 reference.
    n_group: group index of the reference mode. delta_T_core: mean core temperature rise (K)
    at the largest power in n_eff. Shift = wavelength * heated_fraction * delta n_eff / n_group.
    ring_radius, heated_fraction and wavelength default to the template values with the same
    **params overrides as build().
    """
    import math

    values = _values(params)
    ring_radius = values["ring_radius"] if ring_radius is None else ring_radius
    heated_fraction = values["heated_fraction"] if heated_fraction is None else heated_fraction
    wavelength = values["wavelength"] if wavelength is None else wavelength

    if 0.0 not in n_eff:
        raise ValueError("n_eff needs the 0.0 W reference")
    powers = sorted(power for power in n_eff if power > 0)
    if not powers:
        raise ValueError("n_eff needs at least one heated power")
    reference = complex(n_eff[0.0]).real
    shift_nm = {
        p: wavelength * heated_fraction * (complex(n_eff[p]).real - reference) / n_group * 1e3 for p in powers
    }
    slope_nm_per_W = sum(p * shift_nm[p] for p in powers) / sum(p * p for p in powers)
    shift_pm_per_mW = slope_nm_per_W  # nm/W == pm/mW
    fsr_nm = wavelength**2 / (n_group * 2 * math.pi * ring_radius) * 1e3
    top = powers[-1]
    length = heated_fraction * 2 * math.pi * ring_radius
    result = {
        "resonance_shift_nm": shift_nm,
        "shift_per_mW_pm": shift_pm_per_mW,
        "fsr_nm": fsr_nm,
        "power_per_fsr_mW": fsr_nm / shift_pm_per_mW * 1e3 if shift_pm_per_mW else math.inf,
        "delta_n_eff_per_mW_per_um": (complex(n_eff[top]).real - reference) / (top / length * 1e3),
    }
    if delta_T_core:
        result["shift_per_K_pm"] = shift_nm[top] / delta_T_core * 1e3
    return result
