# Beta Mesher

The mesher selected with `use_beta_mesher=True` and `use_geometry_AI=False`. The docs call it the Surface Mesher and the Volume Mesher; GeometryAI uses the same Volume Mesher. Read those pages for the controls.

## Surface Mesh

- **Refinements need groupings in the CAD.** Surface refinements act on face groups, so the CAD must carry face or body groupings for every region that needs its own spacing. Without them, only the individual face IDs remain.
- **Edge growth rate.** The mesher grows anisotropic rows of thin triangles from the face edges, and these rows can dominate the surface node count. If the surface mesh is much larger than expected, raise `surface_edge_growth_rate` (global only) to reduce them.

## Volume Mesh

**Octree spacing first.** Outside the prism layers, the volume mesher fills the domain with an octree whose cell sizes are the base spacing (`octree_spacing`) times powers of two; it defaults to one project length unit. Choose the base spacing yourself, so that the series contains the sizes the refinements need. Then set every uniform-refinement spacing, and the surface spacings next to it, to a size from that series, so surface and volume cells meet at matching sizes. A spacing off the series is cast to the next finer level, with only a warning.
