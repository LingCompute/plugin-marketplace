# Build Workflow

> **Scope.** Use this workflow when the user wants to create a new Flow360 case or change an existing one. Not for diagnosing a failed run or analyzing results.

Build in stages with the user's feedback at each gate; do not hand over a long script for the user to debug.

## Step 1: Triage

- **Quick Modify:** the request changes one known setting or a small, clear set of values in an existing setup, with nothing added or removed. Read the current setup in full (the user's code, or the parameters of the cloud case when it was set up in the WebUI), verify the API for the setting, make the edit, and say what it changes physically. If cloud resources were already produced from this setup, the change needs a new run.
- **Full Build:** anything else, including a new case, new geometry, new physics, or an ambiguous request. Continue with the next step. If unsure, ask one question and stop.

## Step 2: Define the Case

Before writing setup code, **YOU MUST** agree with the user the following inputs (each subpoint is required):

- **Goal** 
  - the quantity of interest,
  - the stopping point (setup only, surface mesh, volume mesh or solution).
- **Domain** 
  - external flow, internal flow, or both (for example a nacelle with its intake duct),
  - free air, a wind tunnel or a domain provided with the CAD,
  - 3D, or quasi-3D for a 2D problem (ask only when non trivial - for example airfoil simulation).
- **Flow** 
  - the operating condition (freestream velocity, thermal state, angle of attack and sideslip),
  - steady or unsteady, 
  - RANS or scale-resolving (DES),
  - assume a gas unless the request points to a liquid.
- **Rotating parts** if the problem includes rotors, propellers, fans, or wheels, ask how to model them:
  - when the geometry/mesh includes the rotating part's geometry: a rotating zone, either steady (MRF) or time-accurate (choice between sliding interface and MRF);
  - when there is no geometry provided for the rotating part (for example for rotors): an actuator disk or blade element (BET) model;
  - for axisymmetric (or mostly axisymmetric) geometry (like tires), a rotating wall velocity, with no zone.

The following quantities can be proposed according to your expertise unless the user specifies differently:

- **Other physics:** add further models only when the user asks for them or the goal requires them; judge this from the Python API reference (volume models, solver configuration, outputs, and user-defined dynamics). Do not ask about them otherwise.
- **Reference quantities:** the reference area, moment length, and moment center, when the goal includes force or moment coefficients. Coefficients are only comparable with the user's data if these match.
- **Outputs:** choose outputs that serve the goal, such as forces and moments on the walls of interest and surface fields, and add any the user asks for. Do not ask about them; list them in the summary.

Mark assumptions, and ask for missing values that change the result.

## Step 3: Start the Project

Choose the starting asset with the user, and the mesher unless the start is a volume mesh, then upload the files or load the existing project, following `project-start.md`.

## Step 4: Entities and Boundary Conditions

Group and select the entities, establish each entity's physical role, assign each boundary its condition, and decide which walls are included in the force and moment totals, following `entities.md`.

## Step 5: Operating Condition, Models, Time Stepping, and Mesh Spacings

These settings constrain each other, so propose them to the user as one set, derived from the case definition.

- **Thermal state:** it defaults to sea level; set it for the user's altitude or conditions.
- **Models:** one model for each piece of physics in the case definition, from the Python API reference.
- **Time stepping:** steady or unsteady, as agreed in the case definition; set its limits as described under Run Control.
- **Mesh:** follow `beta-mesher.md` or `geometryai.md`, matching the mesher toggles.

### Run Control

- Set the step limits for the case rather than keeping the defaults: enough steps for a steady run to converge in the quantities of interest, and, for an unsteady run, enough pseudo steps for each physical step to converge.
- An unsteady run also needs a total physical time set from the physics: a number of revolutions for rotating parts, or a number of convective time units (reference length over freestream velocity), or local ones based on the length and velocity of the feature that drives the unsteadiness.
- Stopping criteria on a force, surface integral, or probe output stop the run on a monitored quantity instead. All must be met at once, and the window counts output rows (one per 10 pseudo steps when steady, one per physical step when unsteady), not iterations.

## Step 6: Validate, Submit, and Check

1. Construct the parameters locally first; construction errors are cheaper than server validation.
2. Validate on the server with `draft_only=True`.
3. Propose one submission, with the consent summary, that runs as far as the user approves: up to the case, or at least up to the volume mesh. A case request runs the missing mesh stages in the same call. Do not wait on the jobs; the agent or the computer may stop before they finish. The project ID and the stages submitted are in the working file, so any later session can reload the project and see what has finished.
4. When stages have finished, check each one in order before trusting the next. A completed status shows that the job ran, not that the mesh matches the intent. If a mesh fails its check, the stages after it are not valid; report this, and do not analyze their results unless the user accepts the limitation.
   - **The agent checks, without downloading the mesh:** every expected boundary is present by name (`boundary_names`), node and element counts from `stats` are near the expected size (a count far off usually means a sizing or unit error), and the meshing log (`flow360 logs`) has no errors or unexpected warnings.
   - **Deeper checks need the mesh files:** surface features match the intent (openings open, gaps closed, thin features kept), boundary-layer growth, and refinement transitions. Ask the user once for permission to download meshes for analysis; that permission covers later downloads in the session. Without it, ask the user to check these in the WebUI, including the Surface or Volume Mesh Diagnostics.
5. A setup request ends with validated code and a proposed submission.

## Step 7: Summarize

- **Built:** starting asset, units, entity grouping and roles, mesher and octree base spacing, operating point, models, and outputs.
- **Open assumptions.**
- **Next step:** validating, submitting, or checking the finished stages.
