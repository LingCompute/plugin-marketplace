from __future__ import annotations


TEMPLATE = {
    "id": "pn_small_signal_bandwidth",
    "name": "PN Phase-Shifter Capacitance and RC Bandwidth (CHARGE, small-signal AC)",
    "category": "active_devices",
    "sim_type": "HEAT_CHARGE",
    "description": (
        "Small-signal AC (SSAC) analysis of the lateral PN rib phase shifter: at each reverse DC "
        "bias the solver applies a small AC voltage on the N contact and returns the complex "
        "admittance and the capacitance from 1 GHz to 1 THz. figures_of_merit fits the equivalent circuit "
        "Y = jwC_p + jwC_j / (1 + jwR_sC_j) to get the series resistance R_s, the junction "
        "capacitance C_j and the parasitic C_p per unit length, then the intrinsic RC bandwidth "
        "1/(2 pi R_s C_j) and the 3 dB bandwidth of a lumped arm driven through a source "
        "resistance. The DC capacitance monitor gives a cross-check."
    ),
    "tags": [
        "active", "modulator", "bandwidth", "RC", "capacitance", "series resistance", "SSAC",
        "small-signal", "PN junction", "HEAT_CHARGE", "CHARGE", "TCAD", "SOI", "rib",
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
        "bias_voltages":       {"default": [-0.001, 0.0, 0.001, 0.999, 1.0, 1.001, 1.999, 2.0, 2.001, 3.999, 4.0, 4.001],
                                "unit": "V",
                                "label": "DC voltages on the N contact, P contact grounded (positive = reverse). Points 1 mV either side of each SSAC bias make the DC capacitance there a local dQ/dV"},
        "ssac_voltages":       {"default": [0.0, 1.0, 2.0, 4.0], "unit": "V",
                                "label": "DC biases where the small-signal analysis runs (each one must be in bias_voltages)"},
        "ac_amplitude":        {"default": 1e-3,  "unit": "V",     "label": "Small-signal amplitude on the N contact"},
        "freq_min":            {"default": 1e9,   "unit": "Hz",    "label": "Lowest small-signal frequency"},
        "freq_max":            {"default": 1e12,  "unit": "Hz",    "label": "Highest small-signal frequency"},
        "num_ac_freqs":        {"default": 19,    "unit": "",      "label": "Number of log-spaced small-signal frequencies"},
        "temperature":         {"default": 300.0, "unit": "K",     "label": "Device temperature (isothermal)"},
        "wavelength":          {"default": 1.55,  "unit": "um",    "label": "Optical wavelength (not used by the solve, kept for the shared cross-section)"},
        "junction_mesh_dl":    {"default": 0.005, "unit": "um",    "label": "Mesh size in the refined junction region"},
    },
    "monitors": [
        {"name": "potential",   "type": "SteadyPotentialMonitor",   "purpose": "Electrostatic potential per DC bias (a Charge solve needs one carrier or potential monitor)"},
        {"name": "capacitance", "type": "SteadyCapacitanceMonitor", "purpose": "DC capacitance per unit length (fF/um), the central difference of the charge over the neighbouring DC biases: the cross-check for SSAC"},
    ],
    "suggested_analyses": [
        "Check convergence first: data.device_characteristics.dc_convergence.converged must be True at every DC bias, and data.device_characteristics.ac_analysis_skipped must be False (a direct small-signal solve that does not fit in memory is skipped and leaves the ac_* fields None)",
        "Y(f, V) = data.device_characteristics.ac_admittance_voltage in S/um (2D) and C(f, V) = ac_capacitance_voltage in fF/um, both in the passive terminal convention",
        "figures_of_merit(frequencies=..., admittance=..., dc_capacitance=...): R_s, C_j, C_p, f_RC and the driven 3 dB bandwidth per bias",
        "At each SSAC bias the low-frequency SSAC capacitance matches the DC capacitance of the 1 mV bracket within about 1 % for this homojunction",
        "Lower R_s (closer contacts, heavier P++/N++) or lower C_j (lighter doping) to raise the bandwidth",
    ],
    "references": [
        "https://www.flexcompute.com/tidy3d/examples/notebooks/VerticalPINSSAC/",
        "H. Yu, W. Bogaerts, J. Lightwave Technol. 30, 1602 (2012): equivalent circuit of a depletion phase shifter",
    ],
    "notes": (
        "Requires tidy3d 2.13 or later (ac_admittance_voltage and ac_capacitance_voltage are new in 2.13). "
        "at_voltages is set to ssac_voltages: without it SSAC runs only at the last DC point, and every SSAC "
        "bias must be one of the DC biases. Cross-section in the x-z plane like the pn_junction_modulator "
        "template, with the same defaults, so its C(V) can be compared. Bias sign: the DC sweep and the AC "
        "amplitude are on the N contact, P contact grounded, and a positive value is a reverse bias. Silicon "
        "is the material library's Si_MultiPhysics (Slotboom band-gap narrowing) with Fermi-Dirac statistics "
        "for the 1e20 cm^-3 contact regions. The P++/N++ boxes start inside the metal, so each contact "
        "face carries the contact doping. "
        "The capacitance monitor gives C at a DC bias as the central difference of the charge over the two "
        "neighbouring DC biases, [Q(V_next) - Q(V_previous)] / (V_next - V_previous), and a one-sided "
        "difference at the first and the last bias. The default DC list puts a point 1 mV either side of each "
        "SSAC bias, so the DC C there is the local dQ/dV that the low-frequency SSAC capacitance also "
        "measures. The DC C at a bracket point spans the gap to the next SSAC bias and is not a local value. "
        "rel_tol=1e-11 is a decade tighter than the default ChargeToleranceSpec and its only change, and the "
        "DC solve uses the default direct linear solver. The "
        "pn_junction_modulator run reads the same 1 mV bracket at the default 1e-10 and gives the same C at 0 V "
        "to nine digits. "
        "The small-signal outputs use the passive terminal convention, with positive current into the driven "
        "N contact: Y = I/V_ac is ac_admittance_voltage (S/um in 2D) and C(f) = Im(Y)/(2 pi f) is "
        "ac_capacitance_voltage (fF/um), and a capacitive device has Im(Y) > 0 with no sign change. "
        "Transit time, the RF electrode and velocity matching are not modelled: the result is the lumped RC "
        "limit. The solve is a two-step cloud job, a mesh step and then the solve, each estimated and "
        "consented: job = web.Job(simulation=build(**params), task_name='pn_ssac'); job.estimate_cost() (the "
        "mesh step, about 0.025 FC: show it and ask); job.step(); job.estimate_cost() (the solve: show the "
        "typical and the maximum cost and ask); after the yes, data = job.step(). The reference run estimated "
        "the solve at 0.36 FC typical and 0.67 FC maximum and billed 0.32 FC. Check data.device_characteristics.dc_convergence.converged "
        "at every DC bias, and that data.device_characteristics.ac_analysis_skipped is False, before you use the admittance or the capacitance. "
        "If the small-signal solve was skipped, follow the advice at the end of the solver's warning. Post-processing: "
        "dc = data.device_characteristics; "
        "Y = {float(v): dc.ac_admittance_voltage.sel(v=v).values for v in dc.ac_admittance_voltage.v.values}; "
        "cap = data['capacitance']; "
        "C = {float(v): abs(0.5 * (float(e) + float(h))) for v, e, h in zip(cap.electron_capacitance.v.values, "
        "cap.electron_capacitance.values, cap.hole_capacitance.values)}; "
        "fom = figures_of_merit(frequencies=dc.ac_admittance_voltage.f.values, admittance=Y, dc_capacitance=C, **params). "
        "For a plot of C(f) at one bias: dc.ac_capacitance_voltage.sel(v=0.0). "
        "VALIDATION holds one Flexcompute reference simulation of this template with its defaults (not "
        "independently validated)."
    ),
}

STAGES = ("charge",)

# Each entry lists in "params" the parameters it was computed with: overrides of the
# defaults, and {} means the defaults. Reproduce an entry with build(**entry["params"]) and
# use the same params in every later stage. A run with other parameters is a different
# device: do not compare it with the entry.
VALIDATION = [
    {"metric": "ssac_to_dc_capacitance_ratio_at_0V", "expected": 1.004, "rel_tol": 0.02, "params": {},
     "source": "Flexcompute reference simulation (this template with its defaults, tidy3d 2.13.0, default direct linear solver): SSAC C at 1 GHz over the DC C of the -1 mV to 1 mV bracket, all 12 DC biases "
               "converged. Consistency check: both are dQ/dV at 0 V, so the ratio is 1 for a homojunction, and "
               "the run lands 0.4 % above it. The published VerticalPINSSAC notebook finds its SSAC capacitance "
               "within 1 % of the parallel-plate value"},
    {"metric": "capacitance_total_fF_per_um_at_0V", "expected": 0.4279, "rel_tol": 0.05, "params": {},
     "source": "Flexcompute reference simulation (this template with its defaults, tidy3d 2.13.0, default direct linear solver): C_j + C_p of the circuit fit at 0 V. The DC C of the 1 mV bracket is 0.4263 fF/um"},
    {"metric": "r_s_ohm_um_at_0V", "expected": 1.188e4, "rel_tol": 0.10, "params": {},
     "source": "Flexcompute reference simulation (this template with its defaults, tidy3d 2.13.0, default direct linear solver): R_s of the circuit fit at 0 V. Analytic slab estimate: rho = 1/(q mu N) with the "
               "library's Caughey-Thomas mobilities at 5e17 cm^-3 (632 ohm*um p-side, 321 ohm*um n-side) over "
               "0.95 um of 90 nm slab plus 0.25 um of rib per side gives 1.114e4 ohm*um, 6.2 % below the run"},
]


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
    """Build the small-signal Charge simulation (a td.HeatChargeSimulation) of this template."""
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
    ssac_voltages,
    ac_amplitude,
    freq_min,
    freq_max,
    num_ac_freqs,
    temperature,
    wavelength,
    junction_mesh_dl,
):
    import tidy3d as td

    import numpy as np

    voltages = [float(v) for v in bias_voltages]
    if len(voltages) < 2:
        raise ValueError("bias_voltages needs at least two points: the capacitance is dQ/dV between them.")
    ac_voltages = [float(v) for v in ssac_voltages]
    if not ac_voltages or any(v not in voltages for v in ac_voltages):
        raise ValueError("ssac_voltages must be a non-empty subset of bias_voltages.")
    if isinstance(num_ac_freqs, bool) or not isinstance(num_ac_freqs, int) or num_ac_freqs < 2:
        raise ValueError("num_ac_freqs must be an integer of at least 2.")
    if not 0 < freq_min < freq_max:
        raise ValueError("Need 0 < freq_min < freq_max.")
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
            condition=td.VoltageBC(source=td.SSACVoltageSource(voltage=voltages, amplitude=ac_amplitude)),
        ),
    ]

    center = (0, 0, total_height / 2)
    monitors = [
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
        analysis_spec=td.IsothermalSSACAnalysis(
            freqs=list(np.logspace(np.log10(freq_min), np.log10(freq_max), num_ac_freqs)),
            at_voltages=ac_voltages,
            temperature=temperature,
            convergence_dv=0.5,
            fermi_dirac=True,
            # A decade tighter than the default, as in the reference run.
            tolerance_settings=td.ChargeToleranceSpec(rel_tol=1e-11),
        ),
    )


def _fit_circuit(omega, admittance):
    """Fit Y = jwC_p + jwC_j/(1 + jwR_sC_j) (per unit length). Returns R_s, C_j, C_p."""
    import numpy as np

    def spread_for(c_p):
        z = 1.0 / (admittance - 1j * omega * c_p)
        r = np.real(z)
        c_j = -1.0 / (omega * np.imag(z))
        if np.any(c_j <= 0) or np.any(r <= 0):
            return None
        # the right C_p makes both R_s and C_j constant over frequency
        return np.std(r) / np.mean(r) + np.std(c_j) / np.mean(c_j), float(np.median(r)), float(np.median(c_j))

    c_low = float(np.imag(admittance[0]) / omega[0])
    candidates = np.linspace(0.0, 0.95 * c_low, 400)
    for _ in range(2):  # coarse search, then a fine one around the best point
        scored = [(spread_for(c_p), c_p) for c_p in candidates]
        scored = [(fit, c_p) for fit, c_p in scored if fit is not None]
        if not scored:
            raise ValueError("No positive R_s and C_j fit the admittance: pass ac_admittance_voltage in S/um.")
        (_, r_s, c_j), c_p = min(scored, key=lambda item: item[0][0])
        step = candidates[1] - candidates[0]
        candidates = np.linspace(max(c_p - step, 0.0), c_p + step, 400)
    return r_s, c_j, float(c_p)


def _driven_bandwidth(r_s, c_j, c_p, length_um, driver_ohm):
    """3 dB frequency (Hz) of the voltage across C_j for a lumped arm of length_um driven through driver_ohm."""
    import numpy as np

    r_arm, cj_arm, cp_arm = r_s / length_um, c_j * length_um, c_p * length_um
    freqs = np.logspace(6, 13, 20001)
    w = 2 * np.pi * freqs
    z_branch = r_arm + 1 / (1j * w * cj_arm)
    z_load = 1 / (1j * w * cp_arm + 1 / z_branch)
    v_node = z_load / (driver_ohm + z_load)
    v_cj = v_node / (1 + 1j * w * r_arm * cj_arm)
    gain = np.abs(v_cj) ** 2
    below = np.nonzero(gain < 0.5 * gain[0])[0]
    return float(freqs[below[0]]) if below.size else float("inf")


def figures_of_merit(*, frequencies, admittance, dc_capacitance=None, length_um=1000.0, driver_ohm=50.0,
                     **params):
    """Equivalent-circuit metrics per DC bias from the small-signal admittance.

    frequencies in Hz. admittance: {bias_V: complex Y per frequency, S/um} from ac_admittance_voltage
    (passive terminal convention: a capacitive Y has a positive imaginary part). dc_capacitance:
    optional {bias_V: fF/um} from the capacitance monitor. Keys end in _at_<bias>V. R_s in ohm*um,
    C in fF/um. The SSAC capacitance is Im(Y)/(2 pi f) at the lowest frequency, the value
    ac_capacitance_voltage holds there.
    """
    import math

    import numpy as np

    _values(params)
    omega = 2 * np.pi * np.asarray(frequencies, dtype=float)
    lowest = int(np.argmin(omega))
    result = {}
    for bias, y in sorted((float(v), np.asarray(y, dtype=complex)) for v, y in admittance.items()):
        r_s, c_j, c_p = _fit_circuit(omega, y)
        tag = f"_at_{bias:g}V"
        ssac_capacitance = float(np.imag(y[lowest]) / omega[lowest]) * 1e15
        result["r_s_ohm_um" + tag] = r_s
        result["c_j_fF_per_um" + tag] = c_j * 1e15
        result["c_p_fF_per_um" + tag] = c_p * 1e15
        result["capacitance_total_fF_per_um" + tag] = (c_j + c_p) * 1e15
        result["ssac_capacitance_fF_per_um" + tag] = ssac_capacitance
        result["f_rc_intrinsic_GHz" + tag] = 1 / (2 * math.pi * r_s * c_j) * 1e-9
        result["f_3dB_driven_GHz" + tag] = _driven_bandwidth(r_s, c_j, c_p, length_um, driver_ohm) * 1e-9
        if dc_capacitance is not None and bias in {float(v) for v in dc_capacitance}:
            dc = {float(v): float(c) for v, c in dc_capacitance.items()}[bias]
            result["ssac_to_dc_capacitance_ratio" + tag] = ssac_capacitance / dc
    return result
