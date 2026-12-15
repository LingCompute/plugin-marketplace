# Coupling heat and charge to optics

**Read this whole file before you act.** Some hosts cut long files when they load them. If yours shows only part of this file, or says the output was truncated, read the missing lines before you continue.

Every code block below builds with tidy3d 2.13.0. The numbers marked "local check" come from local mode solves with tidy3d 2.12.1 and do not depend on the heat or charge solver. In use, heat, charge, FDTD, mode and EME solves all run in the cloud by default and are billed: estimate first and get consent (flexagent Cloud Runs rules). Send the mode simulations of one optical stage as one `web.Batch`. Solve modes locally (`run_local()`) only when the user asks for it.

## Concepts

- **Coupling is one-way.** A heat or charge result changes the optical index. The optics never feeds back automatically.
- **Perturbation medium.** `td.PerturbationMedium` holds a base permittivity plus a rule for how it changes with temperature (`LinearHeatPerturbation`) or carrier density (`NedeljkovicSorefMashanovich`, `LinearChargePerturbation`, `CustomChargePerturbation`). It can also carry an `electro_optic_spec` for the Pockels and DC Kerr effects (`devices/electro-optic.md`).
- **`perturbed_mediums_copy(temperature=..., electron_density=..., hole_density=...)`** returns a copy in which every perturbation medium becomes a spatially varying `CustomMedium`. It exists on `Simulation` and `Scene` only. It also takes `electric_field=` (electro-optic media) and `downsample_dl=` (resampling, see B2).
- **`MultiPhysicsMedium(optical=..., heat=..., charge=...)`** lets one structure list feed all solvers. Give the heat or charge solver the multiphysics structures, and give the optical solver the unwrapped `.optical` media.

## Chain A: heat -> optics (heaters)

### A1. Heat cross-section

A 2D heat simulation has a zero size along the propagation axis (here z). Results are per um of length.

Step 1, an optical medium that reacts to temperature (bare, not wrapped):

~~~python
import numpy as np
import tidy3d as td
from tidy3d import web
inf, T0, wvl = td.inf, 300.0, 1.55
f0 = td.C_0 / wvl

def heat_pert(n, dndt):
    return td.PerturbationMedium.from_unperturbed(
        medium=td.Medium(permittivity=n**2),
        perturbation_spec=td.IndexPerturbation(
            delta_n=td.ParameterPerturbation(
                heat=td.LinearHeatPerturbation(coeff=dndt, temperature_ref=T0)),
            freq=f0))
~~~

Step 2, one multiphysics medium per material:

~~~python
si = td.MultiPhysicsMedium(name="Si", optical=heat_pert(3.48, 1.8e-4),
     heat=td.SolidMedium.from_si_units(conductivity=148, capacity=711, density=2330))
ox = td.MultiPhysicsMedium(name="SiO2", optical=heat_pert(1.444, 1e-5),
     heat=td.SolidMedium.from_si_units(conductivity=1.38, capacity=709, density=2203))
tin = td.MultiPhysicsMedium(name="TiN", optical=td.PECMedium(),
     heat=td.SolidMedium.from_si_units(conductivity=28, capacity=598, density=5240))
air = td.MultiPhysicsMedium(name="air", optical=td.Medium(), heat=td.FluidMedium())
~~~

Step 3, the layer stack (wafer, oxide, core, heater):

~~~python
box = td.Box.from_bounds
wafer = td.Structure(geometry=box(rmin=(-inf, -3.0, -inf), rmax=(inf, -2.0, inf)), medium=si, name="wafer")
oxide = td.Structure(geometry=box(rmin=(-inf, -2.0, -inf), rmax=(inf, 2.8, inf)), medium=ox, name="oxide")
core = td.Structure(geometry=td.Box(center=(0, 0.11, 0), size=(0.5, 0.22, inf)), medium=si, name="core")
heater = td.Structure(geometry=td.Box(center=(0, 2.29, 0), size=(2.0, 0.14, inf)), medium=tin, name="heater")
# The heater (y 2.22-2.36) sits inside the top oxide (top at y = 2.8), as in the heater templates.
~~~

Step 4, the heat source and boundary conditions:

~~~python
P, L = 20e-3, 100.0                                  # 20 mW over a 100 um heater
src = td.HeatSource(structures=["heater"], rate=P / L / (2.0 * 0.14))   # W/um^3
bcs = [
    td.HeatChargeBoundarySpec(   # heat sink: bottom of the wafer only
        placement=td.StructureSimulationBoundary(structure="wafer", surfaces=["y-"]),
        condition=td.TemperatureBC(temperature=T0)),
    td.HeatChargeBoundarySpec(   # weak natural convection on top
        placement=td.MediumMediumInterface(mediums=["air", "SiO2"]),
        condition=td.ConvectionBC(ambient_temperature=T0, transfer_coeff=10e-12)),  # 10 W/(m^2 K)
]
~~~

Step 5, the simulation:

~~~python
heat_sim = td.HeatChargeSimulation(
    center=(0, 0.4, 0), size=(40, 6.8, 0), medium=air,          # y from -3.0 (heat sink) to 3.8 (air)
    structures=[wafer, oxide, core, heater], sources=[src], boundary_spec=bcs,
    monitors=[td.TemperatureMonitor(center=(0, 0, 0), size=(inf, inf, 0), name="T", unstructured=True)],
    grid_spec=td.DistanceUnstructuredGrid(dl_interface=0.03, dl_bulk=0.5, distance_interface=0.1,
        distance_bulk=2.0, non_refined_structures=["wafer"], relative_min_dl=0))
# heat_data = web.run(heat_sim, task_name="heater")   # BILLED: estimate and consent first
# T = heat_data["T"].temperature                       # TriangularGridDataset, absolute K
~~~

The wide domain (40 um) matters: the side walls are insulating by default, and a narrow domain overestimates the temperature.

### A2. Optical cross-section with a pinned grid

~~~python
optic = td.Simulation(
    size=(3, 2.5, 0), run_time=1e-12, medium=td.Medium(permittivity=1.444**2),
    structures=[s.updated_copy(medium=s.medium.optical) for s in [oxide, core]],   # unwrap .optical
    grid_spec=td.GridSpec.auto(min_steps_per_wvl=25, wavelength=wvl),
    boundary_spec=td.BoundarySpec(x=td.Boundary.pml(), y=td.Boundary.pml(), z=td.Boundary.periodic()))
b = optic.grid.boundaries                             # pin: reuse these cell edges in every run
optic = optic.updated_copy(grid_spec=td.GridSpec(
    grid_x=td.CustomGridBoundaries(coords=b.x),
    grid_y=td.CustomGridBoundaries(coords=b.y),
    grid_z=td.CustomGridBoundaries(coords=b.z)))
~~~

### A3. Perturb, solve, compare

~~~python
plane = td.Box(size=(3, 2.5, 0))
spec = td.ModeSpec(num_modes=1, precision="double")
hot = optic.perturbed_mediums_copy(temperature=T)                 # T from the heat run
cold = optic.perturbed_mediums_copy(temperature=T_reference)      # same path, T = T0 everywhere
sims = {k: td.ModeSimulation.from_simulation(simulation=s, plane=plane, freqs=[f0], mode_spec=spec)
        for k, s in {"hot": hot, "cold": cold}.items()}
batch = web.Batch(simulations=sims, folder_name="heater_optics")  # default: cloud, subpixel averaging
# cost = batch.estimate_cost()                    # BILLED: show the estimate, get consent
# results = batch.run(path_dir="optics")
# Disk: optics/batch.hdf5 (keys and task ids) plus one optics/<task_id>.hdf5 per key. No file is
# named after the key. Use results[key] in this session. A later process reopens the files without
# the server (web.BatchData.load would contact it):
# b = web.Batch.from_file("optics/batch.hdf5")
# md = {k: td.ModeSimulationData.from_file(f"optics/{job.task_id}.hdf5") for k, job in b.jobs.items()}
# n = {k: complex(results[k].modes.n_complex.isel(f=0, mode_index=0)) for k in sims}
# d_neff = n["hot"].real - n["cold"].real
# dphi = 2 * np.pi * d_neff * L / wvl            # rad over the heater length
~~~

Only when the user asks for a local solve (free, no subpixel averaging without `tidy3d-extras`):

~~~python
n = {k: complex(ms.run_local().modes.n_complex.isel(f=0, mode_index=0)) for k, ms in sims.items()}
~~~

Local check (uniform +20 K, this cross-section): delta n_eff = +3.94e-3. Make the cold reference with the same data type and points as `T`, with every value set to T0.

## Chain B: charge -> optics (PN, PIN, MOS capacitor)

### B1. Charge cross-section with contacts and a reverse-bias sweep

Step 1, doped silicon and the other charge media:

~~~python
si_q = td.material_library["cSi"].variants["Si_MultiPhysics"].medium.charge   # library Si model
# Each box reaches past the silicon faces (y = 0, 0.09, 0.22).
Na = [td.ConstantDoping.from_bounds(rmin=(-5, -0.1, -inf), rmax=(0, 0.5, inf), concentration=5e17),
      td.ConstantDoping.from_bounds(rmin=(-5, -0.1, -inf), rmax=(-2.5, 0.5, inf), concentration=1e19)]
Nd = [td.ConstantDoping.from_bounds(rmin=(0, -0.1, -inf), rmax=(5, 0.5, inf), concentration=5e17),
      td.ConstantDoping.from_bounds(rmin=(2.5, -0.1, -inf), rmax=(5, 0.5, inf), concentration=1e19)]
siq = td.MultiPhysicsMedium(name="Si", charge=si_q.updated_copy(N_a=Na, N_d=Nd))   # cm^-3, boxes add
oxq = td.MultiPhysicsMedium(name="SiO2", charge=td.ChargeInsulatorMedium(permittivity=3.9))
al = td.MultiPhysicsMedium(name="Al", charge=td.ChargeConductorMedium(conductivity=35))  # S/um
air_q = td.MultiPhysicsMedium(name="air", heat=td.FluidMedium())
~~~

Step 2, the rib, the slab and two separate contact structures:

~~~python
box = td.Box.from_bounds
structures = [
    td.Structure(geometry=box(rmin=(-inf, -1, -inf), rmax=(inf, 1.5, inf)), medium=oxq, name="oxide"),
    td.Structure(geometry=box(rmin=(-4.5, 0, -inf), rmax=(4.5, 0.09, inf)), medium=siq, name="slab"),
    td.Structure(geometry=box(rmin=(-0.25, 0, -inf), rmax=(0.25, 0.22, inf)), medium=siq, name="rib"),
    td.Structure(geometry=box(rmin=(-4.5, 0.09, -inf), rmax=(-3.5, 0.6, inf)), medium=al, name="contact_p"),
    td.Structure(geometry=box(rmin=(3.5, 0.09, -inf), rmax=(4.5, 0.6, inf)), medium=al, name="contact_n"),
]
~~~

Step 3, the bias: the sweep sits on the N contact, so positive values are a reverse bias. Each contact is the whole surface of its metal structure:

~~~python
V = [0.0, 0.5, 1.0, 2.0]          # on the N contact: positive = reverse bias (depletion)
bcs = [
    td.HeatChargeBoundarySpec(placement=td.StructureBoundary(structure="contact_p"),
                              condition=td.VoltageBC(source=td.DCVoltageSource(voltage=0.0))),
    td.HeatChargeBoundarySpec(placement=td.StructureBoundary(structure="contact_n"),
                              condition=td.VoltageBC(source=td.DCVoltageSource(voltage=V))),
]
~~~

Step 4, the simulation with a fine junction mesh and the default tolerances (`rel_tol` 1e-10, never looser):

~~~python
charge_sim = td.HeatChargeSimulation(
    center=(0, 0.2, 0), size=(9.4, 2.0, 0), medium=air_q, structures=structures, boundary_spec=bcs,
    monitors=[td.SteadyFreeCarrierMonitor(center=(0, 0.11, 0), size=(inf, inf, 0), name="carriers", unstructured=True),
              td.SteadyCapacitanceMonitor(center=(0, 0.11, 0), size=(inf, inf, 0), name="cap", unstructured=True)],
    analysis_spec=td.IsothermalSteadyChargeDCAnalysis(temperature=300, tolerance_settings=td.ChargeToleranceSpec()),
    grid_spec=td.DistanceUnstructuredGrid(dl_interface=0.005, dl_bulk=0.1, distance_interface=0.02,
        distance_bulk=0.5, relative_min_dl=0, non_refined_structures=["oxide"],
        mesh_refinements=[td.GridRefinementRegion(center=(0, 0.11, 0), size=(0.6, 0.22, 0),
                                                  dl_internal=0.003, transition_thickness=0.1)]))
~~~

Running it: a heat or charge `Job` has a mesh step and a solve step. To keep the mesh and reuse it, finish the setup, run the mesher on it, and pass its task id to this job as `parent_tasks` (`references/mesh.md`). A mesh is accepted only for the exact setup it was made for. The first estimate is then the solve step. Put the typical and the maximum cost of the solve step in the consent question (flexagent skill, Cloud Runs):

~~~python
from tidy3d.web.api.task_api import estimate_cost_info
job = web.Job(simulation=charge_sim, task_name="pn")    # steps: "mesh", "solve"
# job.estimate_cost()                     # mesh step only. Consent, then:
# job.step()                              # BILLED: the mesh step
# job.estimate_cost()                     # the log prints "typical" and "maximum"
# est = estimate_cost_info(job.task_ids["solve"], verbose=False)
# print(est.typical, est.maximum)         # both go in the consent question
# data = job.step()                       # BILLED: the solve step
# print(web.real_cost(job.task_ids["solve"]))
# conv = data.device_characteristics.dc_convergence     # check every bias before using any
# bad = [float(v) for v, ok in zip(conv.converged.v.values, conv.converged.values) if ok != 1]
# if bad:
#     raise RuntimeError(f"Not converged at {bad} V: fix the setup before using this sweep")
~~~

Use the sweep only when every bias converged. The capacitance at a bias is a central difference over its two neighbours, so one unconverged bias spoils the capacitance of both, and a small-signal solve at an unconverged bias linearizes around a wrong state. Fix the setup instead (the stall remedies and the convergence checks are in `references/api.md`, "Convergence"), or say that the result is not usable. Never loosen `rel_tol`.

Contacts are separate metal structures on heavily doped silicon, each with its `VoltageBC` on `StructureBoundary` of the metal. Never place a `VoltageBC` on every air/silicon interface: the two contacts then meet at the junction. Every metal in a charge run is a contact or carries `InsulatingBC`. A metal with no charge condition that touches a semiconductor is rejected, one that touches only insulators floats at zero charge, and one that touches a contact's metal joins that terminal.

### B2. Free-carrier optics and the per-bias perturbation

~~~python
nsm = td.NedeljkovicSorefMashanovich(ref_freq=f0)     # silicon, 1.3-14 um
si_fc = td.PerturbationMedium.from_unperturbed(
    medium=td.Medium(permittivity=3.48**2), name="Si",
    perturbation_spec=td.IndexPerturbation(delta_n=nsm.delta_n(), delta_k=nsm.delta_k(), freq=f0))
# optical structures: the rib and slab with si_fc, the oxide with a plain Medium. Pin the grid (A2).
sims = {}
for v in V:
    psim = optic_fc.perturbed_mediums_copy(
        electron_density=data["carriers"].electrons.sel(voltage=v),
        hole_density=data["carriers"].holes.sel(voltage=v))
    sims[f"v{v:g}"] = td.ModeSimulation.from_simulation(simulation=psim, plane=plane, freqs=[f0], mode_spec=spec)
batch = web.Batch(simulations=sims, folder_name="pn_optics")    # one estimate and one consent, all biases
# BILLED: batch.estimate_cost(), consent, then results = batch.run(path_dir="pn_optics")
# Disk: pn_optics/batch.hdf5 plus one pn_optics/<task_id>.hdf5 per key. Use results["v2"] in this session.
~~~

Local check: raising both densities from 1e17 to 1e18 cm^-3 lowered n_eff by 2.55e-3 (carriers added -> index lower). The free-carrier model uses absolute densities, so the 0 V loss already includes the loss from the doping.

Pass the selected dataset itself, as above. On unstructured data `.sel(voltage=v)` returns a dataset that keeps a length-1 `voltage` dimension, and `perturbed_mediums_copy` accepts it. To resample onto a regular grid for speed, pass `downsample_dl=` (um) to `perturbed_mediums_copy`, which resamples every field before applying it. To resample by hand, drop the bias on the unstructured dataset first: `data["carriers"].electrons.isel(voltage=i, drop=True).interp(x=..., y=..., z=0.0)` returns a `SpatialDataArray`. Interpolating after `.sel(voltage=v)` returns a plain DataArray that still carries `voltage`, and 2.13 rejects it: "'electron_density' must be a 'SpatialDataArray', 'TriangularGridDataset', or 'TetrahedralGridDataset', got 'DataArray'. It carries ['voltage'] beyond the spatial dimensions." `td.SpatialDataArray(resampled.squeeze("voltage", drop=True))` works.

## The ModeSimulation and EME route

`ModeSimulation` and `EMESimulation` have no `perturbed_mediums_copy`. Use their scene:

~~~python
ms = td.ModeSimulation.from_simulation(simulation=optic, plane=plane, freqs=[f0],
                                       mode_spec=td.ModeSpec(num_modes=1, precision="double"))
ms_hot = ms.updated_copy(structures=ms.scene.perturbed_mediums_copy(temperature=T).structures)
# mode_data = web.run(ms_hot, task_name="hot")       # default: cloud, BILLED: estimate and consent first
# mode_data = ms_hot.run_local()                     # only when the user asks for a local solve
# EME: eme_hot = eme.updated_copy(structures=eme.scene.perturbed_mediums_copy(temperature=T).structures)
~~~

Local check: this route gave the same delta n_eff as perturbing the `Simulation` first (A3).

## Chain C: optics -> charge (photodetectors)

Absorbed power density: p_abs = (1/2) omega eps0 sum_i eps''_ii |E_i|^2. Generation rate: g = p_abs / (photon energy). The client computes both. A `ModeStructureMonitor` in a `ModeSimulation` records the complex permittivity and which structure owns each grid point, and `ModeSimulationData.optical_generation` pairs them with the mode field. It evaluates each field component on its own grid, so the permittivity is never interpolated across a material interface, and it counts carriers only where the photon energy reaches the band gap of the owning structure's `charge` medium. Mode fields are normalized to 1 W, so `power_scale` is the guided power in watts.

The optical structures keep their `MultiPhysicsMedium`: the mode solver reads the `optical` part, and the generation reads the band gap from the `charge` part. Below, `ge_q` is the germanium charge model of `materials.md` and `si_q` the silicon one of B1:

~~~python
wvl, P_in = 1.55, 1e-3                                # um, and W in the guided mode
f0 = td.C_0 / wvl
si_pd = td.MultiPhysicsMedium(name="Si", optical=td.material_library["cSi"]["Palik_LowLoss"],
                              charge=si_q.updated_copy(electron_affinity=4.05))   # affinities: materials.md
ge_pd = td.MultiPhysicsMedium(name="Ge", optical=td.material_library["Ge"]["Nunley"], charge=ge_q)
ox_opt = td.Medium(permittivity=1.444**2)
box = td.Box.from_bounds
pd_structures = [
    td.Structure(geometry=box(rmin=(-0.5, 0, -inf), rmax=(0.5, 0.22, inf)), medium=si_pd, name="si"),
    td.Structure(geometry=box(rmin=(-0.4, 0.22, -inf), rmax=(0.4, 0.62, inf)), medium=ge_pd, name="ge"),
]
pd_optic = td.Simulation(
    size=(4, 3, 0), center=(0, 0.3, 0), run_time=1e-12, medium=ox_opt, structures=pd_structures,
    # a fine step along the propagation axis, as in the AvalanchePhotodiode notebook
    grid_spec=td.GridSpec.auto(min_steps_per_wvl=30, wavelength=wvl).updated_copy(grid_z=td.UniformGrid(dl=0.001)),
    boundary_spec=td.BoundarySpec.all_sides(td.Periodic()))
plane = td.Box(center=(0, 0.3, 0), size=(4, 3, 0))
ms = td.ModeSimulation.from_simulation(
    simulation=pd_optic, plane=plane, freqs=[f0], mode_spec=td.ModeSpec(num_modes=1),
    colocate=False, fields=["Ex", "Ey", "Ez"],          # both required by the structure monitor
    monitors=[td.ModeStructureMonitor(center=plane.center, size=plane.size, name="gen")])
# mode_data = web.run(ms, task_name="pd_optics")     # default: cloud, BILLED: estimate and consent first
# gen = mode_data.optical_generation("gen", mode_index=0, temperature=300.0, power_scale=P_in)
# P_abs_per_um = float(gen.absorbed_power_density.squeeze(drop=True).integrate(coord=["x", "y"]))  # W/um
# alpha = 4 * np.pi * float(mode_data.modes.n_complex.isel(f=0, mode_index=0).imag) / wvl          # 1/um
# print(P_abs_per_um, alpha * P_in)                  # power balance: the two must agree
# Append gen.distributed_generation (1/(cm^3 s)) to the R list of every SemiconductorMedium of the
# charge simulation, then run "dark" (without it) and "bright" (with it): I_ph = I_bright - I_dark (A/um in 2D)
~~~

Power-balance check: the integrated absorbed power must match the modal loss, alpha * P_in. The official AvalanchePhotodiode notebook (2.13) gets 7.603e-7 W against 7.589e-7 W from the modal attenuation over its 10 um absorber, 0.2 % apart, and stops when the two differ by more than 2 %. Run this check every time.

`gen.generation_rate` is zero wherever the photon energy is below the band gap of the owning structure, or the structure has no semiconductor `charge` medium: at 1550 nm in silicon, oxide and metal. A warning that no owning structure carries a `charge` medium means the semiconductors lost their `MultiPhysicsMedium`. `gen.thermalization_heat_rate` holds the rest of the absorbed power, for a heat run.

A single cross-section assumes no power decay along the device. The AvalanchePhotodiode notebook averages over the absorber length L with `power_scale = P_in * (1 - exp(-alpha L)) / (alpha L)`. For tapers and short absorbers use a 3D FDTD with a `FieldStructureMonitor` and `SimulationData.optical_generation(name, temperature=..., power_scale=...)`: FDTD fields are per watt of source power, so `power_scale` is the source power. A local mode solve (`run_local()`, only when the user asks) with a `ModeStructureMonitor` needs the optional `tidy3d-extras` package. Without it the client rejects the simulation.

The route by hand below computes the generation from the mode fields (for 2.12, see `references/limits.md`, "On 2.12"). Local check, Ge on Si at 1550 nm with the `Nunley` variant: 2.149e-4 W/um absorbed against alpha * P_in = 2.138e-4 W/um, 0.5 % apart:

~~~python
optic12 = td.Simulation(
    size=(4, 3, 0), center=(0, 0.3, 0), run_time=1e-12, medium=ox_opt,
    structures=[s.updated_copy(medium=s.medium.optical) for s in pd_structures],   # optical media only
    grid_spec=td.GridSpec.auto(min_steps_per_wvl=30, wavelength=wvl),
    boundary_spec=td.BoundarySpec.all_sides(td.Periodic()))
ms12 = td.ModeSimulation.from_simulation(simulation=optic12, plane=plane, freqs=[f0],
                                         mode_spec=td.ModeSpec(num_modes=1))
# mode_data = web.run(ms12, task_name="pd_optics")   # BILLED: estimate and consent first
# modes = mode_data.modes
# eps = ms12.epsilon(box=plane, coord_key="centers", freq=f0).squeeze(drop=True)   # no subpixel averaging
# E2 = sum(abs(getattr(modes, f"E{c}").isel(f=0, mode_index=0)) ** 2 for c in "xyz").squeeze(drop=True)
# E2 = E2.interp(x=eps.x, y=eps.y, kwargs={"fill_value": 0}) * P_in
# p_abs = np.pi * f0 * td.EPSILON_0 * eps.imag * E2                      # W/um^3, every region
# g = p_abs / (2 * np.pi * td.HBAR * f0 * td.Q_e)                         # 1/(um^3 s), td.HBAR in eV*s
# Zero g outside the absorbing semiconductor, then:
# rate = td.SpatialDataArray(g.expand_dims(z=[0.0]).transpose("x", "y", "z").values,
#                            coords=dict(x=g.x.values, y=g.y.values, z=[0.0]))
# gen = td.DistributedGeneration.from_rate_um3(gen_um3=rate)             # converts to 1/(cm^3 s)
~~~

## Accuracy notes

- Mode and EME solves run in the cloud by default: billed (estimate and consent first), with subpixel averaging. Local mode solves, only when the user asks, have no subpixel averaging unless `tidy3d-extras` is installed (`config.simulation.use_local_subpixel`). For small delta n_eff use `precision="double"`, a grid step that divides the layer boundaries, and compare differences on a pinned grid.
- Interpolating unstructured heat or charge data onto an optical grid is slow locally (minutes for a large plane). Keep the mode plane close to the waveguide.
- The heat or charge data must cover every perturbed structure. Use monitors with `size=(inf, inf, 0)` in the cross-section. Partial coverage only warns, and the uncovered part takes edge values.
- 2D heat or charge data used in a 3D optical simulation is treated as constant along the normal axis. The heat or charge plane must be the optical cross-section, normal to propagation.
- `IndexPerturbation(..., freq=f0)` is valid near f0 only. Use `PerturbationPoleResidue` for broadband work.
