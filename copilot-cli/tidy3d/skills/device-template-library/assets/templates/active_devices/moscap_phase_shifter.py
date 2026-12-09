from __future__ import annotations


TEMPLATE = {
    "id": "moscap_phase_shifter",
    "name": "MOS-Capacitor (SISCAP) Accumulation Phase Shifter (CHARGE)",
    "category": "active_devices",
    "sim_type": "HEAT_CHARGE",
    "description": (
        "Two-stage model of the silicon-insulator-silicon capacitor (SISCAP) phase shifter of the "
        "SISCAPModulator example at 1310 nm: a p-type polysilicon layer over an n-type SOI layer, "
        "overlapping across a 5 nm gate oxide. Forward bias piles holes and electrons up in nm-thin "
        "accumulation layers on both sides of the oxide. Stage 1 is a 2D drift-diffusion (Charge) solve "
        "of the x-z cross-section with Fermi-Dirac statistics: carriers and the capacitance per unit "
        "length. Stage 2 (optical_stage) converts the carriers into an index change on a 0.0125 nm "
        "optical grid across the gate and returns one mode simulation per bias, solved in the cloud by "
        "default as one batch (locally only on request). figures_of_merit gives delta n_eff over the "
        "bias swing, deg/mm, V_pi*L and the loss."
    ),
    "tags": [
        "active", "modulator", "phase shifter", "MOS capacitor", "SISCAP", "accumulation",
        "HEAT_CHARGE", "CHARGE", "TCAD", "SOI", "polysilicon", "gate oxide", "capacitance", "VpiL",
    ],
    "platform": "SOI",
    "wavelength_range": [1.3, 1.6],
    "parameters": {
        "overlap_width":   {"default": 0.5,   "unit": "um",    "label": "Width over which the two silicon layers overlap"},
        "bottom_height":   {"default": 0.11,  "unit": "um",    "label": "n-type crystalline Si (SOI) thickness"},
        "gate_oxide":      {"default": 0.005, "unit": "um",    "label": "Gate oxide thickness"},
        "top_height":      {"default": 0.11,  "unit": "um",    "label": "p-type polysilicon thickness"},
        "layer_extent":    {"default": 3.0,   "unit": "um",    "label": "Lateral extent of each layer from the centre, out to its contact"},
        "heavy_start":     {"default": 1.5,   "unit": "um",    "label": "|x| where the N++/P++ contact doping starts"},
        "body_doping":     {"default": 5e17,  "unit": "cm^-3", "label": "Doping of both active layers (donors in the SOI, acceptors in the polysilicon)"},
        "contact_doping":  {"default": 1e19,  "unit": "cm^-3", "label": "Doping added in the N++/P++ contact regions, on top of the body doping"},
        "bias_voltages":   {"default": [0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4], "unit": "V",
                            "label": "Voltage on the p-type polysilicon contact, n-type SOI contact grounded: positive = accumulation"},
        "temperature":     {"default": 300.0, "unit": "K",     "label": "Device temperature (isothermal)"},
        "wavelength":      {"default": 1.31,  "unit": "um",    "label": "Optical wavelength (free-carrier model valid 1.3-14 um)"},
        "gate_mesh_dl":    {"default": 0.0004, "unit": "um",   "label": "Charge mesh size in the 20 nm band around the gate oxide"},
    },
    "monitors": [
        {"name": "capacitance", "type": "SteadyCapacitanceMonitor", "purpose": "Capacitance per unit length (fF/um) from the charge at neighbouring biases"},
        {"name": "carriers",    "type": "SteadyFreeCarrierMonitor", "purpose": "Electron and hole densities (cm^-3) per bias, whole cross-section, for the optical stage"},
        {"name": "potential",   "type": "SteadyPotentialMonitor",   "purpose": "Electrostatic potential per bias"},
    ],
    "suggested_analyses": [
        "Check data.device_characteristics.dc_convergence: every bias must converge before C(V) or the optical stage is used",
        "C(V) = |0.5*(C_e + C_h)| from data['capacitance'] in fF/um. The electron and hole curves agree in this layout "
        "(within 0.5 % in the reference run). C rises toward C_ox = 3.9*eps0*overlap_width/gate_oxide in accumulation",
        "Run optical_stage(tcad_data=data, **params), solve the mode simulations as one cloud web.Batch (estimate and get consent first, and use .run_local() only when the user asks), then figures_of_merit(n_eff=..., capacitance=...)",
        "delta n_eff, deg/mm and V_pi*L over the 1.2 V to 2.2 V swing, and the loss in dB/mm at both ends",
        "Series resistance and RC bandwidth: an IsothermalSSACAnalysis at the drive biases with the equivalent-circuit fit of the SISCAPModulator example",
        "Thinner oxide raises C_ox and the efficiency but also the capacitance per length (RC)",
    ],
    "references": [
        "https://www.flexcompute.com/tidy3d/examples/notebooks/SISCAPModulator/",
        "M. Webster et al., Group IV Photonics (2014): SISCAP V_pi*L < 2 V*mm at 1310 nm",
        "M. Nedeljkovic, R. Soref, G. Mashanovich, IEEE Photonics Journal 3, 1171 (2011)",
        "C. Lombardi et al., IEEE Trans. Computer-Aided Design 7, 1164 (1988): surface mobility and oxide fixed charge",
        "I. Charlet, PhD thesis, Universite Paris-Saclay (2021), HAL tel-03369829: polysilicon mobility",
        "M. J. Kerr, PhD thesis, Australian National University (2002): surface recombination on thermal oxide",
    ],
    "notes": (
        "Requires tidy3d >= 2.13, the minimum version of the SISCAPModulator example it reproduces, and the "
        "optional vtk package (pip install 'tidy3d[vtk]') for the optical stage. Cross-section in the x-z plane, "
        "propagation along y. The gate is the p-type polysilicon layer, a semiconductor, as in the example. "
        "Bias sign: the swept voltage is on the polysilicon contact and the SOI contact is grounded, so a positive "
        "value accumulates holes above the oxide and electrons below it. Materials follow the example. The SOI "
        "layer is library silicon with the Lombardi surface mobility on both carriers, the polysilicon is library "
        "silicon with its mobility divided by 3, and the SOI/oxide interface carries a fixed charge of "
        "4e10 cm^-2 and surface recombination. The mobilities set the series resistance of a small-signal "
        "analysis. Fermi-Dirac statistics are on because the accumulation layers and the contact regions are "
        "degenerate. Solver settings: the default ChargeToleranceSpec (rel_tol 1e-10) and, as in the example, "
        "linear_solver='direct', which factorizes the matrix instead of iterating on it. It is the charge default "
        "on tidy3d 2.13.0 and is written out here. With it the solve was "
        "estimated at 0.26 FC typical and 1.7 FC maximum and billed 0.062 FC. With linear_solver='iterative' it was "
        "estimated at 0.094 FC typical and 26 FC maximum, billed 0.12 FC, and also "
        "converged every bias (measured on tidy3d 2.13.0 in a run without the Lombardi model, whose carriers "
        "agreed to 1e-6). The SISCAPModulator text says the iterative solver stalls between depletion and "
        "accumulation: it was written before the 2.13 equilibrium presolve. dc_convergence reports one iteration at "
        "every bias: each silicon layer has its own contact and the layers do not touch, so from 2.13 the solver "
        "reaches each bias through its thermal-equilibrium presolve. Every bias must converge. The capacitance "
        "at a bias is the central difference of the charge over its two neighbouring biases (one-sided at the "
        "first and last bias), so an unconverged bias spoils its neighbours too, and the bias step sets how "
        "finely C(V) is resolved. If a bias does not converge, use a finer bias list. Mesh: 0.4 nm in the 20 nm "
        "band around the oxide, 12 elements across it. A 0.8 nm band overstates C by about 1 % and delta n_eff "
        "by about 2.5 % (measured). relative_min_dl=0 keeps that band from being clamped. The optical grid is "
        "0.0125 nm across a 40 nm band around the gate, and a 0.1 nm grid understates delta n_eff by about 5.6 % "
        "(measured). That grid puts about 3300 cells across the mode plane and costs about 0.031 FC per mode "
        "simulation, 0.4 FC for the 13 biases, so estimate the batch first. The per-bias mode simulations store "
        "no fields, only the mode index. Absolute n_eff needs subpixel averaging, which the cloud mode solver "
        "applies (locally: pip install 'tidy3d[extras]' and td.config.simulation.use_local_subpixel = True). "
        "delta n_eff on the shared grid is robust without it. The Charge solve is a billed "
        "cloud run: estimate its mesh step and its solve step, show the typical and the maximum cost of the solve, "
        "and run each only after the yes. The optical stage runs by default as one cloud batch, also billed (one estimate and consent): "
        "stage = optical_stage(tcad_data=data, **params); "
        "batch = web.Batch(simulations={f'v{v:g}': ms for v, ms in stage.items()}, reduce_simulation=True); batch.estimate_cost() (free: show it and ask); after the yes, res = batch.run(path_dir='optics'); "
        "n_eff = {v: complex(res[f'v{v:g}'].modes.n_complex.isel(mode_index=0, f=0)) for v in stage}; "
        "(ms.run_local() instead only when the user asks for a local solve: free, no subpixel averaging); "
        "cap = data['capacitance']; "
        "C = {float(v): abs(0.5 * (float(e) + float(h))) for v, e, h in zip(cap.electron_capacitance.v.values, "
        "cap.electron_capacitance.values, cap.hole_capacitance.values)}; "
        "fom = figures_of_merit(n_eff=n_eff, capacitance=C, **params)."
    ),
}

STAGES = ("charge", "optics")

_REFERENCE = (
    "Flexcompute reference simulation (this template with its defaults, tidy3d 2.13)"
)
# The SISCAPModulator example (Tidy3D example library, frozen run on a tidy3d 2.13 build) models the same
# device with the same settings in the x-y plane. Its printed value follows each entry as an independent check.
_SISCAP = "SISCAPModulator example"
# Each entry lists in "params" the parameters it was computed with: overrides of the
# defaults, and {} means the defaults. Reproduce an entry with build(**entry["params"]) and
# use the same params in every later stage. A run with other parameters is a different
# device: do not compare it with the entry.
VALIDATION = [
    {"metric": "delta_n_eff_swing", "expected": -2.923e-4, "rel_tol": 0.10, "params": {},
     "source": _REFERENCE + ": delta n_eff over 1.2 V to 2.2 V (" + _SISCAP + ": -2.930e-4)"},
    {"metric": "phase_shift_deg_per_mm", "expected": 80.3, "rel_tol": 0.10, "params": {},
     "source": _REFERENCE + ": phase shift over the swing (" + _SISCAP + ": 81, printed to the degree)"},
    {"metric": "v_pi_l_V_mm", "expected": 2.240, "rel_tol": 0.10, "params": {},
     "source": _REFERENCE + ": V_pi*L over 1.2 V to 2.2 V (" + _SISCAP + ": 2.24)"},
    {"metric": "loss_low_dB_per_mm", "expected": 1.092, "rel_tol": 0.15, "params": {},
     "source": _REFERENCE + ": loss at 1.2 V (" + _SISCAP + ": 1.11)"},
    {"metric": "loss_high_dB_per_mm", "expected": 2.420, "rel_tol": 0.15, "params": {},
     "source": _REFERENCE + ": loss at 2.2 V (" + _SISCAP + ": 2.43)"},
    {"metric": "capacitance_low_fF_per_um", "expected": 2.759, "rel_tol": 0.05, "params": {},
     "source": _REFERENCE + ": capacitance at 1.2 V, |0.5 (C_e + C_h)| from the monitor (" + _SISCAP + ": 2.759)"},
    {"metric": "capacitance_high_fF_per_um", "expected": 3.332, "rel_tol": 0.05, "params": {},
     "source": _REFERENCE + ": capacitance at 2.2 V (" + _SISCAP + ": 3.332)"},
    {"metric": "capacitance_sweep_start_fF_per_um", "expected": 0.998, "rel_tol": 0.05, "params": {},
     "source": _REFERENCE + ": capacitance at 0 V, the forward difference to 0.2 V (" + _SISCAP + ": 0.998)"},
    {"metric": "capacitance_sweep_end_fF_per_um", "expected": 3.350, "rel_tol": 0.05, "params": {},
     "source": _REFERENCE + ": capacitance at 2.4 V, the backward difference to 2.2 V (" + _SISCAP + ": 3.350)"},
    {"metric": "n_eff_reference", "expected": 2.7713, "rel_tol": 0.005, "params": {},
     "source": _REFERENCE + ": n_eff at 0 V from the cloud mode solve, with subpixel averaging (" + _SISCAP
               + ": 2.7715). Compare delta n_eff first"},
]

OPTICAL_PLANE_SIZE = (2.6, 2.0)  # um, x and z extent of the mode plane
GATE_BAND = 0.04  # um, height of the band around the gate with the fine optical grid
GATE_OPTICAL_DL = 1.25e-5  # um, optical grid step across GATE_BAND

# Lombardi surface mobility, silicon set of Lombardi et al. (1988) with the hole B of the
# LombardiSurfaceDependence documentation.
_LOMBARDI_N = {"B": 4.75e7, "C": 580.0, "exp_N": 0.125, "delta": 5.82e14}
_LOMBARDI_P = {"B": 9.93e6, "C": 2947.0, "exp_N": 0.0317, "delta": 2.05e14}
POLY_MOBILITY_FACTOR = 3  # boron-doped polysilicon against crystalline silicon (Charlet 2021)
OXIDE_FIXED_CHARGE = 4e10  # cm^-2, thermal oxide on (100) silicon (Lombardi et al. 1988)
SURFACE_VELOCITIES = (45.8, 52.4)  # cm/s, S_n and S_p on thermal oxide (Kerr 2002)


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
    return _build(_values(params))


def _stack(values):
    z_gate = values["bottom_height"] + values["gate_oxide"] / 2
    z_top = values["bottom_height"] + values["gate_oxide"] + values["top_height"]
    return z_gate, z_top


def _silicon_layers(values, bottom_medium, top_medium=None):
    import tidy3d as td

    inf = td.inf
    half = values["overlap_width"] / 2
    extent = values["layer_extent"]
    bottom = values["bottom_height"]
    _, z_top = _stack(values)
    return [
        td.Structure(
            geometry=td.Box.from_bounds(rmin=(-half, -inf, 0), rmax=(extent, inf, bottom)),
            medium=bottom_medium,
            name="si_bottom",
        ),
        td.Structure(
            geometry=td.Box.from_bounds(
                rmin=(-extent, -inf, bottom + values["gate_oxide"]), rmax=(half, inf, z_top)
            ),
            medium=bottom_medium if top_medium is None else top_medium,
            name="si_top",
        ),
    ]


def _silicon_media(v):
    """The n-type SOI and the p-type polysilicon media with their doping."""
    import tidy3d as td

    inf = td.inf
    far = 100.0  # um: each medium only sees its own boxes, so they can run far past the silicon
    body, contact, heavy = v["body_doping"], v["contact_doping"], v["heavy_start"]
    donors = [
        td.ConstantDoping.from_bounds(rmin=(-inf, -inf, -far), rmax=(inf, inf, far), concentration=body),
        td.ConstantDoping.from_bounds(rmin=(heavy, -inf, -far), rmax=(far, inf, far), concentration=contact),
    ]
    acceptors = [
        td.ConstantDoping.from_bounds(rmin=(-inf, -inf, -far), rmax=(inf, inf, far), concentration=body),
        td.ConstantDoping.from_bounds(rmin=(-far, -inf, -far), rmax=(-heavy, inf, far), concentration=contact),
    ]
    library = td.material_library["cSi"].variants["Si_MultiPhysics"].medium.charge
    soi = library.updated_copy(
        mobility_n=library.mobility_n.updated_copy(
            surface_dependence=td.LombardiSurfaceDependence(**_LOMBARDI_N)
        ),
        mobility_p=library.mobility_p.updated_copy(
            surface_dependence=td.LombardiSurfaceDependence(**_LOMBARDI_P)
        ),
        N_d=donors,
    )

    def degraded(mobility):
        # dividing both Caughey-Thomas limits divides the mobility at every doping
        return mobility.updated_copy(
            mu=mobility.mu / POLY_MOBILITY_FACTOR, mu_min=mobility.mu_min / POLY_MOBILITY_FACTOR
        )

    poly = library.updated_copy(
        mobility_n=degraded(library.mobility_n), mobility_p=degraded(library.mobility_p), N_a=acceptors
    )
    return (
        td.MultiPhysicsMedium(charge=soi, name="Si"),
        td.MultiPhysicsMedium(charge=poly, name="poly-Si"),
    )


def _build(v):
    voltages = [float(bias) for bias in v["bias_voltages"]]
    if len(voltages) < 2:
        raise ValueError("bias_voltages needs at least two points: the capacitance is dQ/dV between them.")
    if not v["overlap_width"] / 2 < v["heavy_start"] < v["layer_extent"] - 1.0:
        raise ValueError("heavy_start must lie between the overlap edge and the 1 um contact pads.")
    if v["gate_oxide"] <= 0:
        raise ValueError("gate_oxide must be positive.")

    import tidy3d as td

    inf = td.inf
    z_gate, z_top = _stack(v)
    soi, poly = _silicon_media(v)
    sio2 = td.MultiPhysicsMedium(charge=td.ChargeInsulatorMedium(permittivity=3.9), name="SiO2")
    metal = td.MultiPhysicsMedium(charge=td.ChargeConductorMedium(conductivity=1.0), name="metal")
    air = td.MultiPhysicsMedium(heat=td.FluidMedium(), name="air")

    # One oxide box fills the gate gap and the cladding.
    oxide = td.Structure(
        geometry=td.Box(center=(0, 0, z_gate), size=(2 * v["layer_extent"] + 6, inf, 8)),
        medium=sio2,
        name="oxide",
    )
    pad_width, pad_height = 1.0, 0.5
    # Each contact sits on top of its own layer at the far end, touching but not overlapping it.
    contact_n = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(v["layer_extent"] - pad_width, -inf, v["bottom_height"]),
            rmax=(v["layer_extent"], inf, v["bottom_height"] + pad_height),
        ),
        medium=metal,
        name="contact_n",
    )
    contact_p = td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(-v["layer_extent"], -inf, z_top), rmax=(-v["layer_extent"] + pad_width, inf, z_top + pad_height)
        ),
        medium=metal,
        name="contact_p",
    )
    structures = [oxide, *_silicon_layers(v, soi, poly), contact_n, contact_p]

    s_n, s_p = SURFACE_VELOCITIES
    boundary_spec = [
        td.HeatChargeBoundarySpec(
            placement=td.StructureBoundary(structure="contact_p"),
            condition=td.VoltageBC(source=td.DCVoltageSource(voltage=voltages)),
        ),
        td.HeatChargeBoundarySpec(
            placement=td.StructureBoundary(structure="contact_n"),
            condition=td.VoltageBC(source=td.GroundVoltage()),
        ),
        # Every SOI face that touches the oxide, the buried oxide included.
        td.HeatChargeBoundarySpec(
            placement=td.MediumMediumInterface(mediums=[soi.name, sio2.name]),
            condition=td.SurfaceRecombinationBC(
                model=td.SurfaceShockleyReedHallRecombination(S_n=s_n, S_p=s_p),
                Q_f=OXIDE_FIXED_CHARGE * td.Q_e,  # C/cm^2
            ),
        ),
    ]

    center = (0, 0, z_gate)
    monitors = [
        td.SteadyCapacitanceMonitor(center=center, size=(inf, 0, inf), name="capacitance"),
        td.SteadyFreeCarrierMonitor(center=center, size=(inf, 0, inf), name="carriers", unstructured=True),
        td.SteadyPotentialMonitor(center=center, size=(inf, 0, inf), name="potential", unstructured=True),
    ]

    # The accumulation layers sit within about one Debye length (~6 nm at 5e17 cm^-3) of the oxide:
    # a 20 nm band of sub-nm elements covers them and the oxide, and 10 nm covers the rest of the stack.
    grid_spec = td.DistanceUnstructuredGrid(
        dl_interface=0.01,
        dl_bulk=0.15,
        distance_interface=0.02,
        distance_bulk=0.6,
        relative_min_dl=0,
        sampling=800,
        non_refined_structures=["oxide"],
        mesh_refinements=[
            td.GridRefinementRegion(
                center=center, size=(v["overlap_width"] + 0.15, inf, 0.02),
                dl_internal=v["gate_mesh_dl"], transition_thickness=0.05,
            ),
            td.GridRefinementRegion(
                center=center, size=(v["overlap_width"] + 0.6, inf, 0.28),
                dl_internal=0.01, transition_thickness=0.2,
            ),
        ],
    )

    return td.HeatChargeSimulation(
        center=center,
        size=(2 * v["layer_extent"] + 1.0, 0, 3.0),
        medium=air,
        structures=structures,
        boundary_spec=boundary_spec,
        monitors=monitors,
        grid_spec=grid_spec,
        analysis_spec=td.IsothermalSteadyChargeDCAnalysis(temperature=v["temperature"], fermi_dirac=True),
        linear_solver="direct",
    )


def optical_stage(tcad_data=None, optical_sim=None, **params):
    """Mode simulations of the perturbed cross-section, one per bias (V on the polysilicon contact).

    tcad_data: the Charge result of build(), or a mapping {bias: {"electrons": data, "holes": data}}
    with densities in cm^-3 (SpatialDataArray or the unstructured datasets of a Charge result).
    None returns {0.0: unperturbed mode simulation}, which keeps the mode fields for plotting. The
    per-bias mode simulations store no fields, only the mode index.
    optical_sim: optional td.ModeSimulation (normal y) of the same cross-section. Its silicon (index
    3.3-3.6) becomes the free-carrier medium, and its grid gets the same 0.0125 nm gate override
    (applied where the grid is automatic, as with td.GridSpec.auto). Every returned mode simulation
    shares one pinned grid, so delta n_eff is not a grid artefact.
    """
    import tidy3d as td

    values = _values(params)
    freq0 = td.C_0 / values["wavelength"]
    silicon = _free_carrier_silicon(freq0)
    if optical_sim is None:
        base = _default_mode_simulation(values, silicon, freq0)
    else:
        base = _adopt_mode_simulation(optical_sim, silicon, freq0, values)
    base = _pin_grid(base)
    carriers = _carriers_by_bias(tcad_data)
    if carriers is None:
        return {0.0: base}
    stage = {}
    for bias, (electrons, holes) in carriers.items():
        scene = base.scene.perturbed_mediums_copy(electron_density=electrons, hole_density=holes)
        # n_eff only: the fields on the fine gate grid would make each result about 90 MB.
        stage[bias] = base.updated_copy(structures=scene.structures, fields=[])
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

    z_gate, _ = _stack(values)
    oxide = td.material_library["SiO2"]["Palik_LowLoss"]
    plane_x, plane_z = OPTICAL_PLANE_SIZE
    return td.ModeSimulation(
        center=(0, 0, z_gate),
        size=(plane_x, 0, plane_z),
        structures=_silicon_layers(values, silicon),
        medium=td.Medium(permittivity=float(oxide.eps_model(freq0).real)),
        freqs=[freq0],
        mode_spec=td.ModeSpec(num_modes=1, precision="double", target_neff=silicon.permittivity ** 0.5),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        grid_spec=td.GridSpec.auto(
            min_steps_per_wvl=25,
            wavelength=values["wavelength"],
            override_structures=[_gate_grid(values)],
        ),
    )


def _gate_grid(values):
    """0.0125 nm steps across the gate band: the accumulation sheets are much thinner than the
    oxide, and a 0.1 nm grid understates delta n_eff by about 5.6 %."""
    import tidy3d as td

    z_gate, _ = _stack(values)
    return td.MeshOverrideStructure(
        geometry=td.Box(center=(0, 0, z_gate), size=(values["overlap_width"] + 0.9, td.inf, GATE_BAND)),
        dl=(0.01, 0.01, GATE_OPTICAL_DL),
    )


def _adopt_mode_simulation(optical_sim, silicon, freq0, values):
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
    grid_spec = optical_sim.grid_spec
    grid_spec = grid_spec.updated_copy(
        override_structures=[*grid_spec.override_structures, _gate_grid(values)]
    )
    return optical_sim.updated_copy(structures=structures, freqs=[freq0], grid_spec=grid_spec)


def _pin_grid(simulation):
    import tidy3d as td

    boundaries = simulation.grid.boundaries
    return simulation.updated_copy(grid_spec=td.GridSpec(
        grid_x=td.CustomGridBoundaries(coords=list(boundaries.x)),
        grid_y=td.CustomGridBoundaries(coords=list(boundaries.y)),
        grid_z=td.CustomGridBoundaries(coords=list(boundaries.z)),
    ))


def _carriers_by_bias(tcad_data):
    """{bias: (electrons, holes)}, sorted by bias, or None.

    The unstructured datasets of a Charge result go to perturbed_mediums_copy as they are, so the
    mode solver samples the charge solution on its own 0.0125 nm grid.
    """
    import tidy3d as td

    if tcad_data is None:
        return None
    if isinstance(tcad_data, td.HeatChargeSimulationData):
        electrons = tcad_data["carriers"].electrons
        holes = tcad_data["carriers"].holes
        biases = sorted(float(v) for v in electrons.values.coords["voltage"].values)
        return {v: (electrons.sel(voltage=v), holes.sel(voltage=v)) for v in biases}
    return {float(v): (pair["electrons"], pair["holes"]) for v, pair in sorted(tcad_data.items())}


def figures_of_merit(*, n_eff, capacitance=None, low_bias=1.2, high_bias=2.2, reference_bias=0.0, **params):
    """Accumulation phase-shifter metrics over the bias swing low_bias -> high_bias.

    n_eff is {bias_V: complex n_eff} and capacitance an optional {bias_V: fF/um}. Returns floats keyed
    by metric name with the unit in the name. n_eff_reference is the real n_eff at reference_bias, and
    the capacitance sweep start and end are at the lowest and highest bias of capacitance.
    """
    import math

    import tidy3d as td

    values = _values(params)
    wavelength = values["wavelength"]  # um
    keys = {float(v): complex(n) for v, n in n_eff.items()}
    low, high = float(low_bias), float(high_bias)
    if low not in keys or high not in keys or low == high:
        raise ValueError("n_eff must contain distinct low_bias and high_bias entries.")

    def loss_db_per_mm(n):
        alpha = 4 * math.pi * n.imag / (wavelength * 1e-3)  # 1/mm
        return 10 * math.log10(math.e) * alpha

    delta_n = (keys[high] - keys[low]).real
    swing = abs(high - low)
    l_pi_mm = wavelength * 1e-3 / (2 * abs(delta_n))
    result = {
        "delta_n_eff_swing": delta_n,
        "phase_shift_deg_per_mm": 360 * abs(delta_n) / (wavelength * 1e-3),
        "l_pi_mm": l_pi_mm,
        "v_pi_l_V_mm": swing * l_pi_mm,
        "v_pi_l_V_cm": swing * l_pi_mm / 10,
        "loss_low_dB_per_mm": loss_db_per_mm(keys[low]),
        "loss_high_dB_per_mm": loss_db_per_mm(keys[high]),
        "c_ox_fF_per_um": 3.9 * td.EPSILON_0 * values["overlap_width"] / values["gate_oxide"] * 1e15,  # F/um -> fF/um
    }
    if float(reference_bias) in keys:
        result["n_eff_reference"] = keys[float(reference_bias)].real
    if capacitance is not None:
        caps = {float(v): float(c) for v, c in capacitance.items()}
        result["capacitance_low_fF_per_um"] = caps[low]
        result["capacitance_high_fF_per_um"] = caps[high]
        result["capacitance_sweep_start_fF_per_um"] = caps[min(caps)]
        result["capacitance_sweep_end_fF_per_um"] = caps[max(caps)]
    return result
