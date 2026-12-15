from __future__ import annotations


TEMPLATE = {
    "id": "transient_heater_response",
    "name": "Transient Thermo-Optic Heater Response (unsteady HEAT)",
    "category": "active_devices",
    "sim_type": "HEAT_CHARGE",
    "description": (
        "Unsteady 2D heat solve of a TiN heater above an SOI strip waveguide, switched on at "
        "t = 0, on the TransientThermoOpticShifter stack. Records the mean core temperature at "
        "every time step and the full temperature at the last step. Gives the 10-90 % rise "
        "time, the temperature rise reached, and whether the run settled; for this linear "
        "problem the fall time after switch-off equals the rise time."
    ),
    "tags": ["thermal", "thermo-optic", "transient", "rise time", "heater", "HEAT_CHARGE", "TCAD", "SOI", "active"],
    "platform": "SOI",
    "wavelength_range": [1.5, 1.6],
    "parameters": {
        "wg_width":             {"default": 0.5,    "unit": "um",        "label": "Strip core width"},
        "wg_height":            {"default": 0.22,   "unit": "um",        "label": "Strip core height (Si layer)"},
        "box_thickness":        {"default": 2.0,    "unit": "um",        "label": "Buried oxide between substrate and core"},
        "cladding_gap":         {"default": 2.0,    "unit": "um",        "label": "Oxide between core top and heater bottom"},
        "oxide_above_heater":   {"default": 0.08,   "unit": "um",        "label": "Oxide covering the heater top"},
        "heater_width":         {"default": 2.0,    "unit": "um",        "label": "Heater width"},
        "heater_thickness":     {"default": 0.2,    "unit": "um",        "label": "Heater thickness"},
        "heater_length":        {"default": 320.0,  "unit": "um",        "label": "Heater length along the waveguide"},
        "heater_power":         {"default": 0.0239, "unit": "W",         "label": "Total heater power, switched on at t = 0"},
        "substrate_thickness":  {"default": 6.0,    "unit": "um",        "label": "Si substrate kept in the domain; its bottom is the heat sink"},
        "domain_width":         {"default": 40.0,   "unit": "um",        "label": "Heat-domain width (x)"},
        "ambient_temperature":  {"default": 300.0,  "unit": "K",         "label": "Initial, heat-sink and ambient temperature"},
        "top_transfer_coeff":   {"default": 10.0,   "unit": "W/(m^2*K)", "label": "Convection coefficient at the top oxide surface"},
        "k_si":                 {"default": 148.0,  "unit": "W/(m*K)",   "label": "Bulk Si (substrate) thermal conductivity"},
        "k_si_film":            {"default": 90.0,   "unit": "W/(m*K)",   "label": "Thin-film Si (core) thermal conductivity"},
        "k_sio2":               {"default": 1.38,   "unit": "W/(m*K)",   "label": "SiO2 thermal conductivity"},
        "k_metal":              {"default": 28.0,   "unit": "W/(m*K)",   "label": "Heater (TiN) thermal conductivity"},
        "time_step":            {"default": 0.5e-6, "unit": "s",         "label": "Time step of the unsteady solve"},
        "total_time_steps":     {"default": 120,    "unit": "",          "label": "Number of time steps (at most 1000)"},
        "mesh_dl_interface":    {"default": 0.06,   "unit": "um",        "label": "Heat mesh size at material interfaces"},
        "mesh_dl_bulk":         {"default": 0.3,    "unit": "um",        "label": "Heat mesh size in the bulk"},
    },
    "monitors": [
        {"name": "T_core", "type": "TemperatureMonitor", "purpose": "Core temperature at every time step (rise curve)"},
        {"name": "T_region", "type": "TemperatureMonitor", "purpose": "Temperature around core and heater at the last time step (peak rise)"},
    ],
    "suggested_analyses": [
        "rise_curve(data) -> (times in s, mean core delta T in K); figures_of_merit(times, delta_T) -> 10-90 % rise time",
        "Peak temperature rise at the last step: max of data['T_region'].temperature minus ambient",
        "Check settled: the last 10 % of the curve should change by less than 2 %; else raise total_time_steps",
        "Phase response follows the core temperature: phase(t) ~ phase_steady * delta_T(t) / delta_T_steady",
    ],
    "references": [
        "https://docs.flexcompute.com/projects/tidy3d/en/latest/notebooks/TransientThermoOpticShifter.html",
        "Harris et al., Opt. Express 22, 10487 (2014): doped-Si and silicide heaters 2.2-2.8 us; undercut 144 us",
        "Jacques et al., Opt. Express 27, 10456 (2019): the best N++ heater (2.2 us) was about 2.5x faster than TiN",
    ],
    "notes": (
        "Needs tidy3d >= 2.12. Coordinates: x across the waveguide, z vertical, y along it; the "
        "heat simulation is 2D, so heater_power is spread over heater_length. The heater turns "
        "on at t = 0 from a uniform ambient temperature (UnsteadyHeatAnalysis). Billed stage: "
        "the unsteady heat solve; cost grows with total_time_steps (the 60-step reference run was "
        "estimated at up to 0.285 FlexCredits for the solve). There is no optical stage: the "
        "phase follows the mean core temperature, so the core rise time is the phase rise time; "
        "the steady phase comes from metal_heater_phase_shifter. The rise time has no PASS/FAIL "
        "target: no published value matches this 2D stack. Scale check (derived): heat must "
        "diffuse from the heater to the wafer, distance L = box_thickness + wg_height + "
        "cladding_gap (4.22 um here); L^2/alpha with alpha_SiO2 = k/(rho*c) = 8.8e-7 m^2/s "
        "gives about 20 us, and a 2D cross-section (an infinitely long heater) has a slow tail. "
        "Measured TiN heaters on standard SOI switch in a few us (about 5.5 us, derived from "
        "Jacques 2019); their stacks differ from this one. Tidy3D <= 2.12.1 may warn that "
        "the simulated time exceeds 100 characteristic times; that estimate is off by 1e18 and "
        "the warning can be ignored."
    ),
}

STAGES = ("heat",)

# Each entry lists in "params" the parameters it was computed with: overrides of the
# defaults, and {} means the defaults. Reproduce an entry with build(**entry["params"]) and
# use the same params in every later stage. A run with other parameters is a different
# device: do not compare it with the entry.
VALIDATION = [
    {
        "metric": "peak_rise_K",
        "expected": 36.54,
        "rel_tol": 0.07,
        "params": {},
        "source": (
            "Flexcompute reference transient heater simulation: same stack, "
            "74.69 uW/um, peak delta T at t = 60 us over the region around core and heater"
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
    steps = values["total_time_steps"]
    if not isinstance(steps, int) or isinstance(steps, bool) or not 1 <= steps <= 1000:
        raise ValueError("total_time_steps must be an integer from 1 to 1000")
    return values


def build(**params):
    """Build the unsteady 2D heat simulation."""
    return _build_heat(**_values(params))


def _layout(v):
    """Vertical positions (um): substrate top at z = 0."""
    core_z0 = v["box_thickness"]
    core_z1 = core_z0 + v["wg_height"]
    heater_z0 = core_z1 + v["cladding_gap"]
    heater_z1 = heater_z0 + v["heater_thickness"]
    oxide_top = heater_z1 + v["oxide_above_heater"]
    return {
        "substrate_bottom": -v["substrate_thickness"],
        "core_z0": core_z0,
        "core_z1": core_z1,
        "core_zc": 0.5 * (core_z0 + core_z1),
        "heater_z0": heater_z0,
        "heater_z1": heater_z1,
        "oxide_top": oxide_top,
        "domain_top": oxide_top + 2.0,
    }


def _build_heat(**v):
    import tidy3d as td

    z = _layout(v)
    inf = td.inf
    si_bulk = td.MultiPhysicsMedium(
        name="Si",
        heat=td.SolidMedium.from_si_units(conductivity=v["k_si"], capacity=711, density=2330),
    )
    si_film = td.MultiPhysicsMedium(
        name="Si_film",
        heat=td.SolidMedium.from_si_units(conductivity=v["k_si_film"], capacity=711, density=2330),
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
            medium=si_bulk,
        ),
        td.Structure(
            name="oxide",
            geometry=td.Box.from_bounds((-inf, -inf, 0.0), (inf, inf, z["oxide_top"])),
            medium=sio2,
        ),
        td.Structure(
            name="core",
            geometry=td.Box.from_bounds((-w / 2, -inf, z["core_z0"]), (w / 2, inf, z["core_z1"])),
            medium=si_film,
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

    steps = v["total_time_steps"]
    region_bottom = z["core_z0"] - 1.0
    region_top = z["oxide_top"]
    monitors = [
        td.TemperatureMonitor(
            name="T_core",
            center=(0.0, 0.0, z["core_zc"]),
            size=(w, 0.0, v["wg_height"]),
            unstructured=True,
            interval=1,
        ),
        td.TemperatureMonitor(
            name="T_region",
            center=(0.0, 0.0, 0.5 * (region_bottom + region_top)),
            size=(min(30.0, v["domain_width"]), 0.0, region_top - region_bottom),
            unstructured=True,
            interval=steps,
        ),
    ]

    bottom, top = z["substrate_bottom"], z["domain_top"]
    return td.HeatChargeSimulation(
        center=(0.0, 0.0, 0.5 * (bottom + top)),
        size=(v["domain_width"], 0.0, top - bottom),
        medium=air,
        structures=structures,
        sources=sources,
        boundary_spec=boundary_spec,
        monitors=monitors,
        analysis_spec=td.UnsteadyHeatAnalysis(
            initial_temperature=v["ambient_temperature"],
            unsteady_spec=td.UnsteadySpec(time_step=v["time_step"], total_time_steps=steps),
        ),
        grid_spec=td.DistanceUnstructuredGrid(
            dl_interface=v["mesh_dl_interface"],
            dl_bulk=v["mesh_dl_bulk"],
            distance_interface=0.2,
            distance_bulk=4.0,
            relative_min_dl=0.0,
        ),
    )


def rise_curve(tcad_data, ambient_temperature=300.0, monitor="T_core"):
    """(times in s, mean core temperature rise in K) from the unsteady heat result.

    Accepts HeatChargeSimulationData or the monitor's TemperatureData. The mean is a plain
    average over the mesh nodes inside the core.
    """
    import numpy as np

    data = tcad_data[monitor] if hasattr(tcad_data, "simulation") else tcad_data
    temperature = data.temperature
    values = temperature.values
    if "t" not in values.dims:
        raise ValueError("expected a time dimension 't' in the monitor data")
    times = np.asarray(values.coords["t"].values, dtype=float)
    mean = values.mean(dim="index").values
    return times, np.asarray(mean, dtype=float) - ambient_temperature


def figures_of_merit(times, delta_T, *, steady_delta_T=None, settle_tolerance=0.02):
    """Rise metrics from a step response.

    times (s) and delta_T (K) of the mean core temperature after the heater turns on at t = 0.
    steady_delta_T: the final rise if known (for example from a steady run); otherwise the last
    value is used and `settled` reports whether the last 10 % of the curve changed by less than
    settle_tolerance. The fall time after switch-off equals the rise time (linear system).
    """
    import numpy as np

    t = np.asarray(times, dtype=float)
    y = np.asarray(delta_T, dtype=float)
    if t.ndim != 1 or t.shape != y.shape or len(t) < 3:
        raise ValueError("times and delta_T must be 1D arrays of the same length (>= 3)")
    order = np.argsort(t)
    t, y = t[order], y[order]
    t = np.concatenate([[0.0], t]) if t[0] > 0 else t
    y = np.concatenate([[0.0], y]) if len(y) < len(t) else y
    final = float(steady_delta_T) if steady_delta_T is not None else float(y[-1])
    if final <= 0:
        raise ValueError("the temperature rise must be positive")
    tail = y[int(0.9 * (len(y) - 1)):]
    settled = bool(abs(tail[-1] - tail[0]) <= settle_tolerance * final)

    def crossing(level):
        target = level * final
        above = np.nonzero(y >= target)[0]
        if len(above) == 0:
            return float("nan")
        i = above[0]
        if i == 0:
            return float(t[0])
        return float(t[i - 1] + (target - y[i - 1]) * (t[i] - t[i - 1]) / (y[i] - y[i - 1]))

    t10, t90 = crossing(0.1), crossing(0.9)
    rise = (t90 - t10) * 1e6
    return {
        "rise_time_10_90_us": rise,
        "fall_time_90_10_us": rise,
        "t_10_us": t10 * 1e6,
        "t_90_us": t90 * 1e6,
        "final_delta_T_K": final,
        "settled": settled,
    }
