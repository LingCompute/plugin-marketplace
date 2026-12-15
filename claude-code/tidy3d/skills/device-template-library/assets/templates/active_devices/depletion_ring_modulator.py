from __future__ import annotations


TEMPLATE = {
    "id": "depletion_ring_modulator",
    "name": "Carrier-Depletion Microring Modulator (CHARGE)",
    "category": "active_devices",
    "sim_type": "HEAT_CHARGE",
    "description": (
        "Two-stage model of a silicon microring modulator with a lateral PN junction in the ring "
        "waveguide. Stage 1 is a 2D drift-diffusion (Charge) solve of the rib cross-section under "
        "reverse bias. Stage 2 (optical_stage) converts the carriers into an index change and "
        "returns one mode simulation per bias, with the group index, solved in the cloud by default (one batch, or locally only on request). "
        "figures_of_merit then applies the all-pass ring model: resonance shift (pm/V), FSR, "
        "loaded Q, and the extinction ratio and insertion loss for a laser on the resonance flank. "
        "The straight cross-section stands in for the bend. A full-ring FDTD with the perturbed "
        "media is possible but costs far more."
    ),
    "tags": [
        "active", "modulator", "ring", "microring", "resonator", "carrier depletion", "PN junction",
        "HEAT_CHARGE", "CHARGE", "TCAD", "SOI", "rib", "pm/V",
    ],
    "platform": "SOI",
    "wavelength_range": [1.3, 1.6],
    "parameters": {
        "rib_width":           {"default": 0.5,   "unit": "um",    "label": "Rib width"},
        "total_height":        {"default": 0.22,  "unit": "um",    "label": "Si layer height (rib top)"},
        "slab_height":         {"default": 0.09,  "unit": "um",    "label": "Slab height"},
        "slab_width":          {"default": 4.0,   "unit": "um",    "label": "Slab width, contact to contact"},
        "contact_width":       {"default": 0.4,   "unit": "um",    "label": "Width of each metal contact on the slab ends"},
        "p_doping":            {"default": 5e17,  "unit": "cm^-3", "label": "P-side acceptor concentration"},
        "n_doping":            {"default": 5e17,  "unit": "cm^-3", "label": "N-side donor concentration"},
        "junction_offset":     {"default": 0.0,   "unit": "um",    "label": "Junction position from the rib center (+x = into the N side)"},
        "contact_doping":      {"default": 1e20,  "unit": "cm^-3", "label": "P++/N++ concentration next to each contact"},
        "contact_doping_width": {"default": 0.4,  "unit": "um",    "label": "Width of the P++/N++ regions inside the slab (0 = none)"},
        "bias_voltages":       {"default": [-0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 2.5], "unit": "V",
                                "label": "Voltage on the N contact, P contact grounded: positive = reverse bias. A uniform grid one step past 0 V and 2 V, so C at 0, 1 and 2 V are central differences"},
        "temperature":         {"default": 300.0, "unit": "K",     "label": "Device temperature (isothermal)"},
        "wavelength":          {"default": 1.55,  "unit": "um",    "label": "Resonance wavelength at the reference bias"},
        "junction_mesh_dl":    {"default": 0.005, "unit": "um",    "label": "Mesh size in the refined junction region"},
        "ring_radius":         {"default": 10.0,  "unit": "um",    "label": "Ring radius"},
        "junction_fraction":   {"default": 0.75,  "unit": "",      "label": "Fraction of the circumference with the junction"},
        "power_coupling":      {"default": 0.03,  "unit": "",      "label": "Bus-ring power coupling kappa^2"},
        "passive_loss_dB_per_cm": {"default": 3.0, "unit": "dB/cm", "label": "Loss of the ring outside the junction (bends, roughness)"},
    },
    "monitors": [
        {"name": "carriers",    "type": "SteadyFreeCarrierMonitor", "purpose": "Electron and hole densities (cm^-3) per bias, whole cross-section, for the optical stage"},
        {"name": "potential",   "type": "SteadyPotentialMonitor",   "purpose": "Electrostatic potential per bias"},
        {"name": "capacitance", "type": "SteadyCapacitanceMonitor", "purpose": "Junction capacitance per unit length (fF/um) per bias: the central difference of the charge over the neighbouring biases"},
    ],
    "suggested_analyses": [
        "Check convergence first: data.device_characteristics.dc_convergence.converged must be True at every bias",
        "Run optical_stage(tcad_data=data, **params), solve them as one cloud web.Batch (estimate and consent first, and .run_local() only when the user asks), and keep n_eff and n_group (modes.n_group)",
        "figures_of_merit(n_eff=..., n_group=..., capacitance=..., target_bias=1.0): resonance shift and pm/V, FSR, loaded Q, ER and IL at the best laser detuning, ring capacitance",
        "Ring capacitance = C (fF/um) * junction_fraction * 2*pi*ring_radius. A ring is usually limited by its RC time or its photon lifetime",
        "Thermal drift (~70 pm/K for Si) is larger than the electro-optic shift per volt: plan a heater or a lock",
    ],
    "references": [
        "https://www.flexcompute.com/tidy3d/examples/notebooks/ChargeSolver/",
        "W. Bogaerts et al., Laser Photonics Rev. 6, 47 (2012): all-pass ring transmission",
        "M. Nedeljkovic, R. Soref, G. Mashanovich, IEEE Photonics Journal 3, 1171 (2011)",
    ],
    "notes": (
        "Requires tidy3d 2.13 or later and the optional vtk package (pip install 'tidy3d[vtk]') for the "
        "optical stage. Cross-section in the x-z plane, propagation along y. The bend is not modelled, which "
        "is a good approximation for ring_radius above about 5 um. Bias sign: the swept voltage is on the N "
        "contact and the P contact is grounded, so a positive value is a reverse bias. Silicon is the material "
        "library's Si_MultiPhysics (Slotboom band-gap narrowing) with Fermi-Dirac statistics for the 1e20 "
        "cm^-3 contact regions. The P++/N++ boxes start inside the metal, so each contact face carries "
        "the contact doping, and every doping box runs to infinity in z. The solve uses the default "
        "ChargeToleranceSpec (rel_tol 1e-10) and the default direct linear solver. "
        "The capacitance monitor gives C at a bias as the central difference of the charge over the two "
        "neighbouring biases, [Q(V_next) - Q(V_previous)] / (V_next - V_previous), and a one-sided "
        "difference at the first and the last bias. The default grid is uniform in 0.5 V steps from -0.5 V "
        "to 2.5 V, so C at 0, 1 and 2 V are central differences. Keep the grid uniform with one step beyond "
        "every bias you read. "
        "The Charge solve is a two-step cloud job, a mesh step and then the solve, each estimated and "
        "consented: job = web.Job(simulation=build(**params), task_name='ring_junction'); job.estimate_cost() "
        "(the mesh step, about 0.025 FC: show it and ask); job.step(); job.estimate_cost() (the solve: show "
        "the typical and the maximum cost and ask); after the yes, data = job.step(). The reference run "
        "estimated the solve at 0.028 FC typical and 0.16 FC maximum and billed 0.025 FC. Check data.device_characteristics.dc_convergence.converged "
        "at every bias before you use any result. The optical stage runs by default as one cloud batch, also "
        "billed (one estimate and consent): "
        "stage = optical_stage(tcad_data=data, **params); "
        "batch = web.Batch(simulations={f'v{v:g}': ms for v, ms in stage.items()}); batch.estimate_cost() (free: show it and ask); after the yes, res = batch.run(path_dir='optics'); "
        "solved = {v: res[f'v{v:g}'] for v in stage} (ms.run_local() only when the user asks); "
        "n_eff = {v: complex(d.modes.n_complex.isel(mode_index=0, f=0)) for v, d in solved.items()}; "
        "n_group = float(solved[0.0].modes.n_group.isel(mode_index=0, f=0)); "
        "cap = data['capacitance']; "
        "C = {float(v): abs(0.5 * (float(e) + float(h))) for v, e, h in zip(cap.electron_capacitance.v.values, "
        "cap.electron_capacitance.values, cap.hole_capacitance.values)}; "
        "fom = figures_of_merit(n_eff=n_eff, n_group=n_group, capacitance=C, target_bias=1.0, **params). "
        "Without target_bias the target is the largest bias, the extra 2.5 V point. The capacitance monitor "
        "needs at least two bias points. VALIDATION holds one Flexcompute reference simulation of this "
        "template with its defaults (not independently validated)."
    ),
}

STAGES = ("charge", "optics")

# Each entry lists in "params" the parameters it was computed with: overrides of the
# defaults, and {} means the defaults. Reproduce an entry with build(**entry["params"]) and
# use the same params in every later stage. A run with other parameters is a different
# device: do not compare it with the entry.
VALIDATION = [
    {"metric": "resonance_efficiency_pm_per_V", "expected": 18.74, "rel_tol": 0.10, "params": {}, "target_bias": 1.0,
     "source": "Flexcompute reference simulation (this template with its defaults, tidy3d 2.13.0, default direct linear solver): 0 V to 1 V reverse, all 7 biases converged. Range check: symmetric-junction "
               "depletion rings give about 25 pm/V near 0 V (Rahim et al., 2021 review), and this run lands "
               "25 % below it. A plain lateral junction gives tens of pm/V, never about 1 nm/V"},
]

OPTICAL_PLANE_SIZE = (3.0, 1.8)  # um, x and z extent of the mode plane
CARRIER_SAMPLING_DL = 0.005  # um, Cartesian resampling of the carrier data for the optical stage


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
    """Build the Charge stage (a td.HeatChargeSimulation) described by this template."""
    return _build(**_values(params))


def _build(
    *,
    rib_width,
    total_height,
    slab_height,
    slab_width,
    contact_width,
    p_doping,
    n_doping,
    junction_offset,
    contact_doping,
    contact_doping_width,
    bias_voltages,
    temperature,
    wavelength,
    junction_mesh_dl,
    ring_radius,
    junction_fraction,
    power_coupling,
    passive_loss_dB_per_cm,
):
    import tidy3d as td

    voltages = [float(v) for v in bias_voltages]
    if not 0 < junction_fraction <= 1:
        raise ValueError("junction_fraction must be in (0, 1].")
    if not 0 < power_coupling < 1:
        raise ValueError("power_coupling must be in (0, 1).")
    if ring_radius <= 0:
        raise ValueError("ring_radius must be positive.")
    if len(voltages) < 2:
        raise ValueError("bias_voltages needs at least two points: the capacitance is dQ/dV between them.")
    if not 0 < slab_height < total_height:
        raise ValueError("slab_height must be between 0 and total_height.")
    half_slab = slab_width / 2
    inner_contact = half_slab - contact_width
    if not rib_width / 2 < inner_contact:
        raise ValueError("The contacts must stay outside the rib: increase slab_width or reduce contact_width.")
    if not abs(junction_offset) < inner_contact:
        raise ValueError("junction_offset must lie between the two contacts.")

    inf = td.inf
    # Doping boxes span all of z and y; boxes add up. P is x < junction, N is x > junction. The P++/N++
    # boxes start inside the metal, so the contact face carries the contact doping.
    acceptors = [
        td.ConstantDoping.from_bounds(
            rmin=(-half_slab, -inf, -inf), rmax=(junction_offset, inf, inf), concentration=p_doping
        )
    ]
    donors = [
        td.ConstantDoping.from_bounds(
            rmin=(junction_offset, -inf, -inf), rmax=(half_slab, inf, inf), concentration=n_doping
        )
    ]
    if contact_doping_width > 0:
        acceptors.append(td.ConstantDoping.from_bounds(
            rmin=(-half_slab, -inf, -inf),
            rmax=(min(-inner_contact + contact_doping_width, junction_offset), inf, inf),
            concentration=contact_doping,
        ))
        donors.append(td.ConstantDoping.from_bounds(
            rmin=(max(inner_contact - contact_doping_width, junction_offset), -inf, -inf),
            rmax=(half_slab, inf, inf),
            concentration=contact_doping,
        ))

    si_charge = td.material_library["cSi"].variants["Si_MultiPhysics"].medium.charge
    si = td.MultiPhysicsMedium(charge=si_charge.updated_copy(N_a=acceptors, N_d=donors), name="Si")
    sio2 = td.MultiPhysicsMedium(charge=td.ChargeInsulatorMedium(permittivity=3.9), name="SiO2")
    metal = td.MultiPhysicsMedium(charge=td.ChargeConductorMedium(conductivity=1.0), name="metal")

    rib_height = total_height - slab_height
    slab = td.Structure(
        geometry=td.Box(center=(0, 0, slab_height / 2), size=(slab_width, inf, slab_height)),
        medium=si,
        name="slab",
    )
    rib = td.Structure(
        geometry=td.Box(center=(0, 0, slab_height + rib_height / 2), size=(rib_width, inf, rib_height)),
        medium=si,
        name="rib",
    )
    # Ohmic contacts replace the outer ends of the slab, far from the optical mode.
    contact_p = td.Structure(
        geometry=td.Box(center=(-half_slab + contact_width / 2, 0, total_height / 2),
                        size=(contact_width, inf, total_height)),
        medium=metal,
        name="contact_p",
    )
    contact_n = td.Structure(
        geometry=td.Box(center=(half_slab - contact_width / 2, 0, total_height / 2),
                        size=(contact_width, inf, total_height)),
        medium=metal,
        name="contact_n",
    )

    boundary_spec = [
        td.HeatChargeBoundarySpec(
            placement=td.StructureBoundary(structure="contact_p"),
            condition=td.VoltageBC(source=td.GroundVoltage()),
        ),
        td.HeatChargeBoundarySpec(
            placement=td.StructureBoundary(structure="contact_n"),
            condition=td.VoltageBC(source=td.DCVoltageSource(voltage=voltages)),
        ),
    ]

    center = (0, 0, total_height / 2)
    monitors = [
        td.SteadyFreeCarrierMonitor(center=center, size=(inf, 0, inf), name="carriers", unstructured=True),
        td.SteadyPotentialMonitor(center=center, size=(inf, 0, inf), name="potential", unstructured=True),
        td.SteadyCapacitanceMonitor(center=center, size=(inf, 0, inf), name="capacitance"),
    ]

    # The depletion edges move by tens of nm and the Debye length is ~6 nm at 5e17 cm^-3, so the
    # junction region needs a few-nm mesh; relative_min_dl=0 stops it being clamped to the domain size.
    grid_spec = td.DistanceUnstructuredGrid(
        dl_interface=0.01,
        dl_bulk=0.15,
        distance_interface=0.05,
        distance_bulk=0.6,
        relative_min_dl=0,
        mesh_refinements=[
            td.GridRefinementRegion(
                center=(junction_offset, 0, total_height / 2),
                size=(0.8, inf, total_height + 0.1),
                dl_internal=junction_mesh_dl,
                transition_thickness=0.25,
            )
        ],
    )

    return td.HeatChargeSimulation(
        center=(0, 0, 0.1),
        size=(slab_width + 0.4, 0, 1.8),
        medium=sio2,
        structures=[slab, rib, contact_p, contact_n],
        boundary_spec=boundary_spec,
        monitors=monitors,
        grid_spec=grid_spec,
        analysis_spec=td.IsothermalSteadyChargeDCAnalysis(
            temperature=temperature,
            convergence_dv=0.5,
            fermi_dirac=True,
            tolerance_settings=td.ChargeToleranceSpec(),
        ),
    )


def optical_stage(tcad_data=None, optical_sim=None, **params):
    """Mode simulations of the perturbed cross-section, one per bias (V on the N contact).

    tcad_data: the Charge result of build(), or a mapping {bias: {"electrons": data, "holes": data}}
    with densities in cm^-3. None returns {0.0: unperturbed mode simulation}.
    optical_sim: optional td.ModeSimulation (normal y) of the same cross-section, for example the
    rib_waveguide_mode template; its silicon (index 3.3-3.6) becomes the free-carrier medium.
    Every returned mode simulation shares one pinned grid, so delta n_eff is not a grid artefact,
    and computes the group index (modes.n_group) for the ring model.
    """
    import tidy3d as td

    values = _values(params)
    freq0 = td.C_0 / values["wavelength"]
    silicon = _free_carrier_silicon(freq0)
    if optical_sim is None:
        base = _default_mode_simulation(values, silicon, freq0)
    else:
        base = _adopt_mode_simulation(optical_sim, silicon, freq0)
    base = _pin_grid(base)
    carriers = _carriers_by_bias(tcad_data, base)
    if carriers is None:
        return {0.0: base}
    stage = {}
    for bias, (electrons, holes) in carriers.items():
        scene = base.scene.perturbed_mediums_copy(electron_density=electrons, hole_density=holes)
        stage[bias] = base.updated_copy(structures=scene.structures)
    return stage


def _free_carrier_silicon(freq0):
    import tidy3d as td

    n_si = float(td.material_library["cSi"]["Palik_NoLoss"].nk_model(frequency=freq0)[0])
    model = td.NedeljkovicSorefMashanovich(ref_freq=freq0)
    # A bare PerturbationMedium: wrapped in a MultiPhysicsMedium it would be silently left unperturbed.
    return td.PerturbationMedium.from_unperturbed(
        medium=td.Medium.from_nk(n=n_si, k=0, freq=freq0),
        perturbation_spec=td.IndexPerturbation(
            delta_n=model.delta_n(), delta_k=model.delta_k(), freq=freq0
        ),
        name="Si_free_carrier",
    )


def _default_mode_simulation(values, silicon, freq0):
    import tidy3d as td

    inf = td.inf
    slab_height = values["slab_height"]
    rib_height = values["total_height"] - slab_height
    structures = [
        td.Structure(
            geometry=td.Box(center=(0, 0, slab_height / 2), size=(values["slab_width"], inf, slab_height)),
            medium=silicon,
            name="slab",
        ),
        td.Structure(
            geometry=td.Box(center=(0, 0, slab_height + rib_height / 2),
                            size=(values["rib_width"], inf, rib_height)),
            medium=silicon,
            name="rib",
        ),
    ]
    oxide = td.material_library["SiO2"]["Palik_LowLoss"]
    plane_x, plane_z = OPTICAL_PLANE_SIZE
    return td.ModeSimulation(
        center=(0, 0, 0.1),
        size=(plane_x, 0, plane_z),
        structures=structures,
        medium=td.Medium(permittivity=float(oxide.eps_model(freq0).real)),
        freqs=[freq0],
        mode_spec=td.ModeSpec(
            num_modes=1, num_pml=(12, 12), precision="double", target_neff=silicon.permittivity ** 0.5,
            group_index_step=True,
        ),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=30, wavelength=values["wavelength"]),
    )


def _adopt_mode_simulation(optical_sim, silicon, freq0):
    import tidy3d as td

    if not isinstance(optical_sim, td.ModeSimulation) or optical_sim.size[1] != 0:
        raise ValueError("optical_sim must be a td.ModeSimulation in the x-z plane (size 0 along y).")
    structures, swapped = [], 0
    for structure in optical_sim.structures:
        n = float(abs(structure.medium.eps_model(freq0)) ** 0.5)
        is_silicon = 3.3 < n < 3.6
        swapped += is_silicon
        structures.append(structure.updated_copy(medium=silicon) if is_silicon else structure)
    if not swapped:
        raise ValueError("optical_sim has no silicon structure (index 3.3-3.6) to perturb.")
    mode_spec = optical_sim.mode_spec
    if not mode_spec.group_index_step:
        mode_spec = mode_spec.updated_copy(group_index_step=True)
    return optical_sim.updated_copy(structures=structures, freqs=[freq0], mode_spec=mode_spec)


def _pin_grid(simulation):
    import tidy3d as td

    boundaries = simulation.grid.boundaries
    return simulation.updated_copy(grid_spec=td.GridSpec(
        grid_x=td.CustomGridBoundaries(coords=list(boundaries.x)),
        grid_y=td.CustomGridBoundaries(coords=list(boundaries.y)),
        grid_z=td.CustomGridBoundaries(coords=list(boundaries.z)),
    ))


def _carriers_by_bias(tcad_data, base):
    """{bias: (electrons, holes)} on a Cartesian grid over the perturbable silicon, or None."""
    import numpy as np
    import tidy3d as td

    if tcad_data is None:
        return None
    if isinstance(tcad_data, td.HeatChargeSimulationData):
        electrons = tcad_data["carriers"].electrons
        holes = tcad_data["carriers"].holes
        biases = [float(v) for v in electrons.values.coords["voltage"].values]
        fields = {v: (electrons.sel(voltage=v), holes.sel(voltage=v)) for v in biases}
    else:
        fields = {float(v): (pair["electrons"], pair["holes"]) for v, pair in tcad_data.items()}

    silicon = [s for s in base.structures if isinstance(s.medium, td.PerturbationMedium)]
    (x_lo, _, z_lo), (x_hi, _, z_hi) = base.bounds
    s_lo = np.min([s.geometry.bounds[0] for s in silicon], axis=0)
    s_hi = np.max([s.geometry.bounds[1] for s in silicon], axis=0)
    x_lo, x_hi = max(x_lo, s_lo[0]), min(x_hi, s_hi[0])
    z_lo, z_hi = max(z_lo, s_lo[2]), min(z_hi, s_hi[2])
    xs = np.linspace(x_lo, x_hi, int(round((x_hi - x_lo) / CARRIER_SAMPLING_DL)) + 1)
    zs = np.linspace(z_lo, z_hi, int(round((z_hi - z_lo) / CARRIER_SAMPLING_DL)) + 1)

    def cartesian(data):
        if isinstance(data, td.SpatialDataArray):
            return data
        # Interpolating unstructured data onto the optical Yee grid is slow; a regular grid is not.
        # A dataset selected with .sel(voltage=v) keeps a length-1 voltage dimension, and
        # perturbed_mediums_copy accepts only a SpatialDataArray: drop the dimension and wrap it.
        resampled = data.interp(x=xs, y=0.0, z=zs)
        if "voltage" in resampled.dims:
            resampled = resampled.squeeze("voltage", drop=True)
        return td.SpatialDataArray(resampled)

    return {bias: (cartesian(e), cartesian(h)) for bias, (e, h) in sorted(fields.items())}


def figures_of_merit(*, n_eff, n_group, capacitance=None, reference_bias=0.0, target_bias=None,
                     laser_detuning_pm=None, **params):
    """Ring-modulator metrics from solved effective indices (all-pass ring model).

    n_eff: {bias_V: complex n_eff} of the junction cross-section; n_group: group index at the
    reference bias. capacitance: optional {bias_V: fF/um}. target_bias defaults to the largest
    reverse bias (without one, the bias farthest from the reference), and VALIDATION reads 1.0. laser_detuning_pm: laser offset from the reference
    resonance, and None picks the detuning with the largest transmission change. Returns floats keyed
    by name with the unit.
    """
    import math

    import numpy as np

    values = _values(params)
    wavelength = values["wavelength"]  # um
    keys = {float(v): complex(n) for v, n in n_eff.items()}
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
    n_g = float(n_group)
    circumference = 2 * math.pi * values["ring_radius"]  # um
    fraction = values["junction_fraction"]
    r = math.sqrt(1 - values["power_coupling"])
    passive_alpha = values["passive_loss_dB_per_cm"] / (10 * math.log10(math.e)) * 1e-4  # 1/um

    def round_trip_amplitude(n):
        alpha_junction = 4 * math.pi * n.imag / wavelength  # 1/um, power
        power_loss = alpha_junction * fraction * circumference + passive_alpha * (1 - fraction) * circumference
        return math.exp(-power_loss / 2)

    def transmission(detuning_um, a):
        # phase offset from resonance: 2*pi * n_g * L * detuning / lambda^2
        phi = 2 * np.pi * n_g * circumference * detuning_um / wavelength ** 2
        return (a * a + r * r - 2 * a * r * np.cos(phi)) / (1 + (a * r) ** 2 - 2 * a * r * np.cos(phi))

    delta_n = (keys[target] - keys[reference]).real
    shift_um = wavelength * fraction * delta_n / n_g  # red shift for delta_n > 0
    a_ref, a_tgt = round_trip_amplitude(keys[reference]), round_trip_amplitude(keys[target])
    fwhm_um = (1 - r * a_ref) * wavelength ** 2 / (math.pi * n_g * circumference * math.sqrt(r * a_ref))

    if laser_detuning_pm is None:
        detunings = np.linspace(-3 * fwhm_um, 3 * fwhm_um + abs(shift_um), 4001)
        change = np.abs(transmission(detunings - shift_um, a_tgt) - transmission(detunings, a_ref))
        detuning_um = float(detunings[int(np.argmax(change))])
    else:
        detuning_um = laser_detuning_pm * 1e-6
    t_ref = float(transmission(detuning_um, a_ref))
    t_tgt = float(transmission(detuning_um - shift_um, a_tgt))
    t_high, t_low = max(t_ref, t_tgt), max(min(t_ref, t_tgt), 1e-12)

    result = {
        "delta_n_eff": delta_n,
        "resonance_shift_pm": shift_um * 1e6,
        "resonance_efficiency_pm_per_V": shift_um * 1e6 / abs(target - reference),
        "free_spectral_range_nm": wavelength ** 2 / (n_g * circumference) * 1e3,
        "fwhm_pm": fwhm_um * 1e6,
        "loaded_q": wavelength / fwhm_um,
        "laser_detuning_pm": detuning_um * 1e6,
        "transmission_reference": t_ref,
        "transmission_target": t_tgt,
        "extinction_ratio_dB": 10 * math.log10(t_high / t_low),
        "insertion_loss_dB": -10 * math.log10(t_high),
    }
    if capacitance is not None:
        caps = {float(v): float(c) for v, c in capacitance.items()}
        junction_length = fraction * circumference
        result["ring_capacitance_reference_fF"] = caps[reference] * junction_length
        result["ring_capacitance_target_fF"] = caps[target] * junction_length
    return result
