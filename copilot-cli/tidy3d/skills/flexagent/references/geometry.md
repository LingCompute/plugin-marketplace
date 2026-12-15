# Geometry

## Construction

Compose shapes from simple primitives. Never compute a curved outline by hand with trigonometry.

| Shape | Construction |
|---|---|
| Box-like core, slab, substrate | `td.Box` or `td.Box.from_bounds` |
| Pillar, via, disk | `td.Cylinder` |
| Ring | two concentric `td.Cylinder` with `td.ClipOperation("difference", ...)`, or gdstk arcs |
| Taper, S-bend, arc bend, routed waveguide | `gdstk.RobustPath` with `.segment()` / `.arc()`, then `td.PolySlab.from_gds(...)` or `td.PolySlab(vertices=polygon.points, ...)` |
| L, T, slot, rib, other booleans | `td.ClipOperation` on primitives, or `gdstk.boolean()` before extrusion |
| Polygon with arc edges | `td.PolySlab(vertices=..., bulges=...)`; verify installed support |
| N copies of one shape (grating teeth, photonic-crystal holes, metasurface cells) | `td.GeometryArray` or `geometry.array(offsets=..., transforms=...)` as one `Structure` |
| Simple straight-edged polygon | `td.PolySlab(vertices=..., slab_bounds=..., axis=2)`, vertices counterclockwise |

- `td.PolySlab` has no `center` argument. Its position comes from `vertices` and `slab_bounds`.
- Never write more than three copies of a repeated feature by hand. Use an array, a loop, or a comprehension.
- A curve needs at least 50 vertices: use a gdstk `tolerance` of 1e-3 µm or smaller, and check `len(polygon.points)` and the bounding box after `cell.get_polygons()`.
- Count repeated features from the construction data (`offsets`), not from `len(sim.structures)`: one `GeometryArray` holds all copies in one structure.
- Use `td.GeometryGroup` for a few different shapes with one medium, and `td.Transformed` to mirror or rotate.
- Sources and monitors do not follow moved geometry. Recompute their positions after a geometry change.
- Keep the mode source, mode monitors, polarization, target index, and frequency band consistent with each other.

```python
import gdstk
import numpy as np
import tidy3d as td

cell = gdstk.Cell("parts")
taper = gdstk.RobustPath((0, 0), width_in, tolerance=1e-3, layer=1)
taper.segment((taper_length, 0), width=width_out)
sbend = gdstk.RobustPath((0, 0), width, tolerance=1e-3, layer=2)
sbend.segment((length, offset), offset=lambda u: offset * (u - np.sin(2 * np.pi * u) / (2 * np.pi)))
bend = gdstk.RobustPath((0, 0), width, tolerance=1e-3, layer=3)
bend.arc(radius, 0, np.pi / 2)  # 90-degree bend
cell.add(taper, sbend, bend)
polygons = cell.get_polygons(layer=1)
core = td.Structure(geometry=td.PolySlab(vertices=polygons[0].points, axis=2, slab_bounds=(0, height)), medium=si)
```

## GDS and STL Import

- **GDS.** List the cells and layer/datatype pairs. Ask which cell and layers to use only when the choice is unclear, and ask for each layer's z-position, thickness, and material when they are not given. Import with `gdstk.read_gds(...)` and `td.PolySlab.from_gds(cell, gds_layer=L, gds_dtype=D, axis=2, slab_bounds=(z0, z0 + t))`, one `td.Structure` per layer and material.
- **STL.** Confirm the unit (scale to µm), orientation, and material. Verify the installed `td.TriangleMesh.from_stl(...)` signature, and apply scale and translation explicitly. From tidy3d 2.13, a mesh with near-zero-area triangles fails validation: pass `remove_degenerate_faces=True` to `from_stl` (or to the other `TriangleMesh.from_*` constructor that builds it). Tidy3D 2.12 and older remove those triangles by themselves, with a warning, and do not take this argument.
- Check the imported bounding boxes before building the simulation: a box that is orders of magnitude off is a unit error.
- Changing the import later (a layer, a thickness) means rebuilding the objects that depend on it. Say so.

## Reference Images and Papers

- Extract the parameters (dimensions, materials, wavelengths, sources, monitors), the number of distinct structures, repeated features and their count and pitch, and the layer stack.
- Never guess a value or unit you cannot read. Ask.
- After building, compare your cross-sections with the reference: outline, number of regions, angles (within 5°), proportions (within 10%), periodic count, and layer order. Fix a mismatch in the same turn. After three failed attempts, show the comparison and ask the user.
