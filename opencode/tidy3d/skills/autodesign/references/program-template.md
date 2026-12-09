# Autonomous Design Program

Fill in every bracketed REPLACE placeholder below and review the whole file
before budget approval. After approval, this file is immutable for the run.

In the run contract, each value stays alone inside its backticks; write any
note after the closing backtick, as in `` `4` (1 charge solve + 3 mode solves) ``.
Check the contract with `scripts/orchestrate.py check-program`.

## Run contract

- Run id: `[REPLACE: unique run id]`
- Device: `[REPLACE: device and intended function]`
- Primary metric: `[REPLACE: one finite higher-is-better scalar]`
- Experiment count: `[REPLACE: positive integer]`
- Exploration evaluations per experiment: `[REPLACE: non-negative integer, including retries]`
- Cloud jobs per evaluation: `[REPLACE: positive integer: the simulations create_simulation() returns plus any follow-up simulations]`
- Total cloud-job maximum: `[REPLACE: experiments * (1 + exploration evaluations) * cloud jobs per evaluation]`
- FlexCredit cap per job: `[REPLACE: positive number chosen after the dry estimate of the baseline job, checked against each job's typical estimate]`
- DRC rules: `[REPLACE: the literal DRC_RULES list of design.py, or none]`
- Manual minimum bend radius (um): `[REPLACE: positive number matching MANUAL_MIN_BEND_RADIUS_UM, or none]`
- Metric direction: `higher-is-better`

## Frozen setup

Describe the approved material platform, wavelength or frequency coverage,
footprint, symmetry, static structures, sources or boundary conditions,
monitors, the simulation types of each stage, the evaluation function, and the
simulation-domain assumptions:

`[REPLACE: concise frozen setup]`

Every primary, retry, and exploration evaluation reserves the cloud jobs per
evaluation above. Each DRC rule names a medium (a key of `DRC_MEDIA` in
`design.py`), the top-view plane `z_um`, a GDS layer and datatype, and the
minimum width and spacing; budget approval compares the rules with the literal
`DRC_RULES` in `design.py` without importing project code. A bend radius is a
frozen construction and preview assumption only; the bundled polygon DRC does
not prove curvature.

Only the bodies of `create_simulation()` and
`create_exploration_simulations()` may change after budget approval. Imports,
module constants, static objects, helper functions, function signatures,
`create_followup_simulations()`, and `evaluate()` remain frozen. Keep the whole
file deterministic and side-effect free under the harness's restricted import
and call profile. All cloud execution goes through `simulate.py`.

A charge simulation keeps `ChargeToleranceSpec.rel_tol` at 1e-10 or tighter,
and the frozen setup above states its tolerances. `check.py` refuses a looser
charge simulation and, when the design has a follow-up stage, a looser charge
tolerance among the design module's top-level values. `simulate.py` refuses a
looser follow-up before it is submitted. `simulate.py` passes a
charge result, first stage or follow-up, to `create_followup_simulations()` or
`evaluate()` only when `device_characteristics.dc_convergence` reports every
bias converged. A missing record counts as unknown. Otherwise the evaluation
fails with a `ChargeConvergenceError` that names the task and the biases, and a
first-stage failure submits none of its follow-up jobs. The error is saved
with the results in `output/sim_data/reservation-<id>.json`, an exploration
candidate's row in `output/exploration.tsv` reads
`error: ChargeConvergenceError`, and a primary run ends in a crash. An
unconverged bias is never retried and never fixed by a looser `rel_tol`: the
harness refuses `--retry` after a `ChargeConvergenceError`.

## Offline acceptance

Before approving the budget:

1. Initialize the named run with `orchestrate.py init`.
2. Pass `check.py 0` (Tidy3D's pre-upload validation, the DRC rules, and the
   preview). A check that ran before `init` is kept.
3. Show the dry estimate of the baseline job (`simulate.py --kind estimate`:
   draft tasks only, nothing starts, no budget is used). The FlexCredit cap
   per job above was chosen from it.
4. Inspect `output/preview.png`: topology, connectivity, symmetry, sources,
   monitors, domain bounds, boundary clearance, and any manual bend-radius
   construction assumption. Present this baseline preview to the user before
   requesting budget confirmation.
5. Confirm that one evaluation runs exactly the stated cloud jobs and that its
   metric is one finite higher-is-better number.
6. For a charge setup, show the user that it converges at every bias with the
   frozen tolerances, from the `dc_convergence` of a saved first-stage result
   of the same setup. Without one, state that experiment 1 is its first
   convergence check and that a baseline that fails it stops the run.
7. Ask one yes/no question that states the exact total cloud-job maximum and
   the cap on each job's estimate (with charge jobs, also that actual charges
   can exceed it); no FlexCredit total, because only the baseline has an
   estimate. A clear yes to that question is the confirmation.
8. Record approval with `orchestrate.py approve-budget`, run as its own
   command; its run id, experiment count, exploration allowance, cloud jobs per
   evaluation, and total must match this contract exactly.

Do not call `simulate.py` for a cloud job before all eight items pass.

## Experiment loop

Experiment 1 evaluates the approved baseline without a topology edit. For each
later experiment:

1. Read `output/results.tsv` and `output/journal.md`.
2. State one topology hypothesis grounded in prior results and authoritative
   product or literature sources.
3. If useful, define a bounded dictionary in
   `create_exploration_simulations()`, pass `check.py <experiment>`, and run
   the candidates once through `simulate.py --kind exploration` with the
   `--candidates` count that `check.py` printed. `check.py` runs the factory
   offline and checks every candidate before any reservation; the reservation
   then covers exactly those candidates, each with the cloud jobs of one
   evaluation. The command ends after it has scored every candidate: read
   their rows in `output/exploration.tsv` first.
4. Put the chosen primary design in `create_simulation()` and clear unneeded
   exploration candidates.
5. Pass `check.py <experiment>` again and inspect `output/preview.png` for the
   chosen primary design.
6. Run exactly one primary submission through `simulate.py --kind primary`,
   or, when the primary design is exactly an explored candidate, promote it
   with `--promote <candidate>` (its saved result, no new cloud job). The
   harness refuses a paid primary of a design that a candidate already ran
   and scored.
7. On a transient primary failure, use at most one `--retry`; it consumes one
   exploration evaluation. Other failures are logged without another
   submission.
8. Log the hypothesis and lesson through `orchestrate.py log` and read the
   keep/discard verdict before continuing. Then copy the `progress:` line
   that `log` printed into your message to the user, word for word, and render
   `dashboard.qmd` again by its absolute path when the editor's
   `render_report` tool exists. Logging accepts only the latest
   primary or retry attempt when its run, experiment, reservation, and design
   fingerprint match the current files. If logging is interrupted, rerun the
   exact same command so the persisted outcome can rebuild its derived files;
   changed hypothesis or lesson text is rejected.

No notebook, helper, or project file may invoke a cloud execution API. Local
factory, scope, or DRC failures after a reservation remain consumed.

## Stop conditions

Stop immediately for program or protected-contract drift, failed DRC or
preview, exhausted budget, corrupt or foreign run state, invalid metric,
unsupported scope, repeated non-transient failure, a new dependency or
credential requirement, destructive reset, or another user decision.

Do not edit or reapprove ledger state to continue. A larger job budget requires
a newly resolved program, a new run id, and a new explicit total-budget
confirmation.

## Completion

After every approved experiment is logged, mark the run complete and report:

- best metric and experiment;
- a fresh offline `check.py <best-experiment>` preview image of the restored
  winner;
- used primary, exploration, retry, and total cloud jobs;
- FlexCredits billed in total;
- best strategy and evidence from the journal;
- crashes, discarded ideas, and unresolved limits.
