# Electro-optic (Pockels) modulators

## The idea in brief

In some crystals without a center of symmetry, an electric field changes the refractive index in proportion to the field: the **Pockels effect**. It is extremely fast, adds no loss, and gives a pure phase change. Lithium niobate (LN) is the classic material. A thin film of LN on oxide (thin-film lithium niobate, TFLN) confines light tightly, so the electrodes can sit close to the waveguide and the voltage drops several times compared with bulk LN. Barium titanate (BTO) has a much larger coefficient. Organic materials in silicon slots (SOH) give the smallest voltage-length products.

## Engineering detail

- Delta n about -(1/2) n_e^3 r33 E_z (field along the crystal z axis). Example: E = 1e5 V/m in LN (n_e = 2.14, r33 = 30.9 pm/V) gives about 1.5e-5. This is why Pockels modulators are millimeters long.
- V_pi * L = lambda g / (n_e^3 r33 Gamma) for a phase modulator with electrode gap g and electro-optic overlap Gamma. A push-pull MZM halves it. Derived: g = 5 um, Gamma = 0.5 gives about 5.1 V*cm (phase modulator), 2.6 V*cm (push-pull).
- The field in LN is not V/g: LN has a high RF permittivity (eps_33 about 28, eps_11 about 44), so most of the voltage drops across the low-permittivity cladding. Gamma must come from a field solve.
- Traveling-wave design: match the RF phase index to the optical group index (TFLN optical n_g about 2.20), match the impedance to 50 ohm (V_pi penalty factor 1 / [2 Z_0 / (Z_0 + 50)]), and note that RF loss (metal loss grows like sqrt(f)) limits the bandwidth.

Typical (Zhu 2021, Rahim 2021):

| Platform | V_pi * L | Loss | Bandwidth |
|---|---|---|---|
| TFLN MZM (Wang 2018) | 2.2-2.8 V*cm | 0.3 dB/cm | 45-100 GHz (20-5 mm) |
| TFLN, typical | 2.1-2.5 V*cm (1.8 with a 3.5 um gap) | below 0.5 dB/cm | |
| Bulk LN | 10-20 V*cm | | |
| BTO | below 0.5 V*cm typical (best 0.2) | above 40 dB/cm typical | |
| SOH (organic in Si slot) | about 0.03 V*cm best | | often about 25 GHz |

Derived alpha * V_pi * L: TFLN about 0.7 dB*V, against 20-60 dB*V for silicon depletion modulators.

Design rules: in X-cut TFLN with in-plane electrodes use TE light polarized along the crystal z axis (r33). A smaller gap lowers V_pi but adds metal and microwave loss. Longer devices lower V_pi and lower the bandwidth. DC bias drifts in TFLN: use a feedback bias electrode or a thermo-optic bias.

## Tidy3D chain (no template)

The Pockels and DC Kerr effects are built in: a charge run gives the static field, and an `ElectroOpticPerturbation` on the optical medium turns it into an index change.

1. Charge run of the electrode cross-section for the static field. The electro-optic film is a `ChargeInsulatorMedium` whose permittivity is an `AnisotropicPermittivity` (principal values in crystal axes plus the crystal `rotation`), with the RF values of `materials.md`. Add a `SteadyElectricFieldMonitor` (and a potential monitor: a charge run needs at least one charge monitor other than the field monitor, such as a carrier, potential, capacitance or current monitor). A charge run needs at least one semiconductor. A film on a silicon handle has one: include the handle with its own contact, as below. A cross-section with no semiconductor at all cannot use this route: use the RF route or the analytic estimate below, and do not add a semiconductor the device does not have. Electrodes that touch only insulators are then gates: they need a `work_function`, and every semiconductor an `electron_affinity` (`references/limits.md`, "Not supported"). Keep the default direct linear solver for a strongly anisotropic film (`references/api.md`, "Media"), and check `dc_convergence` at every bias.
2. Optical medium: a `PerturbationAnisotropicMedium` (or a `PerturbationMedium` for an isotropic film) with `electro_optic_spec=ElectroOpticPerturbation(...)`. `from_trigonal_3m` covers LN, `from_tetragonal_4mm` BTO and poled polymers, and `pockels` and `kerr` take full tensors (um/V and um^2/V^2). The crystal `rotation` uses the convention of `AnisotropicPermittivity`: crystal axis i points along R e_i in simulation axes.
3. Per bias, `perturbed_mediums_copy(electric_field=data["E"].E.sel(voltage=v))` on the optical simulation (unwrapped `.optical` media, pinned grid) turns the film into a `CustomAnisotropicMedium`. Mode solve every bias in one batch, then dn_eff/dV and V_pi * L = lambda / (2 dn_eff/dV), halved for push-pull.

~~~python
import numpy as np
import tidy3d as td
from tidy3d import web
inf, wvl = td.inf, 1.55
f0 = td.C_0 / wvl
# X-cut LN, light along z: crystal x along y (film normal), crystal y along z, crystal z along x
rot = td.RotationAroundAxis(axis=(1, 1, 1), angle=2 * np.pi / 3)
eo = td.ElectroOpticPerturbation.from_trigonal_3m(             # um/V (1 pm/V = 1e-6 um/V)
    r13=9.6e-6, r22=6.8e-6, r33=30.9e-6, r51=32.6e-6, freq=f0, rotation=rot)
ln = td.MultiPhysicsMedium(
    name="LN",
    optical=td.PerturbationAnisotropicMedium(                    # simulation axes: n_e along x
        xx=td.Medium(permittivity=2.138**2), yy=td.Medium(permittivity=2.211**2),
        zz=td.Medium(permittivity=2.211**2), electro_optic_spec=eo),
    charge=td.ChargeInsulatorMedium(permittivity=td.AnisotropicPermittivity(
        xx=44.0, yy=44.0, zz=27.9, rotation=rot)))                # clamped RF values, crystal axes
ox = td.MultiPhysicsMedium(name="SiO2", optical=td.Medium(permittivity=1.444**2),
                           charge=td.ChargeInsulatorMedium(permittivity=3.9))
au = td.MultiPhysicsMedium(name="Au", charge=td.ChargeConductorMedium(conductivity=41, work_function=5.1))  # S/um, eV
# a charge run needs a semiconductor: the silicon handle, with its own contact
si = td.MultiPhysicsMedium(name="Si", charge=td.material_library["cSi"].variants["Si_MultiPhysics"]
    .medium.charge.updated_copy(N_d=[td.ConstantDoping(concentration=1e15)], electron_affinity=4.05))
box = td.Box.from_bounds
structures = [
    td.Structure(geometry=box(rmin=(-inf, -2, -inf), rmax=(inf, 3, inf)), medium=ox, name="oxide"),
    td.Structure(geometry=box(rmin=(-inf, -3, -inf), rmax=(inf, -2, inf)), medium=si, name="handle"),
    td.Structure(geometry=box(rmin=(-inf, -3.2, -inf), rmax=(inf, -3, inf)), medium=au, name="back"),
    td.Structure(geometry=box(rmin=(-inf, 0, -inf), rmax=(inf, 0.3, inf)), medium=ln, name="ln_slab"),
    td.Structure(geometry=box(rmin=(-0.6, 0.3, -inf), rmax=(0.6, 0.6, inf)), medium=ln, name="ln_rib"),
    td.Structure(geometry=box(rmin=(2.5, 0.3, -inf), rmax=(8, 0.9, inf)), medium=au, name="signal"),
    td.Structure(geometry=box(rmin=(-8, 0.3, -inf), rmax=(-2.5, 0.9, inf)), medium=au, name="ground"),
]
V = [0.0, 1.0]
bcs = [td.HeatChargeBoundarySpec(placement=td.StructureBoundary(structure=name), condition=cond)
       for name, cond in [("signal", td.VoltageBC(source=td.DCVoltageSource(voltage=V))),
                          ("ground", td.VoltageBC(source=td.GroundVoltage())),
                          ("back", td.VoltageBC(source=td.GroundVoltage()))]]
field_sim = td.HeatChargeSimulation(
    center=(0, -0.55, 0), size=(20, 5.1, 0), medium=ox, structures=structures, boundary_spec=bcs,
    monitors=[td.SteadyElectricFieldMonitor(center=(0, 0, 0), size=(inf, inf, 0), name="E", unstructured=True),
              td.SteadyPotentialMonitor(center=(0, 0, 0), size=(inf, inf, 0), name="psi", unstructured=True)],
    analysis_spec=td.IsothermalSteadyChargeDCAnalysis(temperature=300, tolerance_settings=td.ChargeToleranceSpec()),
    grid_spec=td.DistanceUnstructuredGrid(dl_interface=0.02, dl_bulk=0.3, distance_interface=0.1,
                                          distance_bulk=1.0, relative_min_dl=0))
# data = web.run(field_sim, task_name="ln_field")    # BILLED: mesh, estimate, consent (coupling.md, B1)
# check data.device_characteristics.dc_convergence at both biases first
optic = td.Simulation(
    size=(6, 3, 0), center=(0, 0.3, 0), run_time=1e-12, medium=ox.optical,
    structures=[s.updated_copy(medium=s.medium.optical) for s in structures if s.name in ("ln_slab", "ln_rib")],
    grid_spec=td.GridSpec.auto(min_steps_per_wvl=30, wavelength=wvl),
    boundary_spec=td.BoundarySpec(x=td.Boundary.pml(), y=td.Boundary.pml(), z=td.Boundary.periodic()))
# pin optic's grid as in coupling.md (A2), then one mode simulation per bias:
# sims = {f"v{v:g}": td.ModeSimulation.from_simulation(
#             simulation=optic.perturbed_mediums_copy(electric_field=data["E"].E.sel(voltage=v)),
#             plane=td.Box(center=(0, 0.3, 0), size=(6, 3, 0)), freqs=[f0],
#             mode_spec=td.ModeSpec(num_modes=2,     # TE first: the mode that sees r33
#                 sort_spec=td.ModeSortSpec(filter_key="TE_fraction", filter_reference=0.5)))
#         for v in V}
# dn_eff/dV of mode 0 from the two biases, V_pi*L = wvl / (2 * dn_eff/dV), halved for push-pull
~~~

Built with the 2.13 client: with 1 V/um along x in this film, `perturbed_mediums_copy` lowered the xx permittivity by 6.46e-4, the value of delta n_e = -(1/2) n_e^3 r33 E.

Measured on 2.13.0 with the direct solver: both biases converged, the field comes back inside the LN and the oxide, and dn_eff/dV = 1.69e-5 per volt, so V_pi * L = 4.6 V*cm for this phase modulator with a 5 um gap (the formula above with Gamma = 0.5 gives 5.1 V*cm). Mode 0 is the TE mode there (TE fraction 0.997). The TM mode, which sees the smaller r13, gave 13.7 V*cm, and in a thicker film it can come first by effective index: filter for TE as above. The charge run billed 0.05 FC and the two mode solves about 0.008 FC. At 0 V the film already holds a static field, about 0.1 V/um in the slab next to an electrode: the work-function difference between the gold electrodes and the grounded silicon sets it. It cancels in dn_eff/dV taken between two biases, but not in an index change read at a single bias. Add a third bias to check that delta n_eff is linear in V. Give an air cladding its own `ChargeInsulatorMedium(permittivity=1)`, so the field solve uses the permittivity you mean there. The optical simulation leaves out the electrodes: add them with a lossy metal to read the metal loss.

Only the diagonal of the impermeability change in simulation axes is applied, which is first-order exact for modes polarized and propagating along simulation axes (`ElectroOpticPerturbation` docstring). The change is evaluated at `freq` and applied at all frequencies.

The charge run gives the field of a static bias in the permittivity you supply. For traveling-wave design (RF phase index, impedance, RF loss) use the RF route of the official TFLNTidy3d and SiliconOrganicHybrid notebooks (for 2.12, see `references/limits.md`, "On 2.12"): an RF mode solve of the electrode cross-section (RF permittivities, lossy metal, voltage path integral) gives the field per volt, delta n_e(x, y) = -(1/2) n_e^3 r33 E_z(x, y) per volt goes into a `CustomAnisotropicMedium`, and optical mode solves give dn_eff/dV. Its RF classes come from the separate Flexcompute RF package (`flexcompute-rf`, imported as `flexcompute.rf.tidy3d`), which is not installed with tidy3d and may need an RF license. Without either route, use the analytic V_pi * L formula with an overlap from a static field model, and say that the field is approximate.

## Pitfalls

- Using E = V/g in the LN, or the optical permittivity for the field solve (LN optical eps about 4.6-4.9, RF eps about 28-44).
- Wrong tensor element or crystal orientation: r33 acts only for field and polarization along z.
- Mixing phase-modulator and push-pull MZM V_pi.
- Matching the RF index to the optical phase index instead of the group index.
- BTO's dominant coefficient is off-diagonal (r42). It reaches the applied diagonal only through the crystal rotation, so orient the crystal in `ElectroOpticPerturbation` as grown. In the RF route, a diagonal `CustomAnisotropicMedium` only approximates it.

## Sanity checks

- TFLN push-pull MZM V_pi * L about 1.8-3 V*cm, a single phase arm twice that (the example above: 4.6 V*cm for one arm). A plain TFLN MZM at 0.3 V*cm needs an explanation (resonator, slow light, other material).
- delta n_eff linear in V.

## Validation targets

TFLNTidy3d: V_pi*L push-pull 3.25 V*cm, optical n_eff 1.85, n_g 2.20. SiliconOrganicHybrid: V_pi*L push-pull 0.49 V*cm.

Sources: Zhu 2021 (Adv. Opt. Photonics 13(2), 242), Wang 2018 (Nature 562, 101), Rahim 2021, Michaelson 1977 (J. Appl. Phys. 48, 4729, metal work functions), TFLNTidy3d and SiliconOrganicHybrid notebooks.
