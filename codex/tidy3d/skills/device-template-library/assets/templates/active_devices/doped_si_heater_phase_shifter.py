from __future__ import annotations


TEMPLATE = {
    "id": "doped_si_heater_phase_shifter",
    "name": "Doped-Silicon Heater Thermo-Optic Phase Shifter (CHARGE + heat + mode)",
    "category": "active_devices",
    "sim_type": "HEAT_CHARGE",
    "description": (
        "Two-stage model of a thermo-optic phase shifter whose heater is the doped silicon itself. "
        "A current flows across an SOI rib through a P++ - P - P++ resistor and heats the waveguide "
        "(Joule heating). Stage 1 is one non-isothermal 2D Charge solve of the x-z cross-section: "
        "drift-diffusion and heat together, so it gives the current, the carriers and the "
        "temperature at each bias. Stage 2 (optical_stage) turns the temperature and the carriers "
        "into an index change and returns one mode simulation per bias, solved in the cloud by "
        "default (one batch, or locally on request). figures_of_merit gives delta n_eff, the phase "
        "over the heater length, the electrical power and P_pi."
    ),
    "tags": [
        "active", "thermal", "thermo-optic", "phase shifter", "heater", "doped silicon", "Joule heating",
        "non-isothermal", "HEAT_CHARGE", "CHARGE", "TCAD", "SOI", "rib",
    ],
    "platform": "SOI",
    "wavelength_range": [1.3, 1.6],
    "parameters": {
        "wavelength":            {"default": 1.55,   "unit": "um",        "label": "Optical wavelength of the mode solve (free-carrier model valid 1.3-14 um)"},
        "rib_width":             {"default": 0.5,    "unit": "um",        "label": "Rib width"},
        "total_height":          {"default": 0.22,   "unit": "um",        "label": "Si layer height (rib top)"},
        "slab_height":           {"default": 0.09,   "unit": "um",        "label": "Slab height"},
        "slab_width":            {"default": 6.0,    "unit": "um",        "label": "Slab width, contact end to contact end"},
        "contact_width":         {"default": 0.5,    "unit": "um",        "label": "Width of each metal contact on the slab ends"},
        "p_doping":              {"default": 3.5e17, "unit": "cm^-3",     "label": "P doping of the whole Si layer"},
        "heavy_doping":          {"default": 8.5e19, "unit": "cm^-3",     "label": "Extra P++ doping near each contact"},
        "heavy_doping_edge":     {"default": 1.75,   "unit": "um",        "label": "|x| where the P++ region starts (P between, around the rib)"},
        "heavy_doping_transition": {"default": 0.4,  "unit": "um",        "label": "Width of the Gaussian P to P++ transition"},
        "mobility_n":            {"default": 400.0,  "unit": "cm^2/(V*s)", "label": "Constant electron mobility (assumption)"},
        "mobility_p":            {"default": 200.0,  "unit": "cm^2/(V*s)", "label": "Constant hole mobility (assumption; holes carry the current)"},
        "bias_voltages":         {"default": [0.0, 1.0, 2.0, 3.0], "unit": "V", "label": "Voltage on the left contact, right contact grounded (0 = reference)"},
        "heater_length":         {"default": 100.0,  "unit": "um",        "label": "Heater length along the waveguide (2D results are per um)"},
        "box_thickness":         {"default": 2.0,    "unit": "um",        "label": "Buried oxide between the wafer and the Si layer"},
        "cladding_thickness":    {"default": 2.0,    "unit": "um",        "label": "Top oxide above the rib top"},
        "wafer_thickness":       {"default": 0.5,    "unit": "um",        "label": "Si wafer kept in the domain; its top face is the heat sink"},
        "domain_width":          {"default": 16.0,   "unit": "um",        "label": "Domain width (x)"},
        "ambient_temperature":   {"default": 300.0,  "unit": "K",         "label": "Heat-sink and ambient temperature"},
        "top_transfer_coeff":    {"default": 10.0,   "unit": "W/(m^2*K)", "label": "Convection coefficient at the top oxide surface"},
        "k_si":                  {"default": 148.0,  "unit": "W/(m*K)",   "label": "Si thermal conductivity (SI units; converted)"},
        "k_sio2":                {"default": 1.38,   "unit": "W/(m*K)",   "label": "SiO2 thermal conductivity (SI units; converted)"},
        "dn_dT_si":              {"default": 1.8e-4, "unit": "1/K",       "label": "Si thermo-optic coefficient"},
        "dn_dT_sio2":            {"default": 0.95e-5, "unit": "1/K",      "label": "SiO2 thermo-optic coefficient"},
        "mesh_dl_si":            {"default": 0.01,   "unit": "um",        "label": "Mesh size in the refined Si layer"},
    },
    "monitors": [
        {"name": "carriers",    "type": "SteadyFreeCarrierMonitor", "purpose": "Electron and hole densities (cm^-3) per bias, for the optical stage"},
        {"name": "temperature", "type": "TemperatureMonitor",       "purpose": "Temperature over the whole cross-section per bias, for the optical stage"},
        {"name": "T_core",      "type": "TemperatureMonitor",       "purpose": "Temperature over the rib (mean core heating)"},
    ],
    "suggested_analyses": [
        "Check convergence first: data.device_characteristics.dc_convergence.converged must be True at every bias",
        "I-V from data.device_characteristics.steady_dc_current_voltage (A/um in 2D, multiply by heater_length)",
        "temperatures(data) -> {bias: peak and mean core temperature (K)}",
        "Run optical_stage(tcad_data=data, **params), solve the mode simulations as one cloud web.Batch (estimate and consent first, and .run_local() only when the user asks), then figures_of_merit(n_eff=..., current=..., **params)",
        "P_pi = power for a pi phase shift over heater_length; compare with a metal heater (metal_heater_phase_shifter)",
        "Sweep heavy_doping_edge: P++ closer to the rib lowers the resistance but adds free-carrier loss",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/notebooks/ThermoOpticDopedModulator.html",
        "Zhong et al., Opt. Express 29, 23508 (2021): doped-silicon heaters (the notebook's source)",
        "Komma et al., APL 101, 041905 (2012): dn/dT of Si 1.8e-4 /K at 1550 nm",
        "M. Nedeljkovic, R. Soref, G. Mashanovich, IEEE Photonics Journal 3, 1171 (2011)",
    ],
    "notes": (
        "Requires tidy3d >= 2.13 and the optional vtk package (pip install 'tidy3d[vtk]') for the optical "
        "stage. Follows the ThermoOpticDopedModulator notebook on a 220 nm SOI rib at 1550 nm. Cross-section "
        "in the x-z plane, propagation along y, Si layer bottom at z = 0 (like pn_junction_modulator). The "
        "Charge solve is non-isothermal (SteadyChargeDCAnalysis): the current heats the silicon, and the "
        "heat equation runs in the same solve. In such a solve every structure that conducts heat needs a "
        "charge model, a semiconductor or an insulator. A heat-only solid is rejected at validation. The "
        "wafer only conducts "
        "heat, so it is an insulator with the silicon heat properties (ChargeInsulatorMedium with "
        "permittivity 11.7). The heat sink is a TemperatureBC on the wafer/oxide interface, the top oxide "
        "loses heat by weak convection to air, and the side faces are insulating. Assumptions: constant "
        "mobilities (holes 200, electrons 400 cm^2/(V*s)), constant band gap and densities of states, SRH "
        "lifetimes 10 ns. The mobility sets the resistance, so the power at a bias scales with it. P_pi "
        "(power for a pi shift) depends on it much less. The solve uses the default ChargeToleranceSpec "
        "(rel_tol 1e-10) and the default direct linear solver. The notebook sets rel_tol 1e-12; the default "
        "converged every bias here and the reported quantities do not depend on small currents. Read "
        "data.device_characteristics.dc_convergence after every run and use a bias only if it converged. "
        "If one did not, add intermediate biases to bias_voltages. Never loosen rel_tol. "
        "Billed stages, each after its estimate and the user's yes. First the Charge job, which has two "
        "steps: job = web.Job(simulation=sim, task_name='doped_heater'). Before the first step, "
        "job.estimate_cost() covers the mesh step (0.025 FC), and job.step() runs it. After it, "
        "job.estimate_cost() covers the solve, and its log gives a typical and a maximum cost (reference "
        "simulation: typical 0.025 FC, maximum 0.13 FC, billed 0.025 FC). Ask with both "
        "numbers in the question, then "
        "data = job.step(path='doped_heater.hdf5'). A mesh reused through "
        "parent_tasks fits only the exact setup it was made for, so any change (bias values, monitors, "
        "materials, solver settings) needs a new mesh run. Then the optical stage as one cloud batch with "
        "one estimate and one consent. stage = optical_stage(tcad_data=data, **params), then "
        "batch = web.Batch(simulations={f'v{v:g}': ms for v, ms in stage.items()}), and "
        "batch.estimate_cost() is free: show it and ask. After the yes, res = batch.run(path_dir='optics') "
        "and n_eff = {v: complex(res[f'v{v:g}'].modes.n_complex.isel(mode_index=0, f=0)) for v in stage}. "
        "Use ms.run_local() instead only when the user asks for a local solve (free, no subpixel "
        "averaging). Finally I = data.device_characteristics.steady_dc_current_voltage and "
        "fom = figures_of_merit(n_eff=n_eff, current={float(v): float(i) for v, i in zip(I.v.values, I.values)}, "
        "temperature=temperatures(data), **params). "
        "VALIDATION holds one Flexcompute reference simulation of this template with its defaults (not "
        "independently validated)."
    ),
}

STAGES = ("charge", "optics")

# Each entry lists in "params" the parameters it was computed with: overrides of the
# defaults, and {} means the defaults. Reproduce an entry with build(**entry["params"]) and
# use the same params in every later stage. A run with other parameters is a different
# device: do not compare it with the entry.
_REFERENCE = (
    "Flexcompute reference simulation (this template with its defaults, tidy3d 2.13.0, default direct "
    "linear solver), not independently validated"
)
VALIDATION = [
    {"metric": "p_pi_mW", "expected": 25.37, "rel_tol": 0.10, "params": {},
     "source": _REFERENCE + ": power for a pi phase shift over 100 um (fit through 0 to 3 V, 3.39 rad at 3 V)"},
    {"metric": "current_target_mA", "expected": 9.12, "rel_tol": 0.10, "params": {},
     "source": _REFERENCE + ": current at 3 V over 100 um (329.1 ohm)"},
    {"metric": "power_target_mW", "expected": 27.35, "rel_tol": 0.10, "params": {},
     "source": _REFERENCE + ": electrical power at 3 V over 100 um"},
    {"metric": "core_temperature_rise_target_K", "expected": 45.77, "rel_tol": 0.10, "params": {},
     "source": _REFERENCE + ": mean rise of the rib temperature at 3 V (peak 345.8 K)"},
]

OPTICAL_PLANE_SIZE = (3.0, 1.8)  # um, x and z extent of the mode plane
OPTICAL_MARGIN = 0.2  # um, the optical structures and the resampled fields reach this far past the plane
SAMPLING_DL = 0.01  # um, Cartesian resampling of the carriers and the temperature for the optical stage


def _default_parameters() -> dict[str, object]:
    return {
        name: parameter["default"]
        for name, parameter in TEMPLATE["parameters"].items()
    }


def _values(params) -> dict[str, object]:
    values = _default_parameters()
    unexpected = sorted(set(params) - set(values))
    if unexpected:
        raise ValueError(f"Unknown template parameter(s): {', '.join(unexpected)}")
    values.update(params)
    return values


def build(**params):
    """Build the first stage: the non-isothermal Charge simulation (a td.HeatChargeSimulation)."""
    return _build(_values(params))


def _layout(v):
    """Vertical positions (um): Si layer bottom at z = 0."""
    box_bottom = -v["box_thickness"]
    oxide_top = v["total_height"] + v["cladding_thickness"]
    return {
        "wafer_bottom": box_bottom - v["wafer_thickness"],
        "box_bottom": box_bottom,
        "oxide_top": oxide_top,
        "domain_top": oxide_top + 1.0,
    }


def _silicon_charge(v):
    """Semiconductor model of the notebook: constant mobilities, band gap and DOS; SRH only."""
    import tidy3d as td

    inf = td.inf
    half = v["slab_width"] / 2
    # Away from the P to P++ transition the boxes reach past the Si layer: a GaussianDoping decays
    # toward every box face except its source face.
    z_lo, z_hi = -0.5 * v["box_thickness"], v["total_height"] + 1.0
    edge, extra = v["heavy_doping_edge"], v["heavy_doping"]
    acceptors = [
        td.ConstantDoping.from_bounds(
            rmin=(-half - 0.5, -inf, z_lo), rmax=(half + 0.5, inf, z_hi), concentration=v["p_doping"]
        ),
        td.GaussianDoping.from_bounds(
            rmin=(-half - 0.5, -inf, z_lo), rmax=(-edge, inf, z_hi), concentration=extra,
            ref_con=v["p_doping"], width=v["heavy_doping_transition"], source="xmin",
        ),
        td.GaussianDoping.from_bounds(
            rmin=(edge, -inf, z_lo), rmax=(half + 0.5, inf, z_hi), concentration=extra,
            ref_con=v["p_doping"], width=v["heavy_doping_transition"], source="xmax",
        ),
    ]
    return td.SemiconductorMedium(
        permittivity=11.7,
        N_c=td.ConstantEffectiveDOS(N=2.86e19),
        N_v=td.ConstantEffectiveDOS(N=3.1e19),
        E_g=td.ConstantEnergyBandGap(eg=1.11),
        mobility_n=td.ConstantMobilityModel(mu=v["mobility_n"]),
        mobility_p=td.ConstantMobilityModel(mu=v["mobility_p"]),
        R=[td.ShockleyReedHallRecombination(tau_n=1e-8, tau_p=1e-8)],
        N_a=acceptors,
    )


def _build(v):
    import tidy3d as td

    voltages = [float(x) for x in v["bias_voltages"]]
    if not voltages:
        raise ValueError("bias_voltages needs at least one point.")
    if not 0 < v["slab_height"] < v["total_height"]:
        raise ValueError("slab_height must be between 0 and total_height.")
    half = v["slab_width"] / 2
    if not v["rib_width"] / 2 < v["heavy_doping_edge"] < half - v["contact_width"]:
        raise ValueError("heavy_doping_edge must lie between the rib edge and the inner contact edge.")
    if not v["slab_width"] < v["domain_width"]:
        raise ValueError("domain_width must be larger than slab_width.")

    z = _layout(v)
    inf = td.inf
    si_heat = td.SolidMedium.from_si_units(conductivity=v["k_si"], capacity=711, density=2330)
    si = td.MultiPhysicsMedium(charge=_silicon_charge(v), heat=si_heat, name="Si")
    # The wafer only conducts heat. An undoped semiconductor wafer without a contact would be a
    # floating charge region, so it is an insulator with the silicon heat properties.
    si_wafer = td.MultiPhysicsMedium(
        charge=td.ChargeInsulatorMedium(permittivity=11.7), heat=si_heat, name="Si_wafer"
    )
    sio2 = td.MultiPhysicsMedium(
        charge=td.ChargeInsulatorMedium(permittivity=3.9),
        heat=td.SolidMedium.from_si_units(conductivity=v["k_sio2"], capacity=709, density=2203),
        name="SiO2",
    )
    metal = td.MultiPhysicsMedium(charge=td.ChargeConductorMedium(conductivity=1.0), name="metal")
    air = td.MultiPhysicsMedium(heat=td.FluidMedium(), name="air")

    slab_h, rib_h = v["slab_height"], v["total_height"] - v["slab_height"]
    contact_h = 0.05
    structures = [
        td.Structure(
            name="oxide",
            geometry=td.Box.from_bounds((-inf, -inf, z["box_bottom"]), (inf, inf, z["oxide_top"])),
            medium=sio2,
        ),
        # The wafer runs past the domain bottom. wafer_thickness of it lies inside the domain.
        td.Structure(
            name="wafer",
            geometry=td.Box.from_bounds((-inf, -inf, z["wafer_bottom"] - 1.0), (inf, inf, z["box_bottom"])),
            medium=si_wafer,
        ),
        td.Structure(
            name="slab",
            geometry=td.Box(center=(0, 0, slab_h / 2), size=(v["slab_width"], inf, slab_h)),
            medium=si,
        ),
        td.Structure(
            name="rib",
            geometry=td.Box(center=(0, 0, slab_h + rib_h / 2), size=(v["rib_width"], inf, rib_h)),
            medium=si,
        ),
        td.Structure(
            name="contact_left",
            geometry=td.Box.from_bounds((-half, -inf, slab_h), (-half + v["contact_width"], inf, slab_h + contact_h)),
            medium=metal,
        ),
        td.Structure(
            name="contact_right",
            geometry=td.Box.from_bounds((half - v["contact_width"], -inf, slab_h), (half, inf, slab_h + contact_h)),
            medium=metal,
        ),
    ]

    ambient = v["ambient_temperature"]
    boundary_spec = [
        td.HeatChargeBoundarySpec(
            placement=td.StructureBoundary(structure="contact_left"),
            condition=td.VoltageBC(source=td.DCVoltageSource(voltage=voltages)),
        ),
        td.HeatChargeBoundarySpec(
            placement=td.StructureBoundary(structure="contact_right"),
            condition=td.VoltageBC(source=td.GroundVoltage()),
        ),
        td.HeatChargeBoundarySpec(
            placement=td.StructureStructureInterface(structures=["wafer", "oxide"]),
            condition=td.TemperatureBC(temperature=ambient),
        ),
        td.HeatChargeBoundarySpec(
            placement=td.MediumMediumInterface(mediums=["air", "SiO2"]),
            condition=td.ConvectionBC(
                ambient_temperature=ambient,
                transfer_coeff=v["top_transfer_coeff"] * 1e-12,  # W/(m^2 K) -> W/(um^2 K)
            ),
        ),
    ]

    domain_bottom, domain_top = z["wafer_bottom"], z["domain_top"]
    center = (0.0, 0.0, 0.5 * (domain_bottom + domain_top))
    monitors = [
        td.SteadyFreeCarrierMonitor(center=center, size=(inf, 0, inf), name="carriers", unstructured=True),
        td.TemperatureMonitor(center=center, size=(inf, 0, inf), name="temperature", unstructured=True),
        td.TemperatureMonitor(
            center=(0.0, 0.0, v["total_height"] / 2), size=(v["rib_width"], 0, v["total_height"]),
            name="T_core", unstructured=True,
        ),
    ]

    grid_spec = td.DistanceUnstructuredGrid(
        dl_interface=0.03,
        dl_bulk=0.3,
        distance_interface=0.03,
        distance_bulk=1.2,
        relative_min_dl=0,
        non_refined_structures=["wafer"],
        mesh_refinements=[
            td.GridRefinementRegion(
                center=(0, 0, v["total_height"] / 2),
                size=(v["slab_width"], inf, v["total_height"]),
                dl_internal=v["mesh_dl_si"],
                transition_thickness=0.1,
            )
        ],
    )

    return td.HeatChargeSimulation(
        center=center,
        size=(v["domain_width"], 0, domain_top - domain_bottom),
        medium=air,
        structures=structures,
        boundary_spec=boundary_spec,
        monitors=monitors,
        grid_spec=grid_spec,
        analysis_spec=td.SteadyChargeDCAnalysis(
            tolerance_settings=td.ChargeToleranceSpec(),
            convergence_dv=0.5,
            fermi_dirac=False,
        ),
    )


# ---------------------------------------------------------------------------
# Optical stage (cloud mode solves by default; local only on request)
# ---------------------------------------------------------------------------


def _optical_media(v, freq0):
    """Bare perturbable Si (heat + free carriers) and SiO2 (heat) media."""
    import tidy3d as td

    ambient = v["ambient_temperature"]
    n_si = float(td.material_library["cSi"]["Palik_NoLoss"].nk_model(frequency=freq0)[0])
    model = td.NedeljkovicSorefMashanovich(ref_freq=freq0)
    heat_si = td.LinearHeatPerturbation(coeff=v["dn_dT_si"], temperature_ref=ambient)
    # Bare PerturbationMedium objects: wrapped in a MultiPhysicsMedium they would be left unperturbed.
    silicon = td.PerturbationMedium.from_unperturbed(
        medium=td.Medium.from_nk(n=n_si, k=0, freq=freq0),
        perturbation_spec=td.IndexPerturbation(
            delta_n=model.delta_n().updated_copy(heat=heat_si), delta_k=model.delta_k(), freq=freq0
        ),
        name="Si_heat_free_carrier",
    )
    n_ox = float(td.material_library["SiO2"]["Palik_LowLoss"].nk_model(frequency=freq0)[0])
    oxide = td.PerturbationMedium.from_unperturbed(
        medium=td.Medium.from_nk(n=n_ox, k=0, freq=freq0),
        perturbation_spec=td.IndexPerturbation(
            delta_n=td.ParameterPerturbation(
                heat=td.LinearHeatPerturbation(coeff=v["dn_dT_sio2"], temperature_ref=ambient)
            ),
            freq=freq0,
        ),
        name="SiO2_heat",
    )
    return silicon, oxide


def _reference_mode_simulation(v, freq0):
    import tidy3d as td

    inf = td.inf
    silicon, oxide = _optical_media(v, freq0)
    slab_h, rib_h = v["slab_height"], v["total_height"] - v["slab_height"]
    plane_x, plane_z = OPTICAL_PLANE_SIZE
    center = (0, 0, 0.1)
    # The optical structures stop just past the mode plane, where the resampled fields still cover them.
    pad = 2 * OPTICAL_MARGIN
    structures = [
        td.Structure(
            name="cladding_opt",
            geometry=td.Box(center=center, size=(plane_x + pad, inf, plane_z + pad)),
            medium=oxide,
        ),
        td.Structure(
            name="slab_opt",
            geometry=td.Box(center=(0, 0, slab_h / 2), size=(min(v["slab_width"], plane_x + pad), inf, slab_h)),
            medium=silicon,
        ),
        td.Structure(
            name="rib_opt",
            geometry=td.Box(center=(0, 0, slab_h + rib_h / 2), size=(v["rib_width"], inf, rib_h)),
            medium=silicon,
        ),
    ]
    return td.ModeSimulation(
        center=center,
        size=(plane_x, 0, plane_z),
        structures=structures,
        medium=td.Medium(permittivity=oxide.permittivity),
        freqs=[freq0],
        mode_spec=td.ModeSpec(
            num_modes=1, num_pml=(12, 12), precision="double", target_neff=silicon.permittivity ** 0.5
        ),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=30, wavelength=v["wavelength"]),
    )


def _pin_grid(simulation):
    import tidy3d as td

    boundaries = simulation.grid.boundaries
    return simulation.updated_copy(grid_spec=td.GridSpec(
        grid_x=td.CustomGridBoundaries(coords=list(boundaries.x)),
        grid_y=td.CustomGridBoundaries(coords=list(boundaries.y)),
        grid_z=td.CustomGridBoundaries(coords=list(boundaries.z)),
    ))


def _fields_by_bias(tcad_data, base):
    """{bias: (electrons, holes, temperature)} as SpatialDataArrays on regular grids, or None.

    tcad_data: the Charge result of build(), or a mapping
    {bias: {"electrons": data, "holes": data, "temperature": data}} (cm^-3 and K).
    """
    import numpy as np
    import tidy3d as td

    if tcad_data is None:
        return None
    if isinstance(tcad_data, td.HeatChargeSimulationData):
        electrons = tcad_data["carriers"].electrons
        holes = tcad_data["carriers"].holes
        temperature = tcad_data["temperature"].temperature
        biases = [float(x) for x in electrons.values.coords["voltage"].values]
        fields = {
            b: (electrons.sel(voltage=b), holes.sel(voltage=b), temperature.sel(voltage=b)) for b in biases
        }
    else:
        fields = {
            float(b): (item["electrons"], item["holes"], item["temperature"]) for b, item in tcad_data.items()
        }

    (x_lo, _, z_lo), (x_hi, _, z_hi) = base.bounds
    m = OPTICAL_MARGIN
    # One regular grid for all three fields: perturbed_mediums_copy needs equal coordinates.
    xs = np.linspace(x_lo - m, x_hi + m, int(round((x_hi - x_lo + 2 * m) / SAMPLING_DL)) + 1)
    zs = np.linspace(z_lo - m, z_hi + m, int(round((z_hi - z_lo + 2 * m) / SAMPLING_DL)) + 1)

    def cartesian(data, fill_value):
        if isinstance(data, td.SpatialDataArray):
            return data
        # A dataset selected with .sel(voltage=v) keeps a length-1 voltage dimension, and
        # perturbed_mediums_copy accepts only a SpatialDataArray: drop the dimension and wrap it.
        resampled = data.interp(x=xs, y=0.0, z=zs, fill_value=fill_value)
        if "voltage" in resampled.dims:
            resampled = resampled.squeeze("voltage", drop=True)
        return td.SpatialDataArray(resampled)

    # Carriers exist only in the silicon: 0 outside it (the oxide has no carrier perturbation).
    # The temperature exists in every solid of the plane.
    return {
        b: (cartesian(e, 0.0), cartesian(h, 0.0), cartesian(t, "extrapolate"))
        for b, (e, h, t) in sorted(fields.items())
    }


def _adopt_mode_simulation(optical_sim, v, freq0):
    """Swap the Si-like and SiO2-like media of a user's mode simulation for perturbable copies."""
    import tidy3d as td

    if not isinstance(optical_sim, td.ModeSimulation) or optical_sim.size[1] != 0:
        raise ValueError("optical_sim must be a td.ModeSimulation in the x-z plane (size 0 along y).")
    silicon, oxide = _optical_media(v, freq0)
    structures, swapped = [], 0
    for structure in optical_sim.structures:
        n = float(abs(structure.medium.eps_model(freq0)) ** 0.5)
        if 3.3 < n < 3.6:
            structures.append(structure.updated_copy(medium=silicon))
            swapped += 1
        elif 1.38 < n < 1.55:
            structures.append(structure.updated_copy(medium=oxide))
        else:
            structures.append(structure)
    if not swapped:
        raise ValueError("optical_sim has no silicon structure (index 3.3-3.6) to perturb.")
    # optical_stage perturbs structures only. A Si-like or SiO2-like background medium, such as the
    # oxide cladding of rib_waveguide_mode, becomes a structure under all the others, like cladding_opt
    # in the template's own mode simulation, so it heats too. It ends where the resampled fields do.
    n = float(abs(optical_sim.medium.eps_model(freq0)) ** 0.5)
    background = silicon if 3.3 < n < 3.6 else oxide if 1.38 < n < 1.55 else None
    if background is not None:
        pad = 2 * OPTICAL_MARGIN
        size_x, _, size_z = optical_sim.size
        structures.insert(0, td.Structure(
            name="background_opt",
            geometry=td.Box(center=optical_sim.center, size=(size_x + pad, td.inf, size_z + pad)),
            medium=background,
        ))
    # Solve at the wavelength the perturbations are built for.
    return optical_sim.updated_copy(structures=structures, freqs=[freq0])


def optical_stage(tcad_data=None, optical_sim=None, **params):
    """Mode simulations of the heated, doped cross-section, one per bias (V on the left contact).

    tcad_data: the Charge result of build(), or a mapping
    {bias: {"electrons": data, "holes": data, "temperature": data}}. None returns
    {0.0: unperturbed mode simulation}. optical_sim: an optional td.ModeSimulation (normal y)
    of the same cross-section and coordinates; its silicon (index 3.3-3.6) becomes the heat and
    free-carrier medium and its oxide (1.38-1.55) the heat medium. A silicon or oxide background
    medium, such as the cladding of rib_waveguide_mode, becomes a structure over the plane, under
    all others, so it is perturbed too. Every returned mode simulation shares one pinned grid, so
    delta n_eff is not a grid artefact.
    """
    import tidy3d as td

    v = _values(params)
    freq0 = td.C_0 / v["wavelength"]
    if optical_sim is None:
        base = _reference_mode_simulation(v, freq0)
    else:
        base = _adopt_mode_simulation(optical_sim, v, freq0)
    base = _pin_grid(base)
    fields = _fields_by_bias(tcad_data, base)
    if fields is None:
        return {0.0: base}
    stage = {}
    for bias, (electrons, holes, temperature) in fields.items():
        scene = base.scene.perturbed_mediums_copy(
            electron_density=electrons, hole_density=holes, temperature=temperature
        )
        stage[bias] = base.updated_copy(structures=scene.structures)
    return stage


def temperatures(tcad_data):
    """{bias: {"peak_K": highest temperature, "core_mean_K": mean over the rib}} from the Charge result."""
    import numpy as np

    field = tcad_data["temperature"].temperature
    core = tcad_data["T_core"].temperature
    result = {}
    for b in field.values.coords["voltage"].values:
        peak = float(np.nanmax(np.asarray(field.sel(voltage=b).values)))
        mean = float(np.nanmean(np.asarray(core.sel(voltage=b).values)))
        result[float(b)] = {"peak_K": peak, "core_mean_K": mean}
    return result


def figures_of_merit(*, n_eff, current, temperature=None, reference_bias=0.0, target_bias=None, **params):
    """Heater metrics from solved effective indices and the Charge current.

    n_eff: {bias_V: complex n_eff}; current: {bias_V: A/um} from the Charge stage;
    temperature: optional output of temperatures(data). reference_bias defaults to 0 V and must be
    one of the biases, target_bias defaults to the largest, or to the
    one farthest from the reference when none is above it. The phase is fitted as linear in the
    electrical power, through the reference. Returns floats keyed by metric name with the unit in
    the name.
    """
    import math

    v = _values(params)
    wavelength, length = v["wavelength"], v["heater_length"]
    keys = {float(b): complex(n) for b, n in n_eff.items()}
    currents = {float(b): float(i) for b, i in current.items()}
    reference = float(reference_bias)
    # Without target_bias: the largest bias, or the one farthest from the reference when none is above it.
    target = (
        max(keys, key=lambda b: (b > reference, abs(b - reference)))
        if target_bias is None
        else float(target_bias)
    )
    if reference not in keys or target not in keys or target == reference:
        raise ValueError(
            "n_eff must contain distinct reference_bias and target_bias entries: reference "
            f"{reference:g} V, target {target:g} V, biases {sorted(keys)}."
        )
    heated = sorted(b for b in keys if b != reference)
    power_w = {b: abs(b * currents[b]) * length for b in keys}  # W over the heater length
    delta = {b: keys[b].real - keys[reference].real for b in heated}
    phase = {b: 2 * math.pi * delta[b] * length / wavelength for b in heated}
    extra_power = {b: power_w[b] - power_w[reference] for b in heated}
    # Least-squares slope of phase against power, through the reference point.
    power_squares = sum(extra_power[b] ** 2 for b in heated)
    slope = sum(extra_power[b] * phase[b] for b in heated) / power_squares if power_squares else 0.0

    def loss_db_per_cm(n):
        return 10 * math.log10(math.e) * 4 * math.pi * n.imag / (wavelength * 1e-4)

    result = {
        "delta_n_eff_target": delta[target],
        "phase_target_rad": phase[target],
        "phase_per_mW_rad": slope * 1e-3,
        "p_pi_mW": math.pi / slope * 1e3 if slope else math.inf,
        "current_target_mA": abs(currents[target]) * length * 1e3,
        "power_target_mW": power_w[target] * 1e3,
        "resistance_ohm": abs(target / currents[target]) / length if currents[target] else math.inf,
        "loss_reference_dB_per_cm": loss_db_per_cm(keys[reference]),
        "loss_target_dB_per_cm": loss_db_per_cm(keys[target]),
    }
    if temperature is not None:
        result["peak_temperature_target_K"] = temperature[target]["peak_K"]
        result["core_temperature_rise_target_K"] = temperature[target]["core_mean_K"] - v["ambient_temperature"]
    return result
