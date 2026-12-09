# Entities and Boundary Conditions

## Boundary Names

- **B-rep CAD:** names come from the CAD face metadata, such as the face name or attributes like `groupName`, `faceName`, or `boundaryName`. Flow360 also provides `faceId` (for example `body00002_face00004`) and `groupByBodyId`.
- **STL:** there is no CAD metadata; `faceId` is the solid name in the file.
- **UGRID:** boundary names come from the `.mapbc` file uploaded with the mesh.
- **Surface or volume mesh starts:** boundary names are read from the mesh file; list them with the mesh's `boundary_names` (and `zone_names` for a volume mesh). Geometry grouping does not apply.
- **Names are fixed at upload.** From a STEP file, only the per-face names survive; product and assembly names are discarded. Keep each name on one body of one file, adding a suffix where a name repeats, and fix anonymous or garbled names before uploading, since they cannot be fixed afterwards.
- **Face IDs change with every upload** and differ between CAD importer versions, so a `faceId` mapping from one upload addresses nothing in another.

## Grouping and Selecting Entities

For a geometry start:

1. List the available groupings with the geometry's `show_available_groupings`.
2. Choose the face and edge grouping tags yourself: the grouping that needs the fewest settings while still giving every boundary condition, refinement, and force group its own entity. Raise it with the user only when no grouping can do that, for example a single binary STL when the wheels must rotate.
3. Group inside a draft: open `fl.create_draft` on the geometry with those tags, take the surfaces and edges from the draft, and build and submit the setup inside it. Grouping outside a draft (`group_faces_by_tag` and similar) is being deprecated.

## Role Evidence

Names and bounding boxes are clues about how the file was exported, not evidence of physical role. Before assigning, excluding, deleting, or force-integrating an ambiguous entity:

1. Establish the expected setup from authoritative evidence: case documents, official CAD, boundary files, setup notes, or reference solver inputs.
2. Distinguish geometry surfaces, boundary patches, force groups, and monitor or sample surfaces, even when their names overlap.
3. When evidence is missing, inspect the resolved geometry: location, orientation, neighbors, connectivity, openings, and flow exposure.
4. Record each entity's physical role, boundary condition, force membership, evidence, and confidence.
5. If the ambiguity could change the boundary conditions, the forces, or the modeled domain, stop and ask before submitting.

## Boundary Conditions

Assign each boundary its condition from the Surface Models page of the Python API reference. Decide separately which walls are included in the force and moment totals.
