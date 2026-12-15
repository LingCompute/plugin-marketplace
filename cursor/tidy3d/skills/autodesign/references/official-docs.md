# Official Tidy3D sources and known gaps

Use current official Tidy3D documentation and the installed API as the source
of truth for product behavior. Prefer the version matching the project runtime.

## Official sources

- [Tidy3D documentation](https://docs.flexcompute.com/projects/tidy3d/en/latest/)
  for installation, concepts, examples, and versioned API navigation.
- [Configuration guide](https://docs.flexcompute.com/projects/tidy3d/en/latest/configuration/index.html)
  for API-key setup and supported configuration behavior.
- [Submitting simulations](https://docs.flexcompute.com/projects/tidy3d/en/latest/api/submit_simulations.html)
  for cloud execution, monitoring, loading, and cost APIs.
- [`tidy3d.Simulation`](https://docs.flexcompute.com/projects/tidy3d/en/latest/api/_autosummary/tidy3d.Simulation.html)
  for the current simulation, plotting, and GDS-export surface.
- [Heat](https://docs.flexcompute.com/projects/tidy3d/en/latest/api/heat/simulation.html)
  and [charge](https://docs.flexcompute.com/projects/tidy3d/en/latest/api/charge/simulation.html)
  for `HeatChargeSimulation`, doping, boundary conditions, monitors, and the
  perturbation media that couple temperature or carriers to the optical index.
- [Mode solver](https://docs.flexcompute.com/projects/tidy3d/en/latest/api/mode/simulation.html)
  and [EME](https://docs.flexcompute.com/projects/tidy3d/en/latest/api/eme/simulation.html)
  for `ModeSimulation` and `EMESimulation`.
- [KLayout integration](https://docs.flexcompute.com/projects/tidy3d/en/stable/api/plugins/klayout.html)
  for the supported Tidy3D/KLayout integration and its prerequisites.
- [Tidy3D API index](https://docs.flexcompute.com/projects/tidy3d/en/latest/api/index.html)
  for geometry, materials, sources, monitors, output data, mode solving, and
  other product APIs.

Before changing project-specific code, verify unfamiliar constructors,
parameters, result access, and plotting calls against those sources. Do not
copy their teaching into this skill.

## Gaps owned by this skill

The official product documentation does not define this skill's autonomous
workflow. The skill therefore owns only these additional contracts:

- the interactive-to-autonomous setup and consent sequence;
- the resolved `program.md` format and protected-design fingerprint;
- conservative pre-submission accounting across primary, exploration, failed,
  interrupted, and retry jobs;
- serialized state transactions and identity-bound result logging;
- the conservative static project-code profile checked before pre-consent
  imports, including known direct and aliased effectful API references;
- collision and run-identity handling for local `output/` state;
- the evaluation contract: a fixed number of cloud jobs per evaluation, made of
  the first-stage simulations and, for an active device, the follow-up
  simulations built from their results; heat and charge jobs estimated and
  recorded step by step (mesh, then solve);
- top-view minimum-width and minimum-spacing checks per fabricated medium and
  plane, and none for a cross-section design;
- the literal, approval-time binding between `program.md` and the executable
  DRC rules, including a manual bend-radius construction assumption that the
  polygon DRC does not enforce;
- keep/discard recovery and experiment-journal semantics.

The bundled DRC is not a replacement for a foundry PDK or process-specific 3D
verification, and it does not check doping layouts. The budget ledger limits
job count, not FlexCredit cost. If
either gap matters to the requested design, stop instead of extending the
skill's claims.

The static source profile is not a Python sandbox and does not make a runtime
safe for confidential data. A provisioned runtime must independently control
available credentials, secrets, network access, and capabilities; the skill
must not probe or broaden them.
