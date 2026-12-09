from __future__ import annotations


TEMPLATE = {
    "id": "ge_waveguide_photodetector",
    "name": "Ge-on-Si Waveguide Photodetector, Lateral PIN in the Ge (FDTD + CHARGE)",
    "category": "active_devices",
    "sim_type": "FDTD",
    "description": (
        "Waveguide-coupled germanium-on-silicon photodetector in two stages. Stage 1 (build) is a "
        "3D FDTD run: a Si rib waveguide carries light under a Ge absorber, and a field and "
        "structure monitor over the Ge records where the light is absorbed. Stage 2 "
        "(charge_stage) is a 2D CHARGE run of the same cross-section: a lateral PIN inside the Ge "
        "(p+ on one side, n+ on the other, undoped between, a metal contact on top of each doped "
        "side), and the built-in optical generation turns the absorbed power into a carrier "
        "generation rate. A dark run and a bright run give the photocurrent, the responsivity "
        "(A/W) and the dark current, and the small-signal solve of the dark run gives the "
        "capacitance."
    ),
    "tags": [
        "photodetector", "photodiode", "germanium", "Ge-on-Si", "PIN", "lateral PIN", "responsivity",
        "dark current", "FDTD", "HEAT_CHARGE", "CHARGE", "TCAD", "SOI", "active", "SSAC",
    ],
    "platform": "SOI",
    "wavelength_range": [1.52, 1.58],
    "parameters": {
        "wavelength":            {"default": 1.55,   "unit": "um",     "label": "Center wavelength"},
        "wavelength_span":       {"default": 0.06,   "unit": "um",     "label": "Wavelength span of the flux monitors"},
        "num_freqs":             {"default": 5,      "unit": "",       "label": "Number of frequency points of the flux monitors"},
        "si_width":              {"default": 1.0,    "unit": "um",     "label": "Width of the full-thickness Si rib under the Ge"},
        "si_thickness":          {"default": 0.22,   "unit": "um",     "label": "Si layer thickness"},
        "slab_thickness":        {"default": 0.09,   "unit": "um",     "label": "Si slab thickness"},
        "ge_width":              {"default": 0.8,    "unit": "um",     "label": "Ge absorber width"},
        "ge_thickness":          {"default": 0.4,    "unit": "um",     "label": "Ge absorber thickness"},
        "ge_length":             {"default": 10.0,   "unit": "um",     "label": "Ge absorber length (along x)"},
        "ge_absorption_per_cm":  {"default": None,   "unit": "1/cm",   "label": "Measured Ge-on-Si absorption at the wavelength (None: Nunley value at the wavelength)"},
        "doped_width":           {"default": 0.15,   "unit": "um",     "label": "Width of the p+ and of the n+ region at each Ge side"},
        "contact_doping":        {"default": 1e19,   "unit": "cm^-3",  "label": "Peak doping of the p+ and n+ Ge regions"},
        "ge_background_doping":  {"default": 1e16,   "unit": "cm^-3",  "label": "Unintentional acceptor density of the Ge"},
        "contact_width":         {"default": 0.1,    "unit": "um",     "label": "Width of each metal contact on top of a doped Ge side"},
        "ge_srh_lifetime":       {"default": 1e-9,   "unit": "s",      "label": "Ge SRH lifetime (sets the dark current)"},
        "reverse_bias_voltages": {"default": [0.0, 0.5, 1.0, 2.0], "unit": "V", "label": "Voltage on the n+ contact (cathode), p+ contact grounded: positive = reverse bias"},
        "input_power":           {"default": 1e-3,   "unit": "W",      "label": "Guided optical power entering the Ge section"},
    },
    "monitors": [
        {"name": "flux_back",     "type": "FluxMonitor",           "purpose": "Behind the one-way mode source: reflected power = -flux_back"},
        {"name": "flux_in",       "type": "FluxMonitor",           "purpose": "Net power entering the Ge section (incident minus reflected)"},
        {"name": "flux_out",      "type": "FluxMonitor",           "purpose": "Power left in the waveguide after the Ge"},
        {"name": "ge_generation", "type": "FieldStructureMonitor", "purpose": "E field, permittivity and structure ownership over the Ge at the center wavelength: input of SimulationData.optical_generation"},
        {"name": "ge_mode",       "type": "ModeSolverMonitor",     "purpose": "Mode of the Ge-loaded cross-section: complex n_eff gives the modal absorption"},
    ],
    "suggested_analyses": [
        "power_balance(data): reflected R = -flux_back, transmitted T = flux_out, absorbed A in the Ge "
        "from data.per_structure_loss('ge_generation'), scattered S = 1 - R - T - A (per watt of source power)",
        "Compare A with 1 - exp(-alpha_mode * ge_length), alpha_mode = 4 pi Im(n_eff) / lambda from "
        "ge_mode (the Ge-loaded mode), within about 10 %, and Gamma = alpha_mode / alpha_Ge. Take A from the Ge "
        "fields (power_balance), not flux_in - flux_out, which also counts scattering. The Nunley Ge has "
        "n = 4.248 and k = 0.0261 at 1550 nm, alpha = 2113 /cm",
        "Generation: data.optical_generation('ge_generation', temperature=300, power_scale=input_power) "
        "gives the absorbed power density and the pair generation rate, counted only where the photon "
        "energy reaches the band gap of the structure that owns each point (here the Ge). charge_stage "
        "averages it along x into the 2D cross-section",
        "Run charge_stage twice: optical_data=None (dark, with a small-signal solve) and the stage-1 data "
        "(bright). The photocurrent is I_bright - I_dark, multiplied by ge_length (2D currents are per um)",
        "Read device_characteristics.dc_convergence of both runs and use only converged biases. The dark "
        "current must be close to zero at 0 V and keep one sign over the reverse biases. A current that "
        "breaks either rule sits at the solver's noise floor: rerun with a tighter rel_tol",
        "Responsivity R = I_photo / input_power, external quantum efficiency R * h * c / (q * lambda). "
        "An R above 1.25 A/W at 1550 nm (q lambda / (h c), every absorbed photon gives one electron) is "
        "impossible without gain",
        "Compare R with measured waveguide Ge PDs at 1550 nm with Ge longer than about 10 um: "
        "0.74 A/W (imec, Chen 2016) and > 0.8 A/W (Liu 2022, J. Semicond.). This template is above them "
        "(no metal absorption, no defects). The unstrained Nunley Ge absorbs less than strained Ge-on-Si "
        "and works the other way",
        "Compare the dark current with measured waveguide Ge PDs: several to tens of nA at -1 V "
        "(Liu 2022, J. Semicond.), imec < 4 nA (Chen 2016). It scales with 1 / ge_srh_lifetime",
        "Collection = I_photo / (q * generated pairs): the fraction of the absorbed photons that reach a contact",
        "Capacitance C(V) from the dark run's small-signal solve: device_characteristics.ac_capacitance_voltage "
        "(fF/um) times ge_length. Check device_characteristics.ac_analysis_skipped first: when it is True the direct "
        "small-signal solve did not fit in memory and the ac_* fields are None",
        "Bandwidth: this template gives analytic estimates, f_T = 0.45 v_sat / d_i (d_i = ge_width - 2 "
        "doped_width, Ge hole v_sat 6.5e6 cm/s, about 59 GHz for 0.5 um) and f_RC = 1 / (2 pi R C). The "
        "computed frequency response is a small-signal run of the bright setup, which returns "
        "ac_photocurrent_voltage (active-devices skill, references/metrics.md). Give the Ge a high-field "
        "mobility first, or the transit part comes out too fast",
    ],
    "references": [
        "https://www.flexcompute.com/tidy3d/examples/notebooks/AvalanchePhotodiode/",
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/api/_autosummary/tidy3d.OpticalGenerationData.html",
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/api/_autosummary/tidy3d.FieldStructureMonitor.html",
    ],
    "notes": (
        "Requires tidy3d >= 2.13 (built-in optical generation, FieldStructureMonitor, small-signal "
        "capacitance). Three billed runs: the FDTD of build(), then charge_stage(None) for the dark "
        "current and the capacitance and charge_stage(fdtd_data) for the bright current. Estimate each "
        "before running (a charge solve: show the typical and the maximum cost). Propagation along x, "
        "width along y, height along z. The Si layer starts at z = 0 on an oxide cladding. "
        "FDTD optics: the Ge is a single-frequency medium, td.medium_from_nk at the center wavelength "
        "with the n and k of material_library['Ge']['Nunley'] (alpha about 2100 /cm at 1550 nm). No "
        "built-in fit includes the tensile strain of Ge-on-Si, so pass a measured ge_absorption_per_cm "
        "when one is known (often 3000 to 4000 /cm). The Ge structure is a MultiPhysicsMedium that also "
        "carries the Ge charge model, whose band gap the optical generation reads. FDTD fields are per "
        "watt of source power, so charge_stage passes input_power as the power scale. The Si and oxide "
        "are lossless and non-dispersive (dispersive fits in the PML made a longer run diverge), and "
        "RunTimeSpec(quality_factor=3) with shutoff 1e-5 lets the fields decay. "
        "Why a lateral PIN inside the Ge: in a vertical PIN (p+ Si under the Ge, n+ Ge on top) the "
        "photo-holes must cross the Ge/Si interface over a valence band offset of about 0.5 eV, which "
        "the charge solver treats with thermionic emission and no tunneling. A Flexcompute run of such "
        "a stack on this cross-section (tidy3d 2.13, electron affinities Si 4.05 eV and Ge 4.0 eV, a "
        "2 nm mesh along the interface, rel_tol 1e-12) converged at every bias with the direct linear "
        "solver, while with linear_solver='iterative' the illuminated solve diverged at 0 V. It "
        "collected 2 % of the generated pairs at 0 V, 55 % at "
        "0.5 V and 97 % from 1 V of reverse bias. Here both contacts sit on the Ge and the Si is an "
        "insulator for the charge solve, so no current crosses the Ge/Si interface: the lateral PIN "
        "collects 99 % from 0 V and converges at every bias with the default direct linear solver. "
        "Charge model: the p+ and n+ regions are Gaussian profiles from each Ge side face, with "
        "Fermi-Dirac statistics for the degenerate doping. The Ge parameters are sourced: effective "
        "masses from Dresselhaus, Kip and Kittel 1955 (electrons) and the Ioffe NSM archive (holes), "
        "band gap from Thurmond 1975, low-field mobility from the fit of Menendez, Xu and Kouvetakis "
        "2023 (about 440 and 240 cm^2/(V s) for electrons and holes at 1e19 cm^-3), SRH lifetime "
        "default 1 ns within the 0.4 to 2.6 ns Geiger 2014 measured in Ge-on-Si films. These are the values "
        "of td.charge_material_library['Ge'] (LowField variant) on 2.13. Contacts are "
        "StructureBoundary conditions on each metal. rel_tol is 1e-12: with "
        "linear_solver='iterative' the dark current next to contacts doped 1e19 cm^-3 is not resolved "
        "at the default 1e-10. The default direct linear solver resolves it at 1e-10 too. The metal contacts are left "
        "out of the optical stage, so their absorption is not counted and the responsivity is an upper "
        "estimate. Light absorbed in the p+ and n+ regions is partly lost to recombination. The dark "
        "current depends on the Ge SRH lifetime and on interface defects that are not modelled: treat "
        "it as an order of magnitude. Charge currents, capacitance and generation are per um of length "
        "in this 2D run. "
        "Flexcompute reference simulation (tidy3d 2.13.0, defaults): VALIDATION lists the absorbed "
        "fraction, responsivity, collection and dark current. Its small-signal capacitance is 0.29 "
        "fF/um at 0 V and 0.173 fF/um at 1 V (1.7 fF over 10 um). The FDTD billed 0.06 FC (estimate "
        "0.13 FC) and each charge run 0.05 FC (mesh 0.025 FC, solve 0.025 FC, estimated at 0.025 FC "
        "typical and at most 0.07 FC maximum). "
        "Run recipe (each stage is billed: estimate first, then the yes): job = web.Job(simulation=build(**params), "
        "task_name='ge_pd'); fdtd = job.run(path='ge_pd.hdf5'); dark = charge_stage(None, **params) and "
        "bright = charge_stage(fdtd, **params), each a web.Job with a mesh step and a solve step; "
        "photocurrent = (I_bright - I_dark) * ge_length from device_characteristics.steady_dc_current_voltage; "
        "capacitance_f = dark device_characteristics.ac_capacitance_voltage (fF/um) * ge_length * 1e-15; "
        "fom = figures_of_merit(input_power_w=input_power, photocurrent_a=..., dark_current_a=..., "
        "absorbed_power_w=power_balance(fdtd)['absorbed'] * input_power, "
        "generated_pairs_per_s=generated_pairs_per_um(bright) * ge_length, capacitance_f=..., **params). "
        "Mode route: a ModeSimulation with a ModeStructureMonitor gives "
        "ModeSimulationData.optical_generation(name, mode_index=0, temperature=300, power_scale=P), "
        "with P the guided power times the length-average factor (1 - exp(-alpha L)) / (alpha L). "
        "charge_stage accepts that OpticalGenerationData as optical_data and uses it as given."
    ),
}

STAGES = ("optics", "charge")

# Each entry lists in "params" the parameters it was computed with: overrides of the
# defaults, and {} means the defaults. Reproduce an entry with build(**entry["params"]) and
# use the same params in every later stage. A run with other parameters is a different
# device: do not compare it with the entry.
_RUN = "Flexcompute reference simulation (this template with its defaults, tidy3d 2.13.0, default direct linear solver)"
VALIDATION = [
    {
        "metric": "absorbed_fraction",
        "expected": 0.813,
        "rel_tol": 0.05,
        "params": {},
        "source": _RUN + ": power_balance at 1550 nm (reflected 0.005, transmitted 0.105, scattered "
                  "0.076). ge_mode gives 2111.5 /cm, so the mode alone predicts 0.879. The FDTD reached "
                  "the 1e-5 shutoff at 44 % of run_time",
    },
    {
        "metric": "responsivity_a_per_w",
        "expected": 1.007,
        "bias_V": 0.0,
        "rel_tol": 0.05,
        "params": {},
        "source": _RUN + ": (I_bright - I_dark) * 10 um / 1 mW at 0 V, 1.008 A/W at 0.5, 1 and 2 V. "
                  "Above the measured range: no metal absorption and no defects. The unstrained Nunley Ge absorbs "
                  "less than strained Ge-on-Si and works the other way",
    },
    {
        "metric": "collection_efficiency",
        "expected": 0.991,
        "bias_V": 0.0,
        "rel_tol": 0.03,
        "params": {},
        "source": _RUN + ": photocurrent over q times the pairs generated in the Ge at 0 V (0.992 at "
                  "1 V). Every bias converged at rel_tol 1e-12, dark and bright",
    },
    {
        "metric": "dark_current_a",
        "expected": 2.02e-9,
        "bias_V": 1.0,
        "rel_tol": 0.05,
        "params": {},
        "source": _RUN + ": 2.02 nA at 1 V over 10 um, 1.35 nA at 0.5 V and 2.65 nA at 2 V, 1e-16 A at "
                  "0 V. A direct-solver dark run at rel_tol 1e-10 agrees with it within 1e-6 at every reverse bias. "
                  "On linear_solver='iterative' the dark runs at 1e-12 and 1e-13 agree with it within 5e-4, "
                  "while at 1e-10 the 0.5 V, 1 V and 2 V values move by 9 %, 5 % and 0.3 %",
    },
]

_TEMPERATURE = 300.0
_REL_TOL = 1e-12
_SSAC_FREQ = 1e9  # Hz, far below the transit and RC roll-off, so Im(Y) / (2 pi f) is the capacitance
_SSAC_AMPLITUDE = 1e-3  # V
_SI_EPSILON_DC = 11.7
_OXIDE_EPSILON_DC = 3.9
_GENERATION_MONITOR = "ge_generation"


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
    _check(values)
    return values


def _check(values: dict[str, object]) -> None:
    num_freqs = values["num_freqs"]
    if isinstance(num_freqs, bool) or not isinstance(num_freqs, int) or num_freqs < 1:
        raise ValueError("num_freqs must be a positive integer.")
    if not 0 < values["slab_thickness"] < values["si_thickness"]:
        raise ValueError("slab_thickness must be positive and thinner than si_thickness.")
    if values["ge_width"] > values["si_width"]:
        raise ValueError("ge_width must not exceed si_width: the Ge sits on the full-thickness Si.")
    if not 0 < values["doped_width"] < values["ge_width"] / 2 - 0.05:
        raise ValueError("doped_width must be positive and leave an undoped Ge region between the p+ and n+ sides.")
    if not 0 < values["contact_width"] <= values["doped_width"]:
        raise ValueError("contact_width must be positive and no wider than doped_width (each contact sits on its doped side).")
    absorption = values["ge_absorption_per_cm"]
    if absorption is not None and absorption <= 0:
        raise ValueError("ge_absorption_per_cm must be positive, or None for the Nunley value.")
    if not len(values["reverse_bias_voltages"]):
        raise ValueError("reverse_bias_voltages needs at least one voltage.")


def build(**params):
    """Stage 1: the FDTD simulation that records where the Ge absorbs the light."""
    values = _values(params)
    return _build_optics(values, _layout(values))


def _ge_optical_medium(td, wavelength, ge_absorption_per_cm):
    """Single-frequency Ge: the Nunley n and k at the wavelength, or k from a measured absorption."""
    import numpy as np

    freq0 = td.C_0 / wavelength
    n, k = (float(np.squeeze(value)) for value in td.material_library["Ge"]["Nunley"].nk_model(freq0))
    if ge_absorption_per_cm is not None:
        k = ge_absorption_per_cm * 1e-4 * wavelength / (4 * np.pi)  # alpha in 1/um
    return td.medium_from_nk(n=n, k=k, freq=freq0, name="Ge optical")


def _layout(values: dict[str, object]) -> dict[str, float]:
    si_thickness = values["si_thickness"]
    ge_thickness = values["ge_thickness"]
    return {
        "z_ge_bottom": si_thickness,
        "z_ge_top": si_thickness + ge_thickness,
        "y_ge_edge": values["ge_width"] / 2,
        "y_junction": values["ge_width"] / 2 - values["doped_width"],
        "x_ge_center": values["ge_length"] / 2,
    }


def _build_optics(values, layout):
    import numpy as np
    import tidy3d as td

    wavelength, wavelength_span, num_freqs = values["wavelength"], values["wavelength_span"], values["num_freqs"]
    si_width, si_thickness, slab_thickness = values["si_width"], values["si_thickness"], values["slab_thickness"]
    ge_width, ge_thickness, ge_length = values["ge_width"], values["ge_thickness"], values["ge_length"]

    freq0 = td.C_0 / wavelength
    freqs = (
        np.array([freq0])
        if num_freqs == 1
        else np.linspace(td.C_0 / (wavelength + wavelength_span / 2), td.C_0 / (wavelength - wavelength_span / 2), num_freqs)
    )
    fwidth = 0.5 * (td.C_0 / (wavelength - wavelength_span / 2) - td.C_0 / (wavelength + wavelength_span / 2))

    # Lossless, non-dispersive Si and oxide at their index at the center wavelength: all absorbed
    # power is in the Ge, and dispersive fits running through the PML made a long run diverge.
    def constant_index(medium, name):
        n = float(np.real(np.squeeze(medium.nk_model(freq0)[0])))
        return td.Medium(permittivity=n**2, name=name)

    si = constant_index(td.material_library["cSi"]["Palik_NoLoss"], "Si")
    oxide = constant_index(td.material_library["SiO2"]["Palik_NoLoss"], "SiO2")
    # The charge model rides along so the optical generation can read the Ge band gap.
    ge = td.MultiPhysicsMedium(
        name="Ge",
        optical=_ge_optical_medium(td, wavelength, values["ge_absorption_per_cm"]),
        charge=_ge_semiconductor(td, values=values, layout=layout, generation=None),
    )

    # Domain: input waveguide before the Ge, a gap after it, oxide above and below.
    x_min, x_max = -2.0, ge_length + 1.5
    half_y = max(si_width, ge_width) / 2 + 1.5
    z_min, z_max = -1.0, si_thickness + ge_thickness + 1.0
    extend = 5.0  # um past every face, so the rib runs through the PML

    # One rib structure (core plus slab) so the mode window sees a single waveguide core.
    y_far = half_y + extend
    rib = td.PolySlab(
        axis=0,
        slab_bounds=(x_min - extend, x_max + extend),
        vertices=[
            (-y_far, 0.0), (y_far, 0.0), (y_far, slab_thickness), (si_width / 2, slab_thickness),
            (si_width / 2, si_thickness), (-si_width / 2, si_thickness),
            (-si_width / 2, slab_thickness), (-y_far, slab_thickness),
        ],
    )
    ge_box = td.Box(
        center=(ge_length / 2, 0.0, si_thickness + ge_thickness / 2),
        size=(ge_length, ge_width, ge_thickness),
    )
    structures = [
        td.Structure(geometry=rib, medium=si, name="si_rib"),
        td.Structure(geometry=ge_box, medium=ge, name="ge"),
    ]

    x_source = x_min + 0.8
    source = td.ModeSource(
        center=(x_source, 0.0, si_thickness / 2),
        size=(0, 2 * half_y - 1.0, 1.8),
        source_time=td.GaussianPulse(freq0=freq0, fwidth=fwidth),
        mode_spec=td.ModeSpec(num_modes=1),
        direction="+",
        mode_index=0,
        name="mode_source",
    )
    # The mode source sends power only in +x, so the flux behind it is the reflected power (negative).
    flux_back = td.FluxMonitor(center=(x_min + 0.4, 0.0, 0.0), size=(0, td.inf, td.inf), freqs=freqs, name="flux_back")
    flux_in = td.FluxMonitor(center=(-0.6, 0.0, 0.0), size=(0, td.inf, td.inf), freqs=freqs, name="flux_in")
    flux_out = td.FluxMonitor(center=(ge_length + 0.75, 0.0, 0.0), size=(0, td.inf, td.inf), freqs=freqs, name="flux_out")
    generation = td.FieldStructureMonitor(
        center=ge_box.center, size=ge_box.size, freqs=[freq0], name=_GENERATION_MONITOR
    )
    # Mode of the Ge-loaded cross-section (the highest-index mode sits in the Ge).
    ge_mode = td.ModeSolverMonitor(
        center=(ge_length / 2, 0.0, si_thickness / 2 + ge_thickness / 2),
        size=(0, 2 * half_y - 1.0, si_thickness + ge_thickness + 1.2),
        freqs=[freq0], mode_spec=td.ModeSpec(num_modes=1), name="ge_mode",
    )

    return td.Simulation(
        center=((x_min + x_max) / 2, 0.0, (z_min + z_max) / 2),
        size=(x_max - x_min, 2 * half_y, z_max - z_min),
        structures=structures,
        sources=[source],
        monitors=[flux_back, flux_in, flux_out, generation, ge_mode],
        # Long enough for the fields to decay. The shutoff ends the run early, and the billed
        # cost follows the steps that ran.
        run_time=td.RunTimeSpec(quality_factor=3),
        shutoff=1e-5,
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=15, wavelength=wavelength - wavelength_span / 2),
        boundary_spec=td.BoundarySpec.all_sides(boundary=td.PML()),
        medium=oxide,
    )


def optical_generation(optical_data, input_power=1.0):
    """Built-in optical generation over the Ge from stage-1 data, scaled to ``input_power`` (W)."""
    return optical_data.optical_generation(
        _GENERATION_MONITOR, temperature=_TEMPERATURE, power_scale=input_power
    )


def power_balance(optical_data):
    """Fractions of the source power at the center frequency: reflected, transmitted, absorbed in
    the Ge, and scattered out of the waveguide (the rest)."""
    import numpy as np

    freq0 = float(np.asarray(optical_data[_GENERATION_MONITOR].Ex.f)[0])

    def flux(name):
        return float(np.real(optical_data[name].flux.sel(f=freq0, method="nearest")))

    # Each Yee sample times its control volume, clipped to the monitor: a trapezoid over the
    # colocated density would also count the recording margin one cell outside the Ge.
    loss = optical_data.per_structure_loss(_GENERATION_MONITOR)
    ge_index = [structure.name for structure in optical_data.simulation.structures].index("ge")
    absorbed = float(np.real(loss.sel(structure_index=ge_index, f=freq0, method="nearest")))
    reflected = -flux("flux_back")
    transmitted = flux("flux_out")
    return {
        "reflected": reflected,
        "transmitted": transmitted,
        "absorbed": absorbed,
        "scattered": 1.0 - reflected - transmitted - absorbed,
    }


def modal_absorption_per_cm(optical_data, wavelength):
    """Modal absorption alpha_mode = 4 pi Im(n_eff) / lambda (1/cm) of the Ge-loaded mode."""
    import numpy as np

    n_complex = complex(np.asarray(optical_data["ge_mode"].n_complex).ravel()[0])
    return 4 * np.pi * n_complex.imag / (wavelength * 1e-4)


def _photon_energy_ev(wavelength_um):
    """Photon energy h c / lambda in eV (td.HBAR is in eV*s, td.C_0 in um/s)."""
    import math

    import tidy3d as td

    return 2 * math.pi * td.HBAR * td.C_0 / wavelength_um


def _cross_section_rate(td, rate_um3, x_plane, ge_length):
    """The generation rate (1/(um^3 s)) averaged over the Ge length onto the charge plane.

    The rate is zero outside the Ge, so its integral along x divided by ge_length is the mean
    over the Ge whatever x span the data covers.
    """
    import numpy as np

    data = rate_um3
    if "x" in data.dims and data.sizes["x"] > 1:
        data = data.integrate("x") / ge_length
    elif "x" in data.dims:
        data = data.isel(x=0, drop=True)
    values = np.asarray(data.transpose("y", "z"))[np.newaxis, :, :]
    return td.SpatialDataArray(
        values, coords={"x": [x_plane], "y": np.asarray(data["y"]), "z": np.asarray(data["z"])}
    )


def charge_stage(optical_data=None, **params):
    """Stage 2: the 2D CHARGE run of the cross-section, the bright run when ``optical_data`` is given.

    ``optical_data`` is the stage-1 simulation data, whose optical generation is scaled by
    ``input_power``, or an OpticalGenerationData already scaled to watts (for example from
    ModeSimulationData.optical_generation), used as given. Either is averaged along x.
    ``None`` gives the dark run, which adds a small-signal solve at every bias for the capacitance.
    """
    values = _values(params)
    voltages = [float(v) for v in values["reverse_bias_voltages"]]

    import tidy3d as td

    layout = _layout(values)
    generation = None
    if optical_data is not None:
        if not isinstance(optical_data, td.OpticalGenerationData):
            optical_data = optical_generation(optical_data, values["input_power"])
        profile = _cross_section_rate(td, optical_data.generation_rate, layout["x_ge_center"], values["ge_length"])
        generation = td.DistributedGeneration.from_rate_um3(profile)
    return _build_charge(values, layout, voltages, generation)


def generated_pairs_per_um(charge_simulation):
    """Electron-hole pairs generated per second and per um of length in the bright charge stage.

    The photocurrent divided by q times this number is the collection efficiency.
    """
    import numpy as np
    import tidy3d as td

    ge = next(structure for structure in charge_simulation.structures if structure.name == "ge")
    rates = [model for model in ge.medium.charge.R if isinstance(model, td.DistributedGeneration)]
    if not rates:
        return 0.0
    rate = rates[0].rate.isel(x=0, drop=True)  # 1/(cm^3 s) on the y-z plane
    # Only the Ge receives the generation, so integrate over its cross-section (1 pm slack keeps
    # samples that lie on its faces).
    (_, y_lo, z_lo), (_, y_hi, z_hi) = ge.geometry.bounds
    slack = 1e-6
    inside = rate.sel(y=slice(y_lo - slack, y_hi + slack), z=slice(z_lo - slack, z_hi + slack))
    trapezoid = getattr(np, "trapezoid", None) or np.trapz
    area_integral = trapezoid(trapezoid(np.asarray(inside), np.asarray(inside["z"]), axis=1), np.asarray(inside["y"]))
    return float(area_integral) * 1e-12  # (1/(cm^3 s)) * um^2 -> 1/(s um)


def _ge_semiconductor(td, *, values, layout, generation):
    """Ge charge model with the lateral PIN doping. Values and sources as in the template notes."""
    lifetime = values["ge_srh_lifetime"]
    recombination = [
        td.ShockleyReedHallRecombination(tau_n=lifetime, tau_p=lifetime),
        # Martin et al., Sol. Energy Mater. Sol. Cells 291, 113741 (2025).
        td.RadiativeRecombination(r_const=6.4e-14),
        # Conradt and Aengenheister, Solid State Commun. 10, 321 (1972), as Martin 2025 tabulates it.
        td.AugerRecombination(c_n=1e-31, c_p=1e-31),
    ]
    if generation is not None:
        recombination.append(generation)
    inf = td.inf
    edge, junction = layout["y_ge_edge"], layout["y_junction"]
    # Boxes reach 0.1 um past the Ge faces, so no box face lies on a Ge face. The Gaussian is flat
    # from the outer side face (source) and falls to the background over the inner half.
    z_lo, z_hi = layout["z_ge_bottom"] - 0.1, layout["z_ge_top"] + 0.1
    width = values["doped_width"] / 2
    background = td.ConstantDoping(center=(0, 0, 0), size=(inf, inf, inf), concentration=values["ge_background_doping"])
    p_side = td.GaussianDoping.from_bounds(
        rmin=(-inf, -edge - 0.1, z_lo), rmax=(inf, -junction, z_hi),
        concentration=values["contact_doping"], ref_con=values["ge_background_doping"], width=width, source="ymin",
    )
    n_side = td.GaussianDoping.from_bounds(
        rmin=(-inf, junction, z_lo), rmax=(inf, edge + 0.1, z_hi),
        concentration=values["contact_doping"], ref_con=values["ge_background_doping"], width=width, source="ymax",
    )
    return td.SemiconductorMedium(
        permittivity=16.2,  # Ioffe NSM archive
        electron_affinity=4.0,  # eV, Ioffe NSM archive
        # Four L valleys, cyclotron masses of Dresselhaus, Kip and Kittel, Phys. Rev. 98, 368 (1955).
        N_c=td.MultiValleyEffectiveDOS(m_eff_long=1.58, m_eff_trans=0.082, N_valley=4),
        # Light and heavy hole masses of the Ioffe NSM archive.
        N_v=td.DualValleyEffectiveDOS(m_eff_lh=0.043, m_eff_hh=0.33),
        # Thurmond, J. Electrochem. Soc. 122, 1133 (1975): 0.6634 eV at 300 K.
        E_g=td.VarshniEnergyBandGap(eg_0=0.7437, alpha=4.774e-4, beta=235.0),
        # Caughey-Thomas fits to Menendez, Xu and Kouvetakis, Mater. Sci. Semicond. Process. 164,
        # 107596 (2023): electrons from their phosphorus curve with their T^-1.66 law, holes with
        # the T^-2.33 lattice-scattering law of Morin, Phys. Rev. 93, 62 (1954).
        mobility_n=td.CaugheyThomasMobility(
            mu_min=139.0, mu=3786.0, ref_N=1.41e17, exp_N=0.567, exp_1=-1.66, exp_2=-1.66, exp_3=0.0, exp_4=0.0
        ),
        mobility_p=td.CaugheyThomasMobility(
            mu_min=1.0, mu=1776.0, ref_N=1.393e17, exp_N=0.434, exp_1=-2.33, exp_2=-2.33, exp_3=0.0, exp_4=0.0
        ),
        R=recombination,
        N_a=[background, p_side],
        N_d=[n_side],
    )


def _build_charge(values, layout, voltages, generation):
    import tidy3d as td

    inf = td.inf
    si_width = values["si_width"]
    si_thickness = values["si_thickness"]
    slab_thickness = values["slab_thickness"]
    edge, junction = layout["y_ge_edge"], layout["y_junction"]
    x_plane = layout["x_ge_center"]
    contact_width = values["contact_width"]
    contact_thickness = 0.1
    z_top = layout["z_ge_top"]
    half_y = si_width / 2 + 0.8

    # The Si carries no current here: an insulator for the charge solve (see the notes).
    si = td.MultiPhysicsMedium(name="Si", charge=td.ChargeInsulatorMedium(permittivity=_SI_EPSILON_DC))
    ge = td.MultiPhysicsMedium(
        name="Ge", charge=_ge_semiconductor(td, values=values, layout=layout, generation=generation)
    )
    metal = td.MultiPhysicsMedium(name="metal", charge=td.ChargeConductorMedium(conductivity=1.0))
    oxide = td.MultiPhysicsMedium(name="oxide", charge=td.ChargeInsulatorMedium(permittivity=_OXIDE_EPSILON_DC))

    structures = [
        td.Structure(geometry=td.Box(center=(0, 0, slab_thickness / 2), size=(inf, 2 * half_y + 2.0, slab_thickness)), medium=si, name="si_slab"),
        td.Structure(geometry=td.Box(center=(0, 0, si_thickness / 2), size=(inf, si_width, si_thickness)), medium=si, name="si_core"),
        td.Structure(
            geometry=td.Box(center=(0, 0, (layout["z_ge_bottom"] + z_top) / 2), size=(inf, 2 * edge, values["ge_thickness"])),
            medium=ge, name="ge",
        ),
        td.Structure(
            geometry=td.Box.from_bounds((-inf, -edge, z_top), (inf, -edge + contact_width, z_top + contact_thickness)),
            medium=metal, name="anode",
        ),
        td.Structure(
            geometry=td.Box.from_bounds((-inf, edge - contact_width, z_top), (inf, edge, z_top + contact_thickness)),
            medium=metal, name="cathode",
        ),
    ]

    # Reverse bias: the n+ cathode goes to +V with the p+ anode grounded (N side positive).
    # The dark run drives the cathode with a small signal as well, for the capacitance.
    if generation is None:
        cathode_source = td.SSACVoltageSource(voltage=voltages, amplitude=_SSAC_AMPLITUDE)
    else:
        cathode_source = td.DCVoltageSource(voltage=voltages)
    boundary_spec = [
        td.HeatChargeBoundarySpec(
            placement=td.StructureBoundary(structure="cathode"),
            condition=td.VoltageBC(source=cathode_source),
        ),
        td.HeatChargeBoundarySpec(
            placement=td.StructureBoundary(structure="anode"),
            condition=td.VoltageBC(source=td.GroundVoltage()),
        ),
    ]

    plane = dict(center=(x_plane, 0, 0), size=(0, inf, inf))
    # Data on the solver's own mesh, as in the other charge templates.
    monitors = [
        td.SteadyPotentialMonitor(name="potential", unstructured=True, **plane),
        td.SteadyFreeCarrierMonitor(name="carriers", unstructured=True, **plane),
        td.SteadyElectricFieldMonitor(name="efield", unstructured=True, **plane),
    ]

    # The p+/i and i/n+ edges lie inside one medium, so they get no automatic refinement.
    def line(y):
        return td.GridRefinementLine(
            r1=(x_plane, y, layout["z_ge_bottom"]), r2=(x_plane, y, z_top),
            dl_near=0.004, distance_near=0.02, distance_bulk=0.06,
        )

    grid_spec = td.DistanceUnstructuredGrid(
        dl_interface=0.01, dl_bulk=0.08, distance_interface=0.03, distance_bulk=0.4,
        relative_min_dl=0, uniform_grid_mediums=["Ge"],
        mesh_refinements=[line(-junction), line(junction)],
    )
    z_bottom = -0.3
    z_max = z_top + contact_thickness + 0.2

    # Degenerate contact doping needs Fermi-Dirac statistics. rel_tol 1e-12 resolves the small
    # dark current, and half-volt sub-steps join the biases.
    analysis = dict(
        temperature=_TEMPERATURE,
        fermi_dirac=True,
        convergence_dv=0.5,
        tolerance_settings=td.ChargeToleranceSpec(rel_tol=_REL_TOL),
    )
    if generation is None:
        analysis_spec = td.IsothermalSSACAnalysis(freqs=[_SSAC_FREQ], at_voltages=voltages, **analysis)
    else:
        analysis_spec = td.IsothermalSteadyChargeDCAnalysis(**analysis)
    return td.HeatChargeSimulation(
        center=(x_plane, 0, (z_max + z_bottom) / 2),
        size=(0, 2 * half_y, z_max - z_bottom),
        medium=oxide,
        structures=structures,
        boundary_spec=boundary_spec,
        monitors=monitors,
        grid_spec=grid_spec,
        analysis_spec=analysis_spec,
    )


def figures_of_merit(
    *,
    input_power_w,
    photocurrent_a,
    dark_current_a=0.0,
    absorbed_power_w=None,
    generated_pairs_per_s=None,
    wavelength_um=None,
    capacitance_f=None,
    load_resistance_ohm=50.0,
    series_resistance_ohm=0.0,
    intrinsic_thickness_um=None,
    saturation_velocity_cm_per_s=6.5e6,
    absorption_per_cm=None,
    **params,
):
    """Photodetector figures of merit from totals (A, W, F, 1/s). Bandwidths are analytic estimates.

    Pass the build's ``**params``: the quantum efficiencies use their ``wavelength``, unless
    ``wavelength_um`` is given.
    ``photocurrent_a`` is I_bright - I_dark for the whole device (2D currents times ge_length).
    ``generated_pairs_per_s`` (generated_pairs_per_um times ge_length) gives the collection.
    ``capacitance_f`` is the small-signal capacitance of the dark run times ge_length.
    """
    import math

    import tidy3d as td

    values = _values(params)
    if wavelength_um is None:
        wavelength_um = values["wavelength"]
    responsivity = abs(photocurrent_a) / input_power_w
    eqe = responsivity * _photon_energy_ev(wavelength_um)  # R * h c / (q lambda)
    metrics = {
        "responsivity_a_per_w": responsivity,
        "external_quantum_efficiency": eqe,
        "dark_current_a": abs(dark_current_a),
    }
    if absorbed_power_w is not None:
        absorbed_fraction = absorbed_power_w / input_power_w
        metrics["absorbed_fraction"] = absorbed_fraction
        metrics["internal_quantum_efficiency"] = eqe / absorbed_fraction if absorbed_fraction > 0 else float("nan")
    if generated_pairs_per_s:
        metrics["collection_efficiency"] = abs(photocurrent_a) / (td.Q_e * generated_pairs_per_s)
    if absorption_per_cm:
        metrics["absorption_length_um"] = 1e4 / absorption_per_cm
    f_rc = f_t = None
    if capacitance_f:
        f_rc = 1 / (2 * math.pi * (load_resistance_ohm + series_resistance_ohm) * capacitance_f)
        metrics["rc_bandwidth_hz"] = f_rc
    if intrinsic_thickness_um:
        f_t = 0.45 * saturation_velocity_cm_per_s * 1e4 / intrinsic_thickness_um  # v in um/s
        metrics["transit_bandwidth_hz"] = f_t
    if f_rc and f_t:
        metrics["bandwidth_3db_hz"] = 1 / math.sqrt(1 / f_rc**2 + 1 / f_t**2)
    return metrics
