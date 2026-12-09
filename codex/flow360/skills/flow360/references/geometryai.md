# GeometryAI

The mesher selected with `use_beta_mesher=True` and `use_geometry_AI=True`. 

GeometryAI works in a few steps:  
1. Classifies the input geometry into "exterior", "interior" and "baffle" faces. Relevant parameters for this step: `min_passage_size`, `remove_hidden_geometry`,  `baffle_face_treatment`, `preserve_thin_geometry`. Relevant to this step, but rarely modified against default: `baffle_thicken_<inward/outward>`. 
2. Rebuilds the delivered geometry into a clean, watertight surface. Relevant parameters for this step: `geometry_accuracy`, `sealing_size`.
3. Meshes the watertight surface. Relevant parameters for this step: `surface_max_edge_length`, `curvature_resolution_angle`. Relevant to this step, but rarely modified against default: `surface_edge_growth_rate`, `target_surface_node_count`, `resolve_face_boundaries`, `surface_max_adaptation_iterations`, `surface_max_aspect_ratio`.


After the surface mesh is complete, the same Volume Mesher as the beta mesher is used. Read the GeometryAI and Volume Mesher pages of the docs for the controls.

## Input

- **CAD importer.** For GeometryAI, recommended is `cad_importer_version="v2"`.
- **Mixed deliveries.** When CAD and surface meshes are uploaded together, the face grouping is forced to `faceId`, so each CAD face is its own group; look up its name under the naming tag.

## Local refinements

**There are two kinds of refinement.** If a setting decides which geometry survives or how faithfully it is represented (Classification and Geometry Reconstruction step), it belongs in a `GeometryRefinement`; if it decides how finely the surviving geometry is meshed (Surface Mesh step), it belongs in a `SurfaceRefinement`. A `GeometryRefinement` controls `geometry_accuracy` and `preserve_thin_geometry` locally, on selected surfaces or inside a box; select surfaces when possible, and use a box otherwise.

## Classification and Geometry Reconstruction

- **Starting sizes.** Derive `geometry_accuracy` from the smallest feature that must survive. Use around `1/3 * feature size` for the feature to be retained when `preserve_thin_geometry=False`, `0.8 * feature size` otherwise.  For choosing global `min_passage_size`, see **Choose the global `min_passage_size`**; there is no universal starting set, so state the chosen values in the summary.
- **Turn on `remove_hidden_geometry` in almost every case** (it is off by default). Gaps narrower than `min_passage_size` are then treated as closed, and geometry inside the cavities they enclose is removed; the reconstruction closes the holes left behind. `min_passage_size` only acts through this removal.
- **Choose the global `min_passage_size`** as small as possible while regions that must stay dry (shut lines, missing faces, leaks) stay closed and the intended openings stay open, with at most a few dozen local overrides. The size of a gap is the edge of the largest cube that fits through it. Override the global value locally for the exceptions:
  - an opening wider than the global value whose inside must stay dry, including any hole into a cavity outside the domain: about 1.5 times the gap;
  - an opening narrower than the global value whose inside must be wetted (an intake, a duct, a vent): about half the gap.

  Ask whether an opening is there by design. A box override must cover the whole opening; any part left out is classified at the global value. On a half model, mirror every override box that is off the symmetry plane.
- **Deletion has side effects.** Deleting hidden faces leaves open edges on the kept faces next to them, and the reconstruction closes them with whatever surface fits. Check the result wherever a large region was deleted, not only at the gap.
- **Thin walls and sharp edges.** A wall thinner than `3 * geometry_accuracy` can be lost. `preserve_thin_geometry` keeps thin walls and helps resolve sharp edges better but adds meshing time, so set it locally by default, in a `GeometryRefinement` with a local `geometry_accuracy` of about 0.8 times the thickness, when losing the feature would open the body, change the external flow, or open a region that must stay dry. Set it globally only when the whole model has many thin surfaces.
- **Trailing edges.** A blunt trailing edge is resolved with a `GeometryRefinement` on its patch, or with a box that covers the whole edge and is aligned with it. A sharp trailing edge cannot yet be expected to stay fully sharp; accept a compromise, since the remaining bluntness does not affect the solution.
- **Narrow gaps between thick walls** (tread grooves, slots, fin spacing) are closed when they are narrower than `min_passage_size`. To keep one, set the local `min_passage_size` and `geometry_accuracy` to about half the gap, without `preserve_thin_geometry`. When the gap is too small for both, record it as at risk.
- **Baffles** (sheets with fluid on both sides): thicken those that matter to the flow and remove internal clutter, with a local `baffle_face_treatment` where they differ from the global choice. It acts only on faces GeometryAI detects as baffles.
- **Dimensions come from evidence.** Take gap, opening, and wall sizes from the CAD, the user, or your own measurement where a tool allows it (a measuring tool, bounding-box distances, or screenshots with a known scale). Do not guess a size; if one that drives a setting is unknown, ask.
- **Reading the GAI Deviation Distance** (Surface Mesh Diagnostics): the distance from each mesh node to the uploaded CAD, so it shows where, and by how much, the rebuilt surface moved away from it. Where the deviation is large on a feature that matters to the flow, add a local `GeometryRefinement` on those faces rather than a finer global `geometry_accuracy`.

## Surface Mesh

- **Starting sizes.** Derive the `surface_max_edge_length` and `curvature_resolution_angle` from the body size and how finely curvature needs to be resolved (depending on how important accurate pressure gradients are: around 8 degrees is typical for a wing, 12 degrees for a car's bonnet, and 18 degrees for irrelevant parts of the geometry). There is no universal starting set, so state the chosen values in the summary.
- **Leave `target_surface_node_count` unset** at first. Set it only when the user gives a fixed mesh budget, or when the surface mesh comes out much larger than intended: the mesher then rescales all its sizes to reach the count, so the curvature resolution angle may no longer be followed.
- **Coarsen the domain walls.** Wind-tunnel walls, the walls of a user-defined enclosure, and a symmetry plane left at body resolution can take a large share of the nodes; give them a coarse `SurfaceRefinement` (about a fifth of the body length) and a coarser curvature angle than the body. On a half-body wind tunnel, do not refine the side wall that the trim deletes (`ff.left` for positive y, `ff.right` for negative y).

## Domain

- **Free flow uses `AutomatedFarfield`.** Use a `WindTunnelFarfield` only when the ground or the walls are part of the physics.
- **Set `domain_type` explicitly** on every farfield: full body, or a half body only for a delivery that is one half of a body symmetric about y = 0.
- **Wind tunnel.** The flow runs from the inlet at lower x to the outlet at higher x, so the body must face −x; a tunnel built backwards meshes without error. `width` is the full width, centred on y = 0, and `height` is measured from the floor, not an absolute z. Size it by clearance from the body, with L the body length: about 5 L upstream, 15 L downstream, 5 L to each side wall, and 4 L above.
- **A user-defined farfield needs a seed point** (`SeedpointVolume`) clearly inside the fluid. Without it, the fluid region can be taken as outside the enclosure and the body deleted: the mesh completes, but it is empty. Any gap in the enclosure must be narrower than `min_passage_size`, or the inside is treated as connected to the outside. The volume mesher grows boundary layers on the enclosure walls by default; use `PassiveSpacing` on walls that should not have them.

## Volume Mesh

- **Octree spacing first.** Outside the prism layers, the volume mesher fills the domain with an octree whose cell sizes are the base spacing (`octree_spacing`) times powers of two; it defaults to one project length unit. Choose the base spacing yourself, so that the series contains the sizes the refinements need. Then set every uniform-refinement spacing, and the surface spacings next to it, to a size from that series, so surface and volume cells meet at matching sizes. A spacing off the series is cast to the next finer level, with only a warning.
- **Uniform refinements also refine the surface** that lies inside them.
- **Rotating zones may cut through surfaces.** GeometryAI remeshes where a rotating zone's interface crosses a wall, so no gap between the rotor and the body is needed; list the crossing surfaces among the zone's enclosed entities.
