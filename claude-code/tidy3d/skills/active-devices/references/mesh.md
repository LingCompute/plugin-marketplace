# Mesh: build it, show it, reuse it

A heat or charge solve runs on an **unstructured mesh**: triangles in a 2D setup, tetrahedra in 3D. The setup's `grid_spec` describes the mesh, and the cloud builds it.

A **mesher run** (`td.VolumeMesher`) builds only the mesh and sends it back. It is a billed cloud task (task type `VOLUME_MESH`), and its estimate is the final cost. A 2D PN rib cross-section (tidy3d 2.12, 2026-10-29): estimate 0.025 FC, about 20 s in the cloud, 17,226 triangles and 8,738 nodes, a 0.9 MB file.

The mesher's task id lets the solve reuse the mesh: pass it as `parent_tasks`, and the solve skips its own mesh step.

## What the mesh must resolve

- Junctions, depletion edges, heterointerfaces and gate oxides need nm cells. The bulk matters much less. Measured on a heterojunction doped 1e19 cm^-3: a 20 nm mesh diverged at 0 V, while 5 nm everywhere or 2 nm at the interface converged at the default settings. An unresolved band offset can also put a spurious accumulation layer at the interface.
- Refine an interface with `GridRefinementLine` (2D) or a thin `GridRefinementRegion`, and set `relative_min_dl=0`, or the smallest cell is clamped to `relative_min_dl * max(size)`.
- In a 2D setup keep every refinement no finer than about `dl_interface`/25. The 2D charge mesh is extruded into a slab whose thickness follows `dl_interface`, and a refinement 50 times finer than `dl_interface` produced about 2200 degenerate cells (measured).
- Gate oxides and other device-specific regions: the device files give measured mesh sizes (for a SISCAP gate, `devices/carrier-modulators.md`).

## When to offer the mesh run

Offer it, with its estimate, at these three moments. Run it only after the user's explicit yes or their own run policy (flexagent skill, Cloud Runs rules).

1. **The user asks what a heat or charge solve will cost.** The solve cannot be estimated before a mesh exists: until then, `Job.estimate_cost()` covers only the mesh step. Offer the mesh run, then estimate the solve with `parent_tasks` (below).
2. **The user wants to see or check the mesh**, for example whether the junction, the gate oxide or the heater edge is resolved.
3. **A heat or charge setup is finished**: built, checked and shown. Offer the mesh as the last setup step, before the first solve.

Do not offer it again while a mesh that fits the setup exists ("Does the mesh still fit?").

## Build, estimate, run

~~~python
from pathlib import Path
import tidy3d as td
from tidy3d import web

setup_path = Path("pn_rib.py")                 # the setup's source file: .py, .json or .hdf5
sim = charge_sim                               # the HeatChargeSimulation it defines
mesh_path = setup_path.with_name(f"{setup_path.stem}.mesh.hdf5")

# One monitor over the whole domain: a plane for a 2D setup, the volume for a 3D one.
mesher = td.VolumeMesher(
    simulation=sim,
    monitors=[td.VolumeMeshMonitor(center=sim.center, size=sim.size, name="mesh")],
)
job = web.Job(simulation=mesher, task_name=f"{setup_path.stem} mesh")
job.estimate_cost()                            # free: show the number and ask (0.0: see flexagent, "A cost of 0")
~~~

After the user's yes:

~~~python
mesh_data = job.run(path=str(mesh_path))      # BILLED
mesh_data.attrs["task_id"] = job.task_id       # the solve reuses the mesh through this id
mesh_data.to_file(str(mesh_path))              # save it again, with the id
print(web.real_cost(job.task_id))              # 0.0 means "not recorded yet", not "free". Ask again later
~~~

A 3D mesh can be much larger: the file holds every tetrahedron of the domain.

## Where the mesh goes

`<setup name>.mesh.hdf5`, next to the setup's source file: `pn_rib.py` or `pn_rib.json` gives `pn_rib.mesh.hdf5`. The file holds the mesh, the setup it was made for (`mesh_data.simulation`), and the mesher task id (`mesh_data.attrs["task_id"]`). Keep this name: editor tools look for the mesh by it. When one source file defines several heat or charge setups, its mesh file fits only the setup it was made for.

## Show and report it

~~~python
mesh_data = td.VolumeMesherData.from_file(str(mesh_path))
mesh = mesh_data["mesh"].mesh                  # TriangularGridDataset (2D) or TetrahedralGridDataset (3D)
print(mesh.cells.shape[0], "cells,", mesh.points.shape[0], "nodes")
mesh_data.plot_mesh("mesh", structures_fill=False)          # 2D. For 3D give a plane, e.g. z=0
~~~

When the editor's setup viewer is available (editor-integration skill), show the mesh there as soon as the mesher run returns, without being asked: open the setup, then call `viewer_cross_section` with `mesh=true` on its cut (a 2D device's cut is its design plane). The Section toolbar's Mesh button becomes available once the mesh file exists. A person turns it on, and this call turns it on for you. Read the cell and node counts in the answer's mesh-card note, capture the cut, and check the regions that need a fine mesh: junctions and depletion edges, gate oxides, heater edges.

## Does the mesh still fit?

A solve reuses a mesh (`parent_tasks`) only for the exact setup it was made for. After the upload, the tidy3d client compares the solve's simulation file with the one stored in the mesher task and refuses a `parent_tasks` solve on any difference ("Simulation stored in parent task 'VolumeMesher' does not match the current simulation"), and the cloud compares them again before it solves. In a test with tidy3d 2.12.0, new bias values, a new heater power, a removed monitor and a new solver setting (`max_iters`) were each refused, and the unchanged setup was accepted. So finish the whole setup first, including bias or power values, monitors, sources and solver settings, and mesh it last. Some changes keep the mesh's shape (bias or power values, monitors, sources): the old mesh is then still right to look at, but the solve needs a new mesh run.

When the editor tools are listed, `validate_simulation` answers this question: a heat or charge setup's entry carries `mesh`, which is `current`, `outdated` with what `changed`, `none`, or `unavailable` with a `reason`. It is the same check as the setup viewer's Mesh button. Without the editor tools, use this Python check:

~~~python
def mesh_changes(sim, mesh_data):
    """The setup fields that differ from the mesh's setup. Empty: the client accepts the mesh as the solve's parent."""
    made_for = mesh_data.simulation
    return [name for name in type(sim).model_fields if getattr(sim, name) != getattr(made_for, name)]
~~~

When it does not fit, say what changed, and offer a new mesh run (its estimate first), or a solve without `parent_tasks` (the job then meshes first, and that mesh is not saved). Never pass the task id of a mesh that does not fit.

**After every change to a heat or charge setup that has a mesh file**, run this check (`validate_simulation`, or the Python check) before you end the turn. When the mesh no longer fits, tell the user in plain words: the mesh is out of date, what changed, and that a new mesher run (with its estimate) makes it current again. Do not wait to be asked. The setup viewer shows the same state: it greys its Mesh button while there is no mesh file, and marks it, and draws the old mesh grey, while the mesh is out of date.

## Reuse it in the solve

~~~python
job = web.Job(simulation=sim, task_name=setup_path.stem, parent_tasks=[mesh_data.attrs["task_id"]])
job.estimate_cost()                            # the solve step only (a charge solve: typical and maximum)
data = job.run(path=f"{setup_path.stem}.hdf5") # BILLED, after consent
~~~

With `parent_tasks`, `job.task_ids["mesh"]` is the mesher's task id and only the solve step runs. Without it, the job runs its own mesh step first, and that mesh is not saved.
