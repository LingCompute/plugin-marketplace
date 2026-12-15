---
name: autodesign
description: "Explicit autodesign only: autonomous multi-experiment Tidy3D loops. Never for setup, debug, analysis, or one-off optimization."
---

# Autonomous design

**Read this whole file before you act.** Some hosts cut long files when they load them. If yours shows only part of this file, or says the output was truncated, read the missing lines before you continue.

Start by saying that this is **Autonomous Design**. Explain that the workflow
is hands-off only after setup, program review, offline checks, and one explicit
total-budget confirmation. Installation or distribution does not authorize use:
continue only when the user asks for an autonomous-design run.
That request is the opt-in; never ask for a separate one.

**The budget question.** No cloud job starts, and `approve-budget` never runs,
before the user answers yes to one budget question (step 7). Ask it only after
the user has approved the program and seen the offline check and preview, and
make it the only question in its message: never ask it together with the
program. It names the run id, the total cloud jobs and the FlexCredit cap on
each job's estimate, for example "Approve up to 20 cloud jobs for run
splitter-001, with a 0.25 FlexCredit cap on each job's estimate?"; for a run
with charge jobs, add "Actual charges can exceed that cap." Every run has a
cap. Ask the user for it with the program, after you showed the free dry
estimate of the baseline job (step 4), so the cap is chosen from a known cost.

**Progress in the chat.** After every `orchestrate.py log`, copy the
`progress:` line that it printed, word for word, into your next message to the
user. Tool output does not count: many hosts hide it. Your own summary does not
replace the line. Run `log` as its own command, not chained with the next one.

Use this skill for passive and active devices whose design can be scored by a
fixed evaluation:

- one evaluation runs a fixed number of Tidy3D cloud jobs of any type: a first
  stage of one or more simulations and, for an active device, a follow-up stage
  built from the first stage's results;
- one higher-is-better scalar metric per evaluation; combine several goals into
  one number before approval;
- layout rules, when the design has a top view, as literal minimum-width and
  minimum-spacing rules per fabricated medium and plane; a cross-section design
  has none;
- any minimum bend radius can remain a literal construction assumption that
  the user can review in the design and preview, without claiming GDS-based
  curvature enforcement;
- project-specific setup that can remain frozen while the two simulation
  factory bodies change.

Stop and use another workflow when the design needs process-specific 3D DRC,
an evaluation whose number of cloud jobs is not fixed, more than two stages, a
non-scalar objective, adjoint gradient optimization, an unbounded search, or
machine-verifiable bend-radius compliance. These limits are deliberate.

**Sandboxed hosts.** Every harness command runs through `uv run`, which writes
to `~/.cache`, and the run steps reach the Tidy3D cloud. When your host says
network access is restricted (Codex's default on a local install), request to
run harness commands outside the sandbox from the start; a first attempt inside
the sandbox only fails. In Codex, give each such request a short `prefix_rule`
that ends with the script and, for `orchestrate.py`, its subcommand, for
example `["uv", "run", "--isolated", "--no-env-file", "--project", ".",
"python", "-B", "scripts/check.py"]` or the same prefix ending with
`"scripts/orchestrate.py", "log"`. The user can then stop being asked for that
kind of step, and later experiments run without the question. Give no
`prefix_rule` for `scripts/simulate.py` or `orchestrate.py approve-budget`: they
start or approve paid cloud work, so the user decides each one. If Codex
refuses that request, stop and tell the user: run `/permissions`, choose
"Ask for approval", then say continue. Wait for
each `simulate.py` command to end, in the same turn: never end your turn while
one still runs, and never start the next command before its results are
printed.

## Authoritative product guidance

Read [official-docs.md](references/official-docs.md) before writing or changing
Tidy3D setup code. Treat the current official Tidy3D documentation and the
installed API as authoritative for product behavior. Do not reconstruct API,
geometry, source, monitor, batch, or result-access teaching inside this skill.
The reference also records the narrow gaps owned by this harness.

Flexcompute's Tidy3D plugin maintainers own this workflow. Validation
means the resolved program, offline DRC and preview, budget ledger, mocked
source tests, and marketplace checks all pass without starting a cloud job.

## Runtime files

The self-contained harness consists of:

- `scripts/scaffold.py` — collision-safe local harness installation;
- `scripts/design.py` — project-specific seed and the only in-loop edit
  surface;
- `scripts/orchestrate.py` — run identity, frozen-contract hashing, locked
  budget reservations, recovery, and identity-bound experiment logging;
- `scripts/check.py` — all offline checks for one experiment in one command:
  Tidy3D's pre-upload validation, the charge `rel_tol`, DRC and preview of the
  primary design, and the same checks and a fingerprint for every exploration
  candidate;
- `scripts/drc.py` — offline minimum-width/spacing checks per DRC rule;
- `scripts/preview.py` — offline setup preview in the device plane;
- `scripts/simulate.py` — the only allowed Tidy3D cloud submission path; it
  runs the first stage, the follow-up stage, then `evaluate()`, and records each
  task's id and FlexCredit estimate in `output/cloud_jobs.json` before the task
  starts, and its billed FlexCredits after;
- `scripts/maps.py` — after each primary attempt, the experiment's setup and
  result maps in `output/maps/experiment-<n>.png`;
- `scripts/dashboard.py`, `scripts/dashboard_style.py` and
  [dashboard.qmd](references/dashboard.qmd) — the progress dashboard, built
  from saved run files only, with the shared Tidy3D dashboard building blocks;
- [program-template.md](references/program-template.md) — resolved runtime
  program template;
- `pyproject.toml` — isolated runtime dependencies;
- `LICENSE` — the harness license, which must stay with copied harness code.

The scaffold copies `design.py`, `program.md`, `dashboard.qmd`,
`pyproject.toml` and the license to the project root, and every other harness
script to the project's `scripts/` folder. The Python scripts create project
files and `output/` state only after the
documented apply command or run approval. `scaffold.py` provides a dry-run and
refuses collisions; it never overwrites an existing harness.

## Phase 1: interactive setup

### 1. Confirm the scope

Confirm the requested device fits every supported-scope condition above. If it
does not, explain the first violated condition and stop. Never weaken DRC or
metric requirements to force a request into this workflow.

### 2. Scaffold without overwriting

Resolve the installed skill root, then preview the copy:

    uv run --isolated --no-env-file --project <skill-root> \
      python <skill-root>/scripts/scaffold.py --destination <project-root>

Inspect the listed destination files. If any collision is reported, stop and
ask whether the user wants to resume the existing run or use a new directory.
Do not overwrite or delete existing files. With no collisions, apply the copy:

    uv run --isolated --no-env-file --project <skill-root> \
      python <skill-root>/scripts/scaffold.py \
      --destination <project-root> --apply

The copy includes the license. Do not fetch harness code from the network.
A project with `orchestrate.py` at its root and no `scripts/orchestrate.py` was
set up by an earlier version of this skill, and this version cannot resume its
run: tell the user, and suggest a new directory.

### 3. Verify local prerequisites

The copied `pyproject.toml` accepts any Tidy3D release from 2.12 on, so the
isolated environment installs the newest one, which the cloud may not serve
yet. When the project's own Python already has Tidy3D, as the `python` of a
provisioned runtime does, first pin that exact version in the copied file:
replace its Tidy3D requirement with `tidy3d==<that version>`. This keeps the
harness on the provisioned stack and needs no confirmation. Without such an
installation, keep the range.

From the project root, resolve the copied `pyproject.toml` and run import-only
checks for Tidy3D, NumPy, Matplotlib, KLayout, gdstk, and VTK (heat and charge
results on an unstructured mesh need VTK).

A provisioned runtime declares its dependencies and its authentication as
already set up. Do not install or upgrade Tidy3D, probe credentials, or call
`tidy3d.web.test()` in such a runtime. If the environment does not show that
it is ready, stop before cloud execution.

For an unmanaged local runtime, ask before contacting the service, then check
authentication with the official `tidy3d.web.test()` method. The authentication
check contacts the remote service but does not launch a simulation.

If dependencies are missing, propose a project-local `uv` command and wait for
confirmation before changing the environment. If authentication is missing,
point to the official configuration guide. Do not request, print, or store the
user's API key.

### 4. Resolve the project contract

Gather only information needed to resolve the program:

1. device, passive or active, and one higher-is-better primary metric;
2. material platform and fabricated media;
3. the simulations of each stage (type and count), footprint, symmetry,
   sources or boundary conditions, and monitors;
4. the DRC rules (medium, top-view plane, GDS layer, minimum width and
   spacing), or `none` for a design without a top view;
5. a manual minimum bend-radius construction assumption, or `none`;
6. experiment count;
7. exploration evaluations per experiment, including the retry allowance;
8. wavelength or frequency coverage, bias or power range, and other fixed
   constraints;
9. a FlexCredit cap per job, always a positive number, checked against each
   job's typical estimate (its maximum when Tidy3D gives no typical one).

Use the official docs instead of supplying defaults from this skill. Ask when
required values are missing or ambiguous.

Experiment 1's primary is always the approved baseline. Plan at least two
experiments when an exploration candidate should be able to become the
result: a later experiment can promote it.

Adapt `design.py` before approval. Replace the seed's project-specific
constants, static structures, sources, monitors, `evaluate()`, and both factory
bodies. Start the device from a template: if the `device-template-library`
skill is invocable, read its catalog and follow its copy rules; otherwise adapt
a close maintained example found with the docs tools, or build it from scratch.

- `create_simulation()` returns one Tidy3D simulation of any type the cloud
  runs, or a dictionary `{name: simulation}` of several (each is one cloud
  job). `create_exploration_simulations()` returns a dictionary of candidates,
  each in the same form and with the same number of simulations.
- For an active device, define `create_followup_simulations(results)`: it
  builds the second stage from the first stage's results and returns a
  dictionary of simulations of any type. With the first stage, it must make
  exactly the cloud jobs per evaluation of `program.md`, for every candidate:
  any other count fails that evaluation, so a partial sweep never competes with
  complete ones. Typical chains: a heat, charge or
  coupled heat-charge solve, then one optical mode or FDTD solve per bias or
  power with the index changed by the temperature or the carriers; or an
  optical solve, then a charge solve fed by its absorption. The factory is
  frozen with the protected setup, so read the design parameters it needs from
  the result's simulation. `check.py` cannot run it without real results; it
  checks only that the factory takes them as its one argument. Build its fixed
  parts (optical media, mode settings, a base simulation) at module level,
  where `check.py` builds them, and when a saved first-stage result exists,
  call the factory on it before approval.
- A charge result is used only when its DC solve converged at every bias.
  `simulate.py` reads `device_characteristics.dc_convergence` of every charge
  result before it reaches `create_followup_simulations()` or `evaluate()`. A
  missing record counts as unknown, never as converged. When a bias did not
  converge or the record is missing, the evaluation fails with a
  `ChargeConvergenceError` that names the simulation, its task id and the
  biases (with the setup fix, for an unconverged bias), and a first-stage
  failure submits none of its follow-up jobs
  (`references/program-template.md` says where the error is recorded).
  Heat-only results are not checked. An unconverged bias is not a transient
  failure: never retry it and never loosen `rel_tol`. The harness refuses
  `--retry` after a `ChargeConvergenceError`, because the same setup would fail
  again and be billed again.
- A charge setup keeps `ChargeToleranceSpec.rel_tol` at 1e-10 (the default) or
  tighter: `check.py` refuses a charge simulation, DC or small-signal, with a
  looser one and, when the design has a follow-up stage, a looser charge
  tolerance among the module-level values, so a loose follow-up is refused
  before approval. `simulate.py` refuses such a follow-up again before it is
  submitted. Other simulations are not checked. A looser `rel_tol` would rank
  designs on currents and capacitances the solver has not resolved. Define the
  charge analysis and its tolerances at module level, so they are frozen, and
  state them in `program.md`. Before approval, show the user that the setup
  converges at every bias, or say that experiment 1 is its first convergence
  check (`references/program-template.md`, offline acceptance). A baseline
  that fails it stops the run for a setup fix under a new program: a finer
  bias list or nm mesh cells at junctions and heterointerfaces, or a higher
  `max_pseudo_steps` for a bias whose residual was still decreasing at its
  last iteration. A simulation set to `linear_solver="iterative"` by choice
  can also return to the direct solver, the charge default on the accelerated
  solver from tidy3d 2.13. One that the direct solver rejected as too large
  stays on the iterative solver: tighten `ChargeToleranceSpec.linear_rel_tol`,
  raise its `max_iters` or `preconditioner_iterations`, or reduce the mesh.
- `evaluate(results)`, or `evaluate(results, followup_results)` when a
  follow-up stage exists, receives the results in the shape the factories
  returned. It must return a finite number or a mapping with a finite numeric
  `metric`; higher must always be better. Other numbers in the mapping (for
  example the parts of a combined figure of merit) are logged and shown on the
  dashboard.
- For an FDTD simulation, keep one planar `FieldMonitor` named `field_xy` on
  the device plane: the dashboard map draws the field from it, and `check.py`
  warns without it.
- Set the literal `DRC_RULES` and `MANUAL_MIN_BEND_RADIUS_UM` constants to
  exactly match `program.md`; approval rejects any mismatch. Each rule is a
  mapping with `medium` (a key of `DRC_MEDIA`, which maps names to the Tidy3D
  medium objects), `z_um` (the top-view plane), `layer`, `datatype`,
  `min_width_um` and `min_space_um`. Set `DRC_RULES = None` for a design
  without a top view; a cross-section simulation beside a planar one is skipped.

Keep `design.py` deterministic and side-effect free. It may import only the
Python future annotations module, `math`, NumPy, and Tidy3D. The harness
conservatively rejects known direct and aliased cloud, network, process,
file-opening, dynamic-import, persistence, and random API references before any
pre-consent import of project code. Do not hide such calls behind aliases or
helpers. This static profile is not a sandbox or a confidential-data boundary;
the provisioned environment must independently exclude secrets and unsupported
capabilities.

**Dry estimate.** Before you show the program, run `scripts/check.py 0` and
then this command, which needs network access but no budget:

    uv run --isolated --no-env-file --project . python -B scripts/simulate.py \
      --run-id <run-id> --kind estimate

It uploads the baseline's first-stage simulations as draft tasks, starts none,
reserves nothing and costs nothing, and prints each job's estimate. A heat or
charge job gets none, because its solve can be estimated only after its billed
mesh step: say so, and take the expected cost from the device template or the
docs. Show the estimate with the program, and propose a cap a little above it,
so candidates that are somewhat larger still fit. The user may change it.

Resolve every `[REPLACE: ...]` marker in `program.md`. In the run contract,
each value stays alone inside its backticks (a number, `none` or a literal
list), with any note after the closing backtick. Then run:

    uv run --isolated --no-env-file --project . python -B scripts/orchestrate.py check-program

Fix everything it reports before you show the program: budget approval reads
the same fields the same way, and a refusal there needs a new approval. Show the complete
program and summarize the frozen setup, the stages of one evaluation and its
cloud jobs, the editable factory bodies, the metric, the DRC rules, and the
exact job arithmetic. Wait for explicit program
approval. After the user has reviewed `program.md`, do not edit it again unless
you show the change as a diff and get a new approval; this includes edits made
to get a harness check to pass. Define the primary-design fingerprint as the
protected setup plus the
current `create_simulation()` body, ignoring only the exploration factory body.
Each reservation also records the full `design.py` file hash so the executed
source cannot drift after budget is consumed.

### 5. Establish isolated run state

Choose a new run id that is meaningful and safe as a filename component. Run:

    uv run --isolated --no-env-file --project . python -B scripts/orchestrate.py init \
      --run-id <run-id>

`init` refuses unowned or different-run `output/` state and snapshots a
provisional recovery baseline. It keeps an `output/` folder that holds only
the files of an offline check that ran before it. Budget approval refreshes that snapshot only
after the final offline checks pass, so setup fixes become the approved
baseline. If `init` reports a collision, stop. Resume only when the user
identifies the same run id; otherwise use a new project directory inside the
folder open in the editor, which opens only reports inside that folder. Never
silently reuse, reset, or delete old state.

### 6. Pass offline checks

Run this before requesting budget approval:

    uv run --isolated --no-env-file --project . python -B scripts/check.py 0

Inspect `output/preview.png`. Confirm the intended device topology, the
fabricated layers, connectivity, symmetry, source, boundary-condition and
monitor placement, doping regions, domain bounds, boundary clearance, and any
manual bend-radius construction assumption. Present the baseline preview and
frozen-setup summary to the user before asking for budget confirmation. Fix
setup issues and rerun the check. The checks do not run the follow-up stage
and do not prove bend-radius compliance. Do not invoke `simulate.py` during
setup or validation.

### 7. Confirm the total cloud budget

Calculate exactly:

    total cloud jobs = experiments * (1 primary + exploration evaluations
                       per experiment) * cloud jobs per evaluation

The exploration allowance counts evaluations and includes parameter sweeps and
primary retries; every evaluation reserves all its cloud jobs. A failed or
interrupted submission remains consumed because the harness reserves budget
before contacting the cloud.

Tell the user the experiment count, per-experiment exploration allowance, the
cloud jobs of one evaluation, the total cloud-job maximum, and the baseline
job's dry estimate. Before each job
starts, `simulate.py` asks Tidy3D for its FlexCredit estimate, which costs
nothing, and prints and records it. An FDTD estimate assumes the full
`run_time`, so the bill is usually lower when the field decays early. A heat or
charge job runs as a mesh step and then a solve step, each estimated before it
starts. A charge maximum is a ceiling over the solver limits at every DC
solve, and it also counts the solves that only a point that fails to converge
triggers. With the direct linear solver it is up to about `max_pseudo_steps` /
20 times the typical estimate for a single bias (3 at the default) and up to
about 2.5 times that for a voltage sweep, and higher with a
quasi-Fermi-gradient driving force. It is far more with the iterative
one. The typical estimate is also recorded. No job
starts whose typical estimate is above the FlexCredit cap per job in
`program.md` (its maximum when Tidy3D gives no typical estimate, as for
FDTD; for a heat or charge job, both steps together). The flexagent skill
compares a run-policy cap with the maximum, because there a run above the cap
gets a question. Here a job above the cap is stopped after its mesh step is
billed, and the cap is chosen before the run's own estimates exist, so
autodesign compares it with the typical estimate. The user chose the cap from
the dry estimate of the baseline job (step 4). When Tidy3D gives a job no
typical estimate (an FDTD job, for example), the cap is checked against its
maximum, so its bill normally stays below the cap. A job with a typical
estimate (a charge job; a heat job's estimate is its final bill) can bill more
than that estimate, up to its maximum: when the run has such jobs, say so in
one line. Do not give a
FlexCredit total: the dry estimate covers the baseline only, and the cap
limits each job's estimate, not its bill. Never lower solver limits to bound a job's
maximum: that starves the solver. When the user wants the cap to limit what a
job bills, say that autodesign checks each job's typical estimate, and that a
charge job can bill more, up to its maximum. Each run then reports what it
was billed. Ask one yes/no question that names the action and the numbers, for
example "Approve up to 20 cloud jobs for run splitter-001, with a 0.25
FlexCredit cap on each job's estimate?", and for a run with charge jobs add
"Actual charges can exceed that cap." Make it the only
question in that message: a yes to a message that asks two things is not
budget consent, so ask the budget question again on its own. A clear yes to
that question is budget consent: "yes", "proceed", "go ahead", "move forward",
or the approve option of a question tool. Do not ask the user to retype a
phrase. A reply that adds a condition, changes a number, or is unclear is not
consent: answer it, show any new numbers, and ask the question again. A yes
given before this question, for example to the plan or the preview, is not
budget consent. This is the single consent point for the autonomous phase.
After confirmation, run this as its own command:

    uv run --isolated --no-env-file --project . python -B scripts/orchestrate.py approve-budget \
      --run-id <run-id> \
      --experiments <count> \
      --exploration-per-experiment <count> \
      --jobs-per-evaluation <count> \
      --confirm-total-cloud-jobs <exact-total>

Never run this command before the user's confirmation. Run it alone: never
chain it with an edit, another harness command, or `simulate.py` in one shell
command, and never pipe or redirect it. Some hosts also ask the user to allow
this command: Claude Code and Cursor with the Tidy3D plugin, Codex after the
Flexcompute installer ran, and the Tidy3D devbox. That prompt does not replace the budget
question: ask the question in the chat first, and run the command only after its
yes. On other hosts (GitHub Copilot CLI) your question is the only
confirmation. When your shell tool
takes a description, describe this command as "Record the autodesign budget for
run <run-id>: up to <total> paid Tidy3D cloud jobs": some hosts, such as the
Claude Code panel in VS Code, show that description in the prompt. If it fails, report the error and stop;
do not change `program.md` or `design.py` to make it pass without showing the
change and asking again. The command freezes the
resolved `program.md` and all protected `design.py` setup outside the two
factory bodies, including any follow-up factory. It rejects approval unless the
run id, experiment count, exploration allowance, cloud jobs per evaluation,
and total supplied on the command line exactly match the resolved run-contract
fields in `program.md`, and unless the checked first stage fits the cloud jobs
per evaluation.

### 8. Open the progress dashboard

Look for the editor's `render_report` tool. Some agents list tools such as this
one by name only and load them on demand, for example through a tool search:
load it then. When it exists, render and open `dashboard.qmd` by its absolute
path: a relative path can open another editor window's project. Until the
first log it shows an empty state. Only when no such tool exists, skip the
dashboard: then the `progress:` lines you post in the chat are the user's only
progress view.

## Phase 2: autonomous loop

Follow the approved `program.md` verbatim. Experiment 1 evaluates the approved
baseline. Later experiments each make one hypothesis-driven topology change.
Use only these submission forms:

    uv run --isolated --no-env-file --project . python -B scripts/simulate.py \
      --run-id <run-id> --experiment <n> --kind primary

    uv run --isolated --no-env-file --project . python -B scripts/simulate.py \
      --run-id <run-id> --experiment <n> --kind exploration \
      --candidates <exact-candidate-count>

    uv run --isolated --no-env-file --project . python -B scripts/simulate.py \
      --run-id <run-id> --experiment <n> --kind primary --retry

    uv run --isolated --no-env-file --project . python -B scripts/simulate.py \
      --run-id <run-id> --experiment <n> --kind primary --promote <candidate>

A primary or exploration run needs network access; a promotion does not.
`simulate.py` checks that it can reach the Tidy3D service before it reserves a
job, and stops with "No job was reserved" when it cannot (see Sandboxed hosts
above).

An exploration command scores every candidate before it ends: read its rows in
`output/exploration.tsv` before you choose the primary. When the best
exploration candidate is the design you want as the primary,
make `create_simulation()` return exactly that candidate's simulations, run
`scripts/check.py <n>`, and promote it. The harness refuses a paid primary of
a design that a candidate already ran and scored: promote that candidate. The harness then reuses the candidate's saved
results, follow-up results included, as the primary attempt and uses no new
cloud job. It refuses, without
using the primary slot, when the checked primary design differs from the
candidate, the candidate's result is missing, or its evaluation failed
(`output/exploration.tsv` status other than `ok`); then run a normal primary.

The retry form consumes one exploration evaluation. While a primary, retry,
promotion or exploration attempt runs, another attempt or `orchestrate.py log`
of the run stops at once, before it reserves or records anything: wait until
the attempt ends.
Before every exploration,
retry, or primary run, run `scripts/check.py <n>` for that experiment. It checks
the primary design and runs the exploration factory offline: it validates and
DRC-checks every candidate, records each candidate's fingerprint, and prints
the candidate count to pass as `--candidates`. A candidate that fails a check
is caught here, before any budget is reserved. The ledger accepts the check only while `design.py` is unchanged,
an exploration reserves exactly the candidates `check.py` recorded, and a
primary or retry uploads only the simulations `check.py` checked (their
fingerprint, not only their number). The factories must be deterministic, or
the run stops after reservation.

Project code runs before a reservation only in `check.py`, `drc.py` and
`preview.py`, which never load `tidy3d.web`. Never call `web.run`, `Job.run`,
`Batch.run`, `run_async`, or another cloud execution API from `design.py`, an
exploration helper, a notebook, or the shell. `simulate.py` is the only cloud
execution owner and reserves budget before it imports project design code.
Local factory or follow-up failures after reservation remain consumed. Each
exploration adds one row per candidate (first task id, metric or error) to
`output/exploration.tsv`. While no task of a reservation has started, a stop
(for example a job above the per-job cap) ends the command with `STOP before
cloud execution` and nothing billed; after that, a failed job fails only its
own evaluation. Each evaluation's follow-up simulations must pass Tidy3D's
pre-upload validation before any of them is submitted. When its follow-up
factory or this check fails, that evaluation submits no follow-up job and fails
alone. After a primary run, log the result:

    uv run --isolated --no-env-file --project . python -B scripts/orchestrate.py log <n> \
      --run-id <run-id> \
      --hypothesis "<one-line hypothesis>" \
      --lesson "<one-line result and lesson>"

Right after each log, copy the `progress:` line that `log` printed into your
message to the user, word for word (see **Progress in the chat**). Then, when
the editor's `render_report` tool exists, render `dashboard.qmd` again as in
step 8. Both are part of logging: do them also when the user asked for short
replies.

The harness keeps improvements and restores the last best design after a worse
metric or crash. It records primary, exploration, and retry reservations in
`output/run_state.json`; every reservation records the current design
fingerprints. `simulate.py` atomically replaces `output/run.log` with the latest
primary or retry outcome, and `orchestrate.py log` accepts it only when the run,
experiment, reservation, and primary-design fingerprint match. Retries are
never free. Logging persists the experiment outcome before rebuilding the
derived results, journal, and best-design files. If logging is interrupted,
rerun the exact same `orchestrate.py log` command; changed hypothesis or lesson
text is rejected.

Before each task runs, `simulate.py` prints a `task_id[...]` line and an
`estimated_max_flexcredits[...]` line (plus `estimated_typical_flexcredits[...]`
when Tidy3D gives one) and writes them to `output/cloud_jobs.json`. A job above the approved per-job cap, or one
whose estimate cannot be read while a cap is set, stops before it starts;
its reservation stays consumed. After the job, it prints `billed_flexcredits[...]`,
`billed_flexcredits_run_total` and `estimated_max_flexcredits_run_total` for
the whole run (and the typical total when there is one), also when the run or `evaluate()` fails. Billing can lag a finished task, so a value may read "not
available yet"; the next run asks for it again. Tidy3D reports a zero cost the
same way, so where nothing is billed, every job stays "not available yet". Report the run total in your
progress line. After a resume, and for the final summary, read the total with
this command, which submits nothing:

    uv run --isolated --no-env-file --project . python -B scripts/simulate.py \
      --run-id <run-id> --kind costs

The progress dashboard is kept without being asked whenever `render_report`
is available. The scaffold copies `dashboard.qmd` into the study and `dashboard.py` and
`dashboard_style.py` into its `scripts/` folder; do not edit or replace them. Until the
first log it shows an empty state. The `progress:` line that `log` prints
names the experiment, total,
metric, verdict, best result, cloud jobs used, and FlexCredits billed. The
dashboard shows a status line (run state, logged
experiments, best result, cloud jobs, FlexCredits billed), the metric against
the experiment (kept, discarded, crashed, and the best so far), and a timeline
slider with one step per logged experiment: its result maps, the other numbers
`evaluate()` returned, hypothesis, lesson, cloud jobs, what changed in
`design.py` since the design it started from, and, below its maps, an Open in
Results Viewer button for its saved first-stage result. The button
needs a Tidy3D extension that handles it; otherwise open the path shown beside
it with the viewer tools. To show the user an experiment, call `get_report`,
then `set_report_step` with that experiment number. Follow the
`editor-integration` skill's report protocol ("Progress During a Long Run")
from the `tidy3d` plugin when it is installed. Rendering reads saved files
only, so it is not a pause and needs no user decision.

Do not pause between in-budget experiments. Stop immediately when:

- the program hash or protected design contract changed;
- DRC or preview cannot pass;
- a submission would exceed any approved budget, including the per-job
  FlexCredit cap;
- run state is missing, corrupt, owned by another run id, or already complete;
- the metric is missing, non-finite, or no longer higher-is-better;
- the approved baseline's charge results did not converge at every bias;
- an evaluation needs more cloud jobs than approved per evaluation, or the
  request leaves the supported scope;
- two consecutive attempts fail for the same non-transient reason;
- continuing needs a new dependency, credential, destructive reset, or user
  decision.

Budget exhaustion is terminal for the current run. Do not edit the ledger or
reapprove a partly consumed run to manufacture capacity. If the user wants
more experiments, complete or stop this run, resolve a new program under a new
run id, and obtain a new explicit total-budget confirmation.

When all experiments are logged, run:

    uv run --isolated --no-env-file --project . python -B scripts/orchestrate.py complete \
      --run-id <run-id>

Then render `dashboard.qmd` once more, so the dashboard shows the finished run
instead of a running one. The harness has restored `design.py` to the best
accepted design. Read
`output/results.tsv` to identify its experiment, rerun `scripts/check.py <best-experiment>`
offline, and present the resulting
`output/preview.png` and the best experiment's `output/maps/experiment-<n>.png`
to the user. If no interactive 3D viewer is available, the PNGs are the
required final visual handoff. Do not present the rolling `output/field.png`
as the winner unless it was produced by that best experiment.

Report the best metric and experiment, the most useful learned strategy, used
versus approved cloud jobs, the FlexCredits billed in total and the estimated
maximum (from `--kind costs`), stopped or failed
experiments, and remaining limitations. End with one concrete next step, such
as a broadband or fabrication-tolerance check of the best design.

## Script prerequisites

The mandatory marketplace block below uses a generic `<script>.py` placeholder.
For this skill it resolves only to `scaffold.py`; the project-local boundary
after the block governs every copied runtime script.

### Required runner

[`uv`](https://docs.astral.sh/uv/) is required. It creates an isolated Python
environment from this skill's `pyproject.toml`, ensuring that bundled scripts
use their declared dependencies without installing packages globally or
depending on an unrelated active environment.

### Dependencies

Before using this skill, read `<skill-root>/pyproject.toml` and verify that its
dependencies can be resolved. The project file is the only authored dependency
declaration for bundled scripts. Do not commit or ship a `uv.lock` file. If
`uv` creates one locally, treat it as disposable runtime state and remove it
before finalization.

The bundled quality check uses its own authoring-validator dependencies to check
every direct Python file under `scripts/` with Black and isolated Ruff. It
never executes target scripts. Formatting, lint, validator failures, and
validator timeouts block the entire skill.

### Publication lane and runtime scope

The declared runtime closure is the documented direct script entry points under
`scripts/` plus reachable local helpers. Scaffold source and Markdown
examples are not bundled runtime helpers. Helper size is a manual reviewer
decision; automated lane policy does not set a size threshold. Small,
skill-specific, dependency-free standard-library helpers without credentials or
network use are allowed in every lane. Dependency-bearing, credentialed, or
networked bundled helpers are experimental-only; internal work routes to a
separately maintained CLI or MCP, and public work routes to a separately
maintained MCP. The experimental exception does not waive the ordinary script
checks above.

### Execution

Run bundled scripts only with:

    uv run --isolated --no-env-file \
      --project <skill-root> \
      python <skill-root>/scripts/<script>.py

Do not use plain `python`, an unrelated active environment, or global package
installation.

### Missing prerequisites

If `uv` is unavailable, `pyproject.toml` is missing or invalid, or its dependencies cannot be resolved, stop the entire skill and report the blocker. Do not execute another script or continue through a non-script path.

## Project-local harness execution

For this skill, the only installed-root entry point is `scaffold.py`; substitute
that filename for `<script>.py` in the fixed prerequisite command above. After
`--apply`, switch to the project root and run only the copied harness with
`uv run --isolated --no-env-file --project . python -B scripts/<script>.py`:
every copied script runs from the project's `scripts/` folder, while
`design.py`, `program.md`, `dashboard.qmd` and `output/` stay at the project
root.
This form leaves no `.venv`, `uv.lock`, or `__pycache__` in the project, so
there is nothing to clean up afterwards. Never run the installed `design.py`,
DRC, preview, simulation, or orchestration seed as the project.
