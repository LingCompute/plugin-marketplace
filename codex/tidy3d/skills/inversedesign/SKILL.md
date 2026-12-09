---
name: inversedesign
description: "Tidy3D inverse design: topology/shape opt, differentiable FDTD, adjoint, autograd, invdes. Not conceptual questions."
---

# Tidy3D inverse design

**Read this whole file before you act.** Some hosts cut long files when they load them. If yours shows only part of this file, or says the output was truncated, read the missing lines before you continue.

**Results come from Tidy3D.** Every objective, transmission, or gradient you report comes from Tidy3D: its cloud FDTD runs, with the adjoint gradient computed in the cloud or locally (`local_gradient=True`). Never write your own solver (for example a scipy FDFD or a transfer-matrix model) to run the optimization in place of Tidy3D. A quick local model of your own is allowed only for a rough check, and you say next to each of its numbers that it is not a Tidy3D result. When the cloud is out of reach, stop and say so (section 6); do not switch to your own solver.

Do not run an autonomous multi-experiment campaign through this skill. Route that request to the `autodesign` skill when it is installed. Otherwise explain that the autonomous workflow is unavailable and continue only with an interactive inverse-design plan.

Activate this workflow only when the request combines a Tidy3D or photonic-device context with intent to plan, implement, run, or reproduce an inverse design. Answer conceptual questions without entering this workflow, and ask which workflow the user wants when the routing remains ambiguous.

Use this skill to turn a design goal or paper into a grounded, reviewable Tidy3D inverse-design workflow. Keep product facts and API details in the official Tidy3D documentation and maintained examples; keep only routing, sequencing, approval gates, and stop conditions here.

## 1. Ground the work in maintained sources

Before writing code:

1. Find the closest maintained optimization example in the [Tidy3D example library](https://www.flexcompute.com/tidy3d/examples/). Start from its API and structure, then adapt it to the user's objective and constraints instead of reconstructing the workflow from memory.
2. Read the current guide for the API used by the selected implementation: the [Inverse Design plugin guide](https://docs.flexcompute.com/projects/tidy3d/en/latest/api/plugins/invdes.html) for an invdes workflow, or the [Autograd guide](https://docs.flexcompute.com/projects/tidy3d/en/latest/api/plugins/autograd.html) for a standalone lower-level workflow.
3. Consult the other API guide when the requirements may justify departing from the example, or when the example presents both implementations.
4. Search the official [Tidy3D FAQ](https://www.flexcompute.com/tidy3d/learning-center/faq) for the relevant optimization type, fabrication constraints, adjoint job count, billing, and continuation behavior.

If the Tidy3D source code or example notebooks are available locally, treat them as evidence, not as files to edit unless the user explicitly requests a documentation or product change.

Flexcompute is the maintainer of this workflow. The Tidy3D documentation and source code remain authoritative for product behavior.

If the official sources disagree with a paper, old notebook, or this skill, follow the current official sources and explain the compatibility decision.

## 2. Establish the problem

Collect or extract:

- Device and physical objective.
- Material platform and dimensional model.
- Wavelengths, bandwidth, modes, ports, and source excitations.
- Design region, fixed geometry, and parameter bounds.
- Figure of merit and whether it is higher-is-better or lower-is-better.
- Fabrication constraints and required symmetry.
- Validation targets, including any paper-reported baseline.
- Desired optimization method, iteration limit, and cloud-credit tolerance.

Separate facts supplied by the user or paper from assumptions. Ask before proceeding when an unknown changes the simulation physics, optimization objective, fabrication meaning, or cloud budget.

## 3. Choose the supported API

Start with the API used by the closest maintained example. When one example presents multiple implementations, follow the implementation whose objective, parameterization, and constraint logic are closest to the requested problem.

Preserve an explicit user choice and the API already used by an existing project. If that choice conflicts with current supported behavior or documentation, explain the compatibility issue before changing APIs.

Use `tidy3d.plugins.invdes` when the selected implementation uses it, the existing project already uses it, or the user explicitly requests it. Confirm that the requested design region, transformations, penalties, metrics, and optimizer behavior remain supported. Do not introduce invdes merely because the problem could fit its pipeline.

Use the standalone `tidy3d.plugins.autograd` workflow when the selected implementation uses it, the user explicitly requests a functional optimization loop, the workflow extends existing Autograd code, or the requirements need a custom parameterization, objective, differentiated object, or optimizer behavior.

If no close example exists, select the currently supported API from the actual requirements and maintained documentation, and explain the rationale. Do not translate a supported invdes workflow to Autograd merely because lower-level code offers more control, or translate a standalone Autograd workflow to invdes merely because the high-level pipeline could express it.

State the chosen API, the example or requirements that selected it, and any compatibility decision before implementation. Do not declare invdes deprecated or imply a formal product decision about its future.

Use the official optimization-type guidance to choose topology, shape, level-set, or a staged combination.

## 4. Adapt the maintained example

For the closest official example by device, optimization type, objective, and dimensionality, record:

- What can be reused unchanged.
- What must change for the requested physics or paper.
- Which assumptions in the example do not apply.
- Which current APIs replace deprecated paper or notebook code.

Follow the selected implementation's API while adapting its setup, objective, constraints, gradient path, and optimizer behavior. If no close example exists, use the documented API selected from the actual requirements and report that documentation gap in the final deliverable summary.

## 5. Build and inspect offline first

Before any cloud submission:

1. Build the static simulation and design parameterization.
2. Validate parameter shapes, bounds, units, monitor names, mode indices, symmetry, and objective direction.
3. Plot the initial geometry and relevant cross-sections.
4. Inspect sources, monitors, structures, design-region placement, PML clearance, and fabrication transformations. Check by numbers that every input and output waveguide runs past its own domain face into the PML. For each port, list the cross-sections of each structure on a plane just past the face that the port leads to (`geometry.intersections_plane`), with their transverse bounds. Then find the port's own waveguide there: the same structure, at the transverse position of the port's mode source or monitor. A total count is not enough, because a cross-section from another part can make up for a missing port. A cross-section image and the bounds of a group of arms cannot show a single short arm either.
5. Preserve the documented dispersion and loss of physical materials instead of substituting a real permittivity unless the task explicitly calls for a justified approximation.
6. Verify that monitor directions follow the intended propagation and that every value used inside a differentiated objective remains on a path supported by the selected current API.
7. Give the objective simulation one field monitor on the device plane at the design wavelength, if the maintained example does not already have one. Each iteration's own forward result then holds the field that the progress dashboard shows. The monitor stays out of the objective. Add it here, before the cost estimate, because it is part of the task shape.
8. Keep the optimization call disabled while completing this inspection.

Do not describe a visual or geometric check as complete until its artifact has actually been inspected.

## 6. Obtain explicit cloud-budget approval

Estimates and runs reach the Tidy3D cloud and need network access. When your host says network access is restricted (Codex's default on a local install), request to run each such command outside the sandbox from the start; a first attempt inside the sandbox only fails. If Codex refuses that request (its approval policy rejects it), stop and tell the user: run `/permissions`, choose "Ask for approval", then say continue.

Use two separate approval stages. Before any action that creates or uploads a cloud task, including submissions made internally by a higher-level workflow:

1. Build offline every representative task shape that the workflow exposes before execution, including forward, baseline, batch, verification, and adjoint tasks when they can be materialized.
2. Explain that cost estimation uploads draft tasks but does not start simulations or consume FlexCredits.
3. Ask for explicit approval to upload only those draft tasks for cost estimation. Do not treat this as approval to run them.
4. After approval, use the current documented `Job.estimate_cost()` or `Batch.estimate_cost()` path for every materially different task shape that can be uploaded as a draft. Do not start the tasks.
5. State the planned optimization iterations and expected forward and adjoint submissions per iteration using the current Tidy3D documentation. Do not equate the number of objective terms with the number of adjoint submissions: derive submission groups from the documented unique-frequency or spatial-port grouping, and include any additional modeler runs.
6. Include baseline, gradient-sanity, finite-difference, retry, batch, and final-verification submissions in one maximum planned submission total.
7. When adjoint tasks cannot be materialized before differentiation, derive a conservative per-adjoint bound from the current documentation or source and the matching representative simulation. If the cost cannot be bounded, stop and explain the limitation instead of inventing an estimate.
8. Calculate a conservative maximum FlexCredit estimate from the per-task estimates, documented bounds, and maximum submission counts. State every assumption.
9. Wait for explicit approval of both the maximum submission total and maximum FlexCredit estimate before execution.

Consent to inspect or write code is not consent to upload tasks. Consent to upload draft tasks for estimation is not consent to run them. Local-only Tidy3D calculations documented in the Tidy3D docs (for example a local mode solve of a port) do not consume FlexCredits and do not require either approval. They never replace the cloud FDTD runs of the optimization, and your own solver is never one of them. During execution, track submitted work and estimated or billed FlexCredits against both approved maxima; stop and ask again before exceeding either one.

## 7. Execute in stages

After approval:

1. Run the smallest useful objective evaluation or optimization iteration.
2. Verify that the objective is finite and behaves in the expected direction. On the Autograd path, also verify that the gradient is finite, nonzero where expected, and shaped like the parameters.
3. When an independent finite-difference check is useful on the Autograd path, evaluate each approved perturbation side through the scalar objective, not through another value-and-gradient call; count those submissions in the approved maximum and compare the finite-difference result with the adjoint gradient.
4. Run the approved optimization while persisting enough state to resume safely. A resumable checkpoint must pair the current post-update parameters with the matching optimizer state and step. Store any pre-update evaluated parameters used for objective or monitor evidence separately.
5. Run the optimization **one iteration per process**, so the user sees progress while it runs. Each run loads the checkpoint, completes exactly one iteration, saves the new checkpoint, appends one row to a history file (iteration, objective, penalty terms, submissions used), saves that iteration's forward result as plain (untraced) data, saves that iteration's permittivity and |E|² maps as one PNG beside the history file, and exits. Use the selected API's documented way to continue from saved state; do not restart the optimizer from its initial parameters. After every completed iteration, before starting the next:
   - with the editor report tools, render the progress dashboard again. Write it before the first iteration and render it once then, following the sibling `editor-integration` report protocol ("Progress During a Long Run"). Its cell reads the history file and the saved map PNGs and shows the objective against the iteration, then a timeline over the iterations with each iteration's permittivity and |E|² maps side by side, as that protocol describes;
   - without them, save the same progress figure (objective chart and both maps) as a PNG beside the history file and give its path;
   - post one line in the conversation: iteration N of M, the objective, and the submissions and estimated or billed FlexCredits used so far against the approved maxima.
6. Compare progress against the baseline and inspect intermediate geometry when the parameterization changes materially.
7. Run an independent final verification with the approved sources, monitors, and resolution. Inspect enough geometry cross-sections, field maps, and spectra to evaluate the optimized device; do not reduce a freeform three-dimensional design to one unrepresentative plane.
8. Export fabrication geometry only when the documented export path matches the simulation and material layout.

Stop and return to offline diagnosis when the simulation diverges, the gradient is invalid, geometry violates the intended constraints, or the result cannot be reconciled with the validation target. Do not silently widen the cloud budget while debugging.

## Paper reproduction

For a paper or legacy notebook:

1. Extract the physical specification, optimization variables, objective, constraints, initialization, optimizer, and reported validation result.
2. Identify missing details and distinguish paper facts from reconstruction assumptions.
3. Map deprecated APIs to the current supported workflow selected from the closest maintained example and actual requirements.
4. Reproduce a static or baseline simulation before launching the optimization.
5. Compare the final result to the paper using the same metric definition and clearly state unavoidable differences.

## Deliverables

Provide:

- The selected API and closest maintained example.
- A runnable script or small, clearly named set of files.
- The offline geometry-inspection artifact.
- The approved total cloud budget and actual submitted work.
- Persisted optimization history or resume state when a run occurs.
- Final verification results, limitations, and documentation gaps encountered.

End every turn with one concrete next step: at an approval stop, exactly what the user should approve; after a run, the check you recommend next, such as a broadband or fabrication-tolerance verification.
