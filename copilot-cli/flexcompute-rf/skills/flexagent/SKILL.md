---
name: flexagent
description: Build, modify, review, and troubleshoot Flex RF models, ports, materials, grids, monitors, mode analyses, and parameter sweeps using flexcompute-rf. Use for RF or microwave simulation setup and result interpretation, including SDK migration.
---

# Flex RF

**Read this whole file before you act.** If the host truncated it, read the missing lines before continuing.

Read the user's code and identify the requested output before changing a model. Preserve existing choices unless the task requires changing them. For a narrow edit, read only its component guide; use a workflow guide when assembling or executing a model.

## Shared constraints

- Examples target `flexcompute-rf` and are tested with `0.2.0.dev1`. Use `import flexcompute.rf.tidy3d as rf` and `import flexcompute.rf.web as web`. Verify exports and signatures when using a different SDK version.
- Lengths are micrometers, frequencies Hz, conductivity S/um, and time seconds. Keep one explicit conversion convention, usually `mm = 1000`.
- The solver uses `exp(-i*omega*t)`. Check phase and impedance conventions before comparing complex results with EE data; see [results](references/results-validation.md).
- Ask about unresolved frequency band, measurement intent, port basis/reference, overlap priority or mesh/boundary/monitor tradeoffs when they materially affect the model or answer. Preserve choices already established by the user. Establish geometry, material validity, ports, mesh, and boundaries before remote execution.
- Model construction and local plots do not authorize cloud actions. Execute billed jobs only within the user's approved scope and budget; honor existing authorization when it covers that execution. Port-mode web solves also incur cost.

## Read by task

| Task | Read |
| --- | --- |
| New model conventions, object ownership | [Conventions](references/modeling-conventions.md) |
| Stackup, primitives, import/export | [Geometry](references/geometry.md) |
| Lossless/lossy models, material library | [Mediums](references/mediums.md) |
| Port selection, reference conductors, impedance | [Ports](references/ports.md), then only the relevant family linked there |
| Output selection and recording | [Monitors](references/monitors.md) |
| Global grid, layer/local refinement, snapping | [Mesh](references/mesh.md) |
| Open, enclosed, periodic, symmetric domain | [Boundaries](references/boundaries.md) |
| Passive circuit loads | [Lumped elements](references/lumped-elements.md) |
| Assemble a 3D port model | [TCM](references/workflows/terminal-component-modeler.md) |
| Standalone modes or port preflight | [Mode analysis](references/workflows/mode-analysis.md) |
| Upload, estimate, run, recover, download | [Web lifecycle](references/workflows/web-lifecycle.md) |
| Parameterize and run multiple models | [Parameter sweep](references/workflows/parameter-sweep.md) |
| S-matrix, antenna metrics, convergence | [Results](references/results-validation.md) |
| Existing `tidy3d.rf` code | [Migration](references/migration.md) |

Resolve related guide names through this table. Load additional components only when a decision crosses their boundary. References describe engineering choices; retrieve full API catalogs and long examples on demand.

## Resolve API uncertainty

Use the `flexcompute-rf` documentation MCP tools `search_flexcompute_docs` and `fetch_flexcompute_doc` with `package="flex-rf"`. Hosts may add prefixes to the tool names. Batch related queries and fetch only identified pages needed for the task. Pass a matching documentation version when known; an omitted version is the service default, not necessarily the installed SDK. If that version is not indexed, use available official docs with installed-package checks and state the version mismatch; avoid repeating the same empty lookup. For legacy Tidy3D queries use `package="tidy3d"`.

The user's code and installed SDK are the source of truth. Next consult official docs and package introspection, then this skill, then model memory. Match documentation versions where available; docs do not create an export absent from the installed package. If documentation is unavailable, use verified local guidance and package introspection; identify unresolved assumptions rather than inventing APIs. Optimization guidance is deferred pending a validated Notebook.
