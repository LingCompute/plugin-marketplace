# Project Start

## Starting Asset

| Start from | Entry point | Accepted files | Stages that run later |
|---|---|---|---|
| Geometry | `Project.from_geometry` | B-rep CAD (for example STEP, IGES, Parasolid, ACIS, CATIA, ESP `.csm`/`.egads`) or discrete files (STL, UGRID, CGNS) | surface mesh, volume mesh, case |
| Surface mesh | `Project.from_surface_mesh` | UGRID, CGNS, STL | volume mesh, case |
| Volume mesh | `Project.from_volume_mesh` | UGRID, CGNS | case |
| Existing project | `Project.from_cloud` | none | from the chosen resource onward |
| User script or notebook | read it and identify its intent | none | as the script defines |

- **Set `length_unit`** to the unit the coordinates were written in; it defaults to meters.
- **Reuse existing resources instead of uploading again.** Load the project with `Project.from_cloud`. When a resource matching the inputs already exists in the project, the client reports it and generates no new one. To continue from an existing solution, fork the case with `fork_from` in `run_case`.
- **Reconstruct before changing.** Load the existing case's parameters (`case.params`) and compare them with the user's code before editing.

## Mesher

Skip this section for a volume-mesh start. Read the meshing pages of the docs.

| Mesher | How it is selected | Use it for |
|---|---|---|
| Beta mesher (Surface Mesher + Volume Mesher) | `use_beta_mesher=True`, `use_geometry_AI=False` | Clean, watertight CAD, especially aerospace geometries where the mesh must conform to sharp feature edges |
| GeometryAI | `use_geometry_AI=True` | Dirty or non-watertight CAD; STL, UGRID, or CGNS uploaded as geometry; more than one geometry file; moving or mirroring bodies |
| Legacy | `use_beta_mesher=False` | Quasi-3D with translational periodic conditions (the only mesher that builds the quasi-3D disk automatically with conformal sides), or when the user asks for it, for example to use edge refinements, which only the legacy mesher supports. It is being deprecated |

>*Note*: `use_geometry_AI=True` automatically switches the beta mesher on. The only unallowed combination is `use_beta_mesher=False` + `use_geometry_AI=True`.

**Pass both flags on every stage call**, `draft_only` validation included: `generate_surface_mesh`, `generate_volume_mesh` and `run_case` each take `use_beta_mesher` and `use_geometry_AI`, and on a geometry project a call without them falls back to the legacy mesher.

The beta mesher and GeometryAI can also mesh quasi-3D, but need a user-defined (imported) farfield.

- **The CAD importer is fixed at upload.** `cad_importer_version="v2"` does not work with the beta mesher without GeometryAI; the default `"v1"` works with every mesher. Decide it before calling `Project.from_geometry`.
- **Do not switch meshers on your own.** If meshing fails, report the failure and propose a change; a different mesher is a new decision for the user.

## Upload

- **Compression:** the Python client accepts compressed mesh files, including an STL used as geometry: `.zst`, `.gz`, or `.bz2`, keeping both extensions (for example `vehicle.stl.zst`). It rejects compressed CAD files.
- **UGRID:** keep the `.mapbc` file with the same base name in the same directory. Without it the client only warns, and the boundary names are lost.
- **STL:** to keep parts separately addressable, name them with `solid <name>` blocks in an ASCII STL, or upload each part of a binary STL as its own file, since binary STL has no standard part names.
