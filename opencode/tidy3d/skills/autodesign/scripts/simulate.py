"""Reserve budget, execute the approved Tidy3D cloud jobs, and persist results.

One evaluation runs the simulations that create_simulation() returns (the first
stage) and, when design.py defines create_followup_simulations(), the follow-up
simulations built from the first stage's results (the second stage). Any
simulation type that Tidy3D's cloud runs is accepted: FDTD, mode solver, EME,
heat and charge. Heat and charge jobs run in workflow steps (mesh, then solve):
each step is estimated, recorded and checked against the per-job FlexCredit cap
before it starts. A charge result reaches the follow-up factory or evaluate()
only when its DC solve converged at every bias.
"""

from __future__ import annotations

import argparse
import base64
import http.client
import json
import math
import socket
import sys
import time
import traceback
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import SplitResult, unquote, urlsplit

from drc import (
    assert_charge_tolerance,
    assert_uploadable,
    evaluation_fingerprint,
    has_followup,
    load_design_module,
    named_simulations,
)
from maps import save_maps
from orchestrate import (
    ATTEMPT_MARKER,
    FOLLOWUP_FACTORY,
    MAPS,
    SIM_DATA,
    HarnessError,
    approved_flexcredit_cap,
    assert_execution_matches_reservation,
    attempt_lock,
    exclusive_lock,
    manifest_path,
    read_check_evidence,
    reserve_jobs,
    reserve_promotion,
    write_text_atomic,
)
from tidy3d import SteadyChargeDCAnalysis, web
from tidy3d import config as tidy3d_config
from tidy3d.web.api.tidy3d_stub import Tidy3dStubData

OUTPUT = Path("output")
RUN_LOG = OUTPUT / "run.log"
EXPLORATION_HEADER = "experiment\tcandidate\ttask_id\tmetric\tstatus\n"
# Billing can lag a finished task by a few seconds; ask once more after this delay.
COST_RETRY_DELAY_S = 5.0
# Tidy3D task states of an uploaded task that never started (tidy3d.web.api.states).
NOT_STARTED_STATES = frozenset(
    {
        "created",
        "draft",
        "validating",
        "validate",
        "validate_success",
        "validate_warn",
        "warning",
    }
)


def primary_metric(result) -> tuple[float, dict]:
    if isinstance(result, dict):
        if "metric" not in result:
            raise ValueError("evaluate() mapping must contain a metric key")
        metric = result["metric"]
        auxiliary = {key: value for key, value in result.items() if key != "metric"}
    else:
        metric = result
        auxiliary = {}
    metric = float(metric)
    if not math.isfinite(metric):
        raise ValueError("evaluate() metric must be finite")
    return metric, auxiliary


def disable_local_result_cache() -> None:
    """Make every reserved job a new cloud task.

    Tidy3D's local result cache is on by default. For a simulation it has seen before, it
    returns the earlier task's data and id without uploading, so the harness would record
    an old task under a new reservation. The override lasts for this process only and is
    not saved to the user's Tidy3D configuration.
    """
    tidy3d_config.local_cache.enabled = False


def cloud_jobs_path() -> Path:
    """Every uploaded task of every run, keyed by task id, with its billed FlexCredits."""
    return OUTPUT / "cloud_jobs.json"


def load_cloud_jobs() -> dict[str, dict]:
    try:
        return json.loads(cloud_jobs_path().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def write_cloud_jobs(jobs: dict[str, dict]) -> None:
    path = cloud_jobs_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(
        json.dumps(jobs, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    temporary.replace(path)


@contextmanager
def locked_cloud_jobs():
    """Read-modify-write output/cloud_jobs.json under an exclusive lock.

    A cost report (`--kind costs`) may run while a run records new task ids; without
    the lock, its older copy could overwrite a task id that is about to bill.
    """
    with exclusive_lock(cloud_jobs_path().with_suffix(".lock")):
        jobs = load_cloud_jobs()
        yield jobs
        write_cloud_jobs(jobs)


def task_label(name: str, step: str | None) -> str:
    return name if step is None else f"{name}/{step}"


def record_task(
    args, reservation: dict, *, name: str, task_id: str, step: str | None = None
) -> None:
    """Write one uploaded task's id to disk before it can start and bill."""
    with locked_cloud_jobs() as jobs:
        if task_id in jobs:
            raise HarnessError(
                f"Task {task_id} for {name} is already recorded for reservation "
                f"{jobs[task_id]['reservation_id']}; it is not a new cloud task"
            )
        jobs[task_id] = {
            "run_id": args.run_id,
            "experiment": args.experiment,
            "kind": reservation["kind"],
            "reservation_id": reservation["id"],
            "name": name,
            "step": step,
            "estimated_max_flexcredits": None,
            "estimated_typical_flexcredits": None,
            "billed_flexcredits": None,
        }
    print(f"task_id[{task_label(name, step)}]: {task_id}")


def _positive(value) -> float | None:
    """Tidy3D reports a figure that is not ready yet as 0; no real job is free."""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) and value > 0 else None


def estimate_next_step(job) -> tuple[float | None, float | None, Exception | None]:
    """The maximum and typical FlexCredit estimate of the job's next step, for free.

    For a single-step job this is the whole job. For a heat or charge job it is the
    next workflow step only; asking uploads that step, so its task id exists after.
    The third value is the error when no estimate could be read (for a heat or
    charge job, possibly an earlier step that failed on the server).
    """
    try:
        estimate = job._estimate_cost_info(verbose=False)
        return _positive(estimate.maximum), _positive(estimate.typical), None
    # An advisory estimate must not fail a run; the cap check handles None.
    except Exception as exc:  # noqa: BLE001
        return None, None, exc


def record_estimate(
    run_id: str,
    *,
    name: str,
    task_id: str,
    step: str | None,
    estimate: tuple[float | None, float | None],
    spent: float,
) -> float:
    """Record and print one task's estimate; stop it above the approved per-job cap.

    The cap is checked against the typical estimate, or against the maximum when
    Tidy3D gives no typical one (an FDTD job). A charge maximum assumes the solver
    limits at every DC solve and counts the solves that only a failed point
    triggers: with the direct linear solver up to about max_pseudo_steps / 20 times
    the typical cost for a single bias (3 at the default) and up to about 2.5 times
    that for a voltage sweep (higher with a quasi-Fermi-gradient driving force),
    and far more with the iterative one. Checked against
    it, a realistic cap could stop a charge solve after its mesh step was billed.
    ``spent`` is the estimate already counted for earlier steps of the same job: the
    cap covers a whole job, so a heat or charge job's mesh and solve steps share it.
    Returns the new running estimate of the job.
    """
    maximum, typical = estimate
    with locked_cloud_jobs() as records:
        records[task_id]["estimated_max_flexcredits"] = maximum
        records[task_id]["estimated_typical_flexcredits"] = typical
    label = task_label(name, step)
    print(
        f"estimated_max_flexcredits[{label}]: "
        + ("not available" if maximum is None else f"{maximum:.6g}")
    )
    if typical is not None:
        print(f"estimated_typical_flexcredits[{label}]: {typical:.6g}")
    expected = typical if typical is not None else maximum
    cap = approved_flexcredit_cap(run_id)
    if cap is None:
        return spent + (expected or 0.0)
    if expected is None:
        raise HarnessError(
            f"No FlexCredit estimate for {label}, so the approved cap of {cap:g} "
            "FlexCredits per job cannot be checked; it was not started"
        )
    if spent + expected > cap:
        kind = "typically" if typical is not None else "up to"
        raise HarnessError(
            f"{name} is estimated at {kind} {spent + expected:.6g} FlexCredits, above "
            f"the approved cap of {cap:g} per job; {label} was not started"
        )
    return spent + expected


def report_cloud_cost(run_id: str, task_ids: list[str] | None = None) -> None:
    """Fill in the billed FlexCredits of the run's recorded tasks, then print them.

    Every task of the run whose cost is still unknown is asked again, so a cost that was
    not available yet after an earlier experiment is filled in later. Prints one line per
    task in ``task_ids`` (all of the run's tasks when None) and the run's totals. Reading
    the cost must never invalidate a completed cloud run.
    """
    try:
        pending = [
            task_id
            for task_id, job in load_cloud_jobs().items()
            if job["run_id"] == run_id and job["billed_flexcredits"] is None
        ]
        billed_now = {}
        for attempt in range(2):
            if attempt:
                time.sleep(COST_RETRY_DELAY_S)
            for task_id in pending:
                cost = web.real_cost(task_id, verbose=False)
                # Tidy3D reports a falsy cost (None or 0) while billing has not posted yet,
                # so only a positive cost is final.
                if cost:
                    billed_now[task_id] = float(cost)
            pending = [task_id for task_id in pending if task_id not in billed_now]
            if not pending:
                break
        # Merge into the current file: tasks recorded meanwhile must stay on disk.
        with locked_cloud_jobs() as jobs:
            for task_id, cost in billed_now.items():
                if task_id in jobs:
                    jobs[task_id]["billed_flexcredits"] = cost
            run_jobs = {
                task_id: job for task_id, job in jobs.items() if job["run_id"] == run_id
            }
    # Cost reporting must not invalidate a completed cloud run.
    except Exception:  # noqa: BLE001
        print("WARNING: could not read the billed FlexCredits", file=sys.stderr)
        traceback.print_exc()
        return
    for task_id in run_jobs if task_ids is None else task_ids:
        job = run_jobs.get(task_id)
        if job is None:
            continue
        cost = job["billed_flexcredits"]
        shown = "not available yet" if cost is None else f"{cost:.6g}"
        print(
            f"billed_flexcredits[{task_label(job['name'], job.get('step'))}]: {shown}"
        )
    billed = [
        job["billed_flexcredits"]
        for job in run_jobs.values()
        if job["billed_flexcredits"] is not None
    ]
    print(
        f"billed_flexcredits_run_total: {sum(billed):.6g} "
        f"({len(billed)} of {len(run_jobs)} tasks billed)"
    )
    for key, label in (
        ("estimated_max_flexcredits", "estimated_max_flexcredits_run_total"),
        ("estimated_typical_flexcredits", "estimated_typical_flexcredits_run_total"),
    ):
        # Tasks recorded before an estimate kind existed have no key for it.
        estimated = [job[key] for job in run_jobs.values() if job.get(key) is not None]
        if estimated or key == "estimated_max_flexcredits":
            print(
                f"{label}: {sum(estimated):.6g} "
                f"({len(estimated)} of {len(run_jobs)} tasks estimated)"
            )


def _failure(error: Exception, task_id: str | None) -> dict:
    return {"data": None, "path": None, "error": error, "task_id": task_id}


def recover_batch_task(task_id: str, path_dir: Path, batch_error: Exception) -> dict:
    """The result of one recorded batch task after Batch.run() raised.

    Tidy3D starts a batch's jobs in parallel and re-raises the first failed start, so
    other jobs may already run and bill; a failed download also stops run() after
    every job ran. A task that started is waited for and its result downloaded, so
    its evaluation keeps its result. A task that never started, or whose result
    cannot be read, fails with the batch's error.
    """
    try:
        status = str(web.get_info(task_id, verbose=False).status).lower()
        if status in NOT_STARTED_STATES:
            return _failure(batch_error, task_id)
        web.monitor(task_id, verbose=False)
        path_dir.mkdir(parents=True, exist_ok=True)
        path = path_dir / f"{task_id}.hdf5"
        data = web.load(task_id, path=str(path), verbose=False)
    # A task that cannot be recovered fails as the batch did.
    except Exception:  # noqa: BLE001
        return _failure(batch_error, task_id)
    return {"data": data, "path": path, "error": None, "task_id": task_id}


def build_jobs(simulations: dict) -> dict:
    """One Tidy3D job per named simulation; Tidy3D refuses an object it cannot run."""
    return {
        name: web.Job(simulation=simulation, task_name=name, verbose=False)
        for name, simulation in simulations.items()
    }


def run_single_step(
    args, reservation: dict, simulations: dict, jobs: dict, path_dir: Path, progress
) -> dict:
    """Run single-step jobs (FDTD, mode, EME, component modelers) as one batch.

    Every job is uploaded and recorded, then every estimate is recorded, before any
    of them starts. A failed upload or a job above the cap stops everything while
    nothing of this reservation has started; afterwards it fails only its own
    evaluation, and the other jobs still run.
    """
    task_ids = {}
    results = {}
    # Reading the task id uploads the job without starting it, so every id is on disk
    # before anything can bill; the batch then starts those same tasks.
    for name, job in jobs.items():
        try:
            task_ids[name] = job.task_id
        # One failed upload must not stop the jobs of other evaluations.
        except Exception as exc:  # noqa: BLE001
            if not progress["started"]:
                raise
            results[name] = _failure(exc, None)
            continue
        record_task(args, reservation, name=name, task_id=task_ids[name])
    capped = {}
    for name, task_id in task_ids.items():
        maximum, typical, _ = estimate_next_step(jobs[name])
        try:
            record_estimate(
                args.run_id,
                name=name,
                task_id=task_id,
                step=None,
                estimate=(maximum, typical),
                spent=0.0,
            )
        except HarnessError as exc:
            capped[name] = exc
    if capped and not progress["started"]:
        raise next(iter(capped.values()))
    results.update(
        {
            name: _failure(RuntimeError(str(exc)), task_ids[name])
            for name, exc in capped.items()
        }
    )
    runnable = [name for name in task_ids if name not in capped]
    if not runnable:
        return results
    # The batch reuses the uploaded jobs, so it starts exactly the recorded tasks.
    batch = web.Batch(
        simulations={name: simulations[name] for name in runnable},
        jobs_cached={name: jobs[name] for name in runnable},
        verbose=False,
    )
    progress["started"] = True
    try:
        batch_data = batch.run(path_dir=str(path_dir))
    except Exception as exc:  # noqa: BLE001
        # Jobs that started before the error still bill: keep their results.
        results.update(
            {
                name: recover_batch_task(task_ids[name], path_dir, exc)
                for name in runnable
            }
        )
        return results
    finally:
        # Also when the run fails: the tasks may still be billed.
        report_cloud_cost(args.run_id, list(task_ids.values()))
    for name in runnable:
        entry = {"path": batch_data.task_paths.get(name), "task_id": task_ids[name]}
        try:
            results[name] = {**entry, "data": batch_data[name], "error": None}
        # One failed task must not hide the others' results.
        except Exception as exc:  # noqa: BLE001
            results[name] = {**entry, "data": None, "error": exc}
    return results


def _record_new_step_tasks(args, reservation, name, job, known: set) -> list:
    """Record task ids that the job's last estimate uploaded."""
    new = []
    for step, task_id in job.task_ids.items():
        if task_id is None or task_id in known:
            continue
        known.add(task_id)
        record_task(args, reservation, name=name, task_id=task_id, step=step)
        new.append((step, task_id))
    return new


def new_step_state() -> dict:
    """A heat or charge job's recorded task ids, the ids seen, and its running maximum."""
    return {"known": set(), "task_ids": [], "spent": 0.0, "error": None}


def estimate_step(args, reservation: dict, name: str, job, step, state: dict) -> None:
    """Upload, record and cap-check the job's next step, without starting it.

    The estimate uploads the step, whose task id is then recorded; the per-job cap
    covers the steps together. A step that could not be uploaded, or that would pass
    the cap, raises HarnessError.
    """
    maximum, typical, error = estimate_next_step(job)
    new = _record_new_step_tasks(args, reservation, name, job, state["known"])
    state["task_ids"].extend(task_id for _, task_id in new)
    if not new:
        # Without its task id on disk the step must not start: it could bill unrecorded.
        cause = "" if error is None else f": {type(error).__name__}: {error}"
        raise HarnessError(
            f"The {step.name} step of {name} could not be uploaded and "
            f"estimated{cause}; it was not started"
        )
    for step_name, task_id in new:
        state["spent"] = record_estimate(
            args.run_id,
            name=name,
            task_id=task_id,
            step=step_name,
            estimate=(maximum, typical),
            spent=state["spent"],
        )


def run_multi_step_job(
    args, reservation: dict, name: str, job, path_dir: Path, progress, first=None
) -> dict:
    """Run one heat or charge job step by step, each step estimated before it starts.

    ``first`` is the state of a first step that run_cloud_jobs already estimated, so
    it is not uploaded again; its error, if any, is handled here. A failed step, or a
    stop after anything of this reservation has started, fails only this job's
    evaluation, with its cause.
    """
    state = first if first is not None else new_step_state()
    task_ids = state["task_ids"]
    path_dir.mkdir(parents=True, exist_ok=True)
    try:
        for index, step in enumerate(job.steps):
            if index == 0 and first is not None:
                if state["error"] is not None:
                    raise state["error"]
            else:
                estimate_step(args, reservation, name, job, step, state)
            progress["started"] = True
            if index < len(job.steps) - 1:
                job.step(path=str(path_dir / f"{task_ids[-1]}-{step.name}.hdf5"))
                continue
            final = path_dir / f"{task_ids[-1]}.hdf5"
            data = job.run(path=str(final))
            return {"data": data, "path": final, "error": None, "task_id": task_ids[-1]}
        raise RuntimeError(f"{name} has no workflow steps")
    except HarnessError as exc:
        if not progress["started"]:
            raise
        return _failure(RuntimeError(str(exc)), task_ids[-1] if task_ids else None)
    # A failed job must not hide the other evaluations' results.
    except Exception as exc:  # noqa: BLE001
        return _failure(exc, task_ids[-1] if task_ids else None)
    finally:
        if task_ids:
            report_cloud_cost(args.run_id, task_ids)


def run_cloud_jobs(
    args, reservation: dict, simulations: dict, path_dir: Path, progress, jobs=None
) -> dict:
    """Run named simulations as cloud jobs; return {name: data, path, task_id, error}.

    Single-step solvers (FDTD, mode, EME, component modelers) run as one batch. Heat
    and charge solvers run one job after the other, step by step, so a failure stays
    with its own job. ``progress["started"]`` tells whether any task of this
    reservation has started: before that, a stop ends the whole command with nothing
    billed; afterwards, a stop fails only the affected evaluation. ``jobs`` holds the
    Tidy3D jobs of the simulations when the caller has already built them.

    The first step of every heat or charge job is estimated before the batch starts.
    A job above the cap then stops the command while nothing is billed, instead of
    failing its evaluation after the batch's jobs were paid. Later steps can be
    estimated only after the step before them ran.
    """
    if not simulations:
        return {}
    if jobs is None:
        jobs = build_jobs(simulations)
    single = {name: job for name, job in jobs.items() if not job.is_multi_step}
    first_steps = {}
    for name, job in jobs.items():
        if not job.is_multi_step:
            continue
        state = new_step_state()
        first_steps[name] = state
        try:
            estimate_step(args, reservation, name, job, job.steps[0], state)
        # run_multi_step_job handles the error, as for any later step.
        except Exception as exc:  # noqa: BLE001
            state["error"] = exc
            if isinstance(exc, HarnessError) and not progress["started"]:
                if state["task_ids"]:
                    report_cloud_cost(args.run_id, state["task_ids"])
                raise
    results = {}
    if single:
        results.update(
            run_single_step(args, reservation, simulations, single, path_dir, progress)
        )
    for name, state in first_steps.items():
        results[name] = run_multi_step_job(
            args, reservation, name, jobs[name], path_dir, progress, first=state
        )
    return results


def stage_value(entries: dict, *, single: bool):
    """Results in the shape the factory returned: one result, or {name: result}."""
    if single:
        return next(iter(entries.values()))["data"]
    return {key: entry["data"] for key, entry in entries.items()}


def task_prefix(args, reservation: dict) -> str:
    return (
        f"autodesign_{args.run_id}_{args.experiment}_{reservation['kind']}"
        f"_r{reservation['id']}"
    )


class ChargeConvergenceError(RuntimeError):
    """A charge result has a bias that did not converge, or no record of convergence."""


UNCONVERGED_BIAS_FIX = (
    "Fix the setup: a finer bias list, nm mesh cells at junctions and "
    "heterointerfaces, or a higher max_pseudo_steps for a bias whose residual was "
    "still decreasing at its last iteration. Never loosen rel_tol."
)


def unconverged_biases(data) -> list[float] | None:
    """The biases at which a charge result did not converge, or None without a record."""
    convergence = getattr(
        getattr(data, "device_characteristics", None), "dc_convergence", None
    )
    try:
        converged = convergence.converged
        flags = list(zip(converged.coords["v"].values, converged.values, strict=True))
    # A missing or unreadable record means unknown, never converged.
    except (AttributeError, KeyError, TypeError, ValueError):
        return None
    if not flags:
        return None
    # A flag that is not exactly true (False, NaN) is not converged.
    return [float(bias) for bias, ok in flags if ok != 1]


def charge_convergence_error(entries: dict) -> ChargeConvergenceError | None:
    """The error that stops an evaluation using unconverged charge results, or None.

    ``entries`` maps a simulation name to its result entry. A result of a charge
    analysis passes only when ``device_characteristics.dc_convergence`` reports every
    bias converged, and a small-signal one only when its small-signal solve was not
    skipped (``ac_analysis_skipped``: the direct factorization did not fit in memory,
    and the ``ac_*`` fields are None or partial). Results without a charge analysis,
    heat-only ones included, pass. The error names the fix of each problem that has
    one, because a refused retry repeats this text.
    """
    problems = []
    unconverged = False
    for name, entry in entries.items():
        data = entry["data"]
        analysis = getattr(getattr(data, "simulation", None), "analysis_spec", None)
        if not isinstance(analysis, SteadyChargeDCAnalysis):
            continue
        task_id = entry.get("task_id")
        label = name if task_id is None else f"{name} (task {task_id})"
        biases = unconverged_biases(data)
        if biases is None:
            problems.append(
                f"The charge result {label} has no DC convergence record, so its "
                "convergence is unknown."
            )
        elif biases:
            listed = ", ".join(f"{bias:g} V" for bias in biases)
            problems.append(f"The charge solve {label} did not converge at {listed}.")
            unconverged = True
        characteristics = getattr(data, "device_characteristics", None)
        if getattr(characteristics, "ac_analysis_skipped", False) is True:
            problems.append(
                f"The small-signal solve of {label} was skipped because it did not fit "
                "in memory: follow the advice at the end of the solver's warning."
            )
    if not problems:
        return None
    problems.append("The evaluation stopped without using these results.")
    if unconverged:
        problems.append(UNCONVERGED_BIAS_FIX)
    return ChargeConvergenceError(" ".join(problems))


def run_evaluations(args, reservation: dict, design, evaluations: dict) -> dict:
    """Run every evaluation's first stage, then its follow-up stage, then evaluate().

    ``evaluations`` maps an evaluation name to (simulations, single). Returns, per
    evaluation, the evaluate() value or the error that stopped it, with the data and
    the manifest entry of its saved results. Only a stop before any task has
    started raises; after that, every failure stays with its evaluation, and the
    manifest is written in any case. Charge results that did not converge at every
    bias fail their evaluation before the follow-up factory or evaluate() sees them.
    """
    prefix = task_prefix(args, reservation)
    budget = reservation["jobs_per_evaluation"]
    followup_stage = has_followup(design)
    folder = (
        SIM_DATA
        / f"experiment-{args.experiment}-{reservation['kind']}-r{reservation['id']}"
    )
    progress = {"started": False}

    # check.py has refused candidates whose task names would repeat.
    first = {
        f"{prefix}_{evaluation}" + ("" if single else f"_{key}"): (evaluation, key, sim)
        for evaluation, (simulations, single) in evaluations.items()
        for key, sim in simulations.items()
    }

    outcomes = {}
    try:
        stage1 = run_cloud_jobs(
            args,
            reservation,
            {task: item[2] for task, item in first.items()},
            folder / "stage1",
            progress,
        )
        for evaluation, (_, single) in evaluations.items():
            entries = {
                key: stage1[task]
                for task, (owner, key, _) in first.items()
                if owner == evaluation
            }
            errors = [entry["error"] for entry in entries.values() if entry["error"]]
            outcomes[evaluation] = {
                "single": single,
                "stage1": entries,
                "followup": {},
                "error": errors[0] if errors else charge_convergence_error(entries),
                "value": None,
            }
        if followup_stage:
            run_followups(args, reservation, design, outcomes, prefix, budget, folder)
        for outcome in outcomes.values():
            if not outcome["error"]:
                outcome["error"] = charge_convergence_error(outcome["followup"])
            if outcome["error"]:
                continue
            try:
                outcome["value"] = call_evaluate(
                    design,
                    stage_value(outcome["stage1"], single=outcome["single"]),
                    {key: entry["data"] for key, entry in outcome["followup"].items()},
                )
            except Exception as exc:  # noqa: BLE001
                outcome["error"] = exc
    finally:
        if outcomes:
            write_manifest(
                reservation,
                {name: manifest_entry(outcome) for name, outcome in outcomes.items()},
            )
    return outcomes


def call_evaluate(design, results, followup: dict):
    """evaluate(results), or evaluate(results, followup) with a follow-up stage."""
    if has_followup(design):
        return design.evaluate(results, followup)
    return design.evaluate(results)


def run_followups(args, reservation, design, outcomes, prefix, budget, folder) -> None:
    """Build and run the follow-up stage of every evaluation whose first stage passed.

    Each evaluation's follow-ups are built and checked on their own before anything
    is submitted: the factory call, Tidy3D's pre-upload validation, the charge
    tolerance, and the Tidy3D job of each simulation. A failure fails only that
    evaluation, and none of its follow-ups is submitted. The valid follow-ups then
    run together, and an upload or job error of one of them fails only its own
    evaluation.
    """
    second = {}
    jobs = {}
    for evaluation, outcome in outcomes.items():
        if outcome["error"]:
            continue
        try:
            made = getattr(design, FOLLOWUP_FACTORY)(
                stage_value(outcome["stage1"], single=outcome["single"])
            )
            if not isinstance(made, dict):
                raise TypeError(
                    f"{FOLLOWUP_FACTORY}() must return a dictionary of simulations"
                )
            followups = named_simulations(made, name=evaluation)[0] if made else {}
            needed = len(outcome["stage1"]) + len(followups)
            if needed != budget:
                # Every evaluation must run the same complete set of jobs: a partial
                # sweep could rank above complete ones. The first stage already ran,
                # so this is a failed evaluation.
                raise RuntimeError(
                    f"{evaluation} needs {needed} cloud jobs, not the approved "
                    f"{budget} per evaluation; its follow-up stage was not started"
                )
            tasks = {
                f"{prefix}_{evaluation}_f_{key}": (evaluation, key, simulation)
                for key, simulation in followups.items()
            }
            if set(tasks) & set(second):
                raise RuntimeError(
                    f"{evaluation}: follow-up simulations would share a task name"
                )
            # Tidy3D's own offline checks, before any follow-up of this evaluation
            # is sent.
            assert_uploadable(followups)
            assert_charge_tolerance(followups)
            built = build_jobs({task: item[2] for task, item in tasks.items()})
        except Exception as exc:  # noqa: BLE001
            outcome["error"] = exc
            continue
        second.update(tasks)
        jobs.update(built)
    try:
        stage2 = run_cloud_jobs(
            args,
            reservation,
            {task: item[2] for task, item in second.items()},
            folder / "followup",
            {"started": True},
            jobs=jobs,
        )
    except HarnessError as exc:
        # The first stage already ran: a stop now fails the evaluations it touches.
        for evaluation, _, _ in second.values():
            outcomes[evaluation]["error"] = RuntimeError(str(exc))
        return
    for task, (evaluation, key, _) in second.items():
        entry = stage2[task]
        outcome = outcomes[evaluation]
        outcome["followup"][key] = entry
        if entry["error"] and not outcome["error"]:
            outcome["error"] = entry["error"]


def manifest_entry(outcome: dict) -> dict:
    stage1 = outcome["stage1"]
    first = next(iter(stage1.values()), {})
    return {
        "task_id": first.get("task_id"),
        "single": outcome["single"],
        "stage1": {
            key: str(entry["path"]) for key, entry in stage1.items() if entry["path"]
        },
        "followup": {
            key: str(entry["path"])
            for key, entry in outcome["followup"].items()
            if entry["path"]
        },
        "error": (
            None
            if outcome["error"] is None
            else f"{type(outcome['error']).__name__}: {outcome['error']}"[:500]
        ),
    }


def write_manifest(reservation: dict, evaluations: dict, **extra) -> None:
    path = manifest_path(reservation["id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "reservation_id": reservation["id"],
        "kind": reservation["kind"],
        **extra,
        "evaluations": evaluations,
    }
    # Keep the factory order of the simulations: evaluate() and the maps rely on it.
    write_text_atomic(path, json.dumps(record, indent=2) + "\n")


def write_primary_attempt_log(
    args,
    reservation: dict,
    *,
    wall_time: float,
    metric: float | None = None,
    auxiliary: dict | None = None,
    crashed: bool,
) -> None:
    """Atomically replace run.log with one identity-bound primary attempt."""
    lines = [
        ATTEMPT_MARKER,
        f"run_id: {args.run_id}",
        f"experiment: {args.experiment}",
        f"kind: {reservation['kind']}",
        f"reservation_id: {reservation['id']}",
        f"primary_design_sha256: {reservation['primary_design_sha256']}",
    ]
    if crashed:
        lines.append(f"CRASH after {wall_time:.1f}s")
    else:
        lines.append("=== Results ===")
        for key, value in (auxiliary or {}).items():
            safe_value = str(value).replace("\n", " ")
            lines.append(f"{key}: {safe_value}")
        lines.extend((f"metric: {metric}", f"wall_time_s: {wall_time:.1f}"))
    RUN_LOG.parent.mkdir(parents=True, exist_ok=True)
    temporary = RUN_LOG.with_suffix(".log.tmp")
    temporary.write_text("\n".join(lines) + "\n", encoding="utf-8")
    temporary.replace(RUN_LOG)


def clear_attempt_images(experiment: int) -> None:
    """A failed attempt must not leave an earlier attempt's map looking like its own."""
    (OUTPUT / "field.png").unlink(missing_ok=True)
    (MAPS / f"experiment-{experiment}.png").unlink(missing_ok=True)
    (MAPS / f"experiment-{experiment}.json").unlink(missing_ok=True)


def finish_primary(args, reservation: dict, start: float, value) -> tuple:
    metric, auxiliary = primary_metric(value)
    write_primary_attempt_log(
        args,
        reservation,
        wall_time=time.monotonic() - start,
        metric=metric,
        auxiliary=auxiliary,
        crashed=False,
    )
    return metric, auxiliary


def print_results(metric: float, auxiliary: dict) -> None:
    print("=== Results ===")
    for key, value in auxiliary.items():
        print(f"{key}: {value}")
    print(f"metric: {metric}")


def run_primary(args) -> None:
    disable_local_result_cache()
    # Held until run.log is written: a retry or log started meanwhile stops at once,
    # before it reserves anything.
    with attempt_lock():
        primary_attempt(args)


def primary_attempt(args) -> None:
    kind = "retry" if args.retry else "primary"
    reservation = reserve_jobs(
        run_id=args.run_id,
        experiment=args.experiment,
        kind=kind,
        count=1,
    )
    print(
        f"Reserved {reservation['count']} cloud job"
        f"{'' if reservation['count'] == 1 else 's'} as reservation "
        f"{reservation['id']} ({kind})."
    )
    start = time.monotonic()
    try:
        clear_attempt_images(args.experiment)
        design = load_design_module()
        simulations, single = named_simulations(design.create_simulation(), name=kind)
        if (
            evaluation_fingerprint(simulations, single=single)
            != reservation["primary_sha256"]
        ):
            raise HarnessError(
                "create_simulation() returned other simulations than the ones check.py "
                "checked; make it return the same simulations on every call (for "
                "example, do not iterate over a set), then run scripts/check.py again"
            )
        assert_execution_matches_reservation(reservation)
        outcome = run_evaluations(
            args, reservation, design, {kind: (simulations, single)}
        )[kind]
        if outcome["error"] is not None:
            raise outcome["error"]
        metric, auxiliary = finish_primary(args, reservation, start, outcome["value"])
    except Exception:
        write_primary_attempt_log(
            args,
            reservation,
            wall_time=time.monotonic() - start,
            crashed=True,
        )
        raise
    print_results(metric, auxiliary)
    save_maps(
        simulations,
        stage_value(outcome["stage1"], single=single),
        {key: entry["data"] for key, entry in outcome["followup"].items()},
        experiment=args.experiment,
    )


def load_result(path: str):
    return Tidy3dStubData.postprocess(path, lazy=False)


def run_promotion(args) -> None:
    """Use an exploration candidate's saved results as the primary attempt: no cloud job."""
    with attempt_lock():
        promotion_attempt(args)


def promotion_attempt(args) -> None:
    reservation = reserve_promotion(
        run_id=args.run_id, experiment=args.experiment, candidate=args.promote
    )
    source = reservation["promoted_from"]
    entry = source["result"]
    print(
        f"Reserved the primary slot {reservation['id']} for candidate "
        f"{source['candidate']} (0 new cloud jobs)."
    )
    start = time.monotonic()
    try:
        clear_attempt_images(args.experiment)
        design = load_design_module()
        simulations, single = named_simulations(
            design.create_simulation(), name="primary"
        )
        assert_execution_matches_reservation(reservation)
        if (
            evaluation_fingerprint(simulations, single=single)
            != source["candidate_sha256"]
        ):
            raise HarnessError(
                f"create_simulation() is not exactly candidate {source['candidate']}"
            )
        stage1 = {key: load_result(path) for key, path in entry["stage1"].items()}
        results = next(iter(stage1.values())) if entry["single"] else stage1
        followup = {key: load_result(path) for key, path in entry["followup"].items()}
        value = call_evaluate(design, results, followup)
        metric, auxiliary = finish_primary(args, reservation, start, value)
        write_manifest(
            reservation, {"primary": entry}, promoted_from=source["reservation_id"]
        )
    except Exception:
        write_primary_attempt_log(
            args,
            reservation,
            wall_time=time.monotonic() - start,
            crashed=True,
        )
        raise
    print_results(metric, auxiliary)
    print(
        f"promoted: candidate {source['candidate']} (task {source['task_id']}), "
        "0 new cloud jobs"
    )
    save_maps(simulations, results, followup, experiment=args.experiment)


def run_exploration(args) -> None:
    disable_local_result_cache()
    if args.retry:
        raise HarnessError("--retry is valid only for a primary run")
    if args.candidates is None or args.candidates <= 0:
        raise HarnessError("Exploration requires a positive --candidates count")
    # Held until the candidates' rows are saved: a primary or promotion started
    # meanwhile stops at once, so it never runs a design that is still being scored.
    with attempt_lock():
        exploration_attempt(args)


def exploration_attempt(args) -> None:
    reservation = reserve_jobs(
        run_id=args.run_id,
        experiment=args.experiment,
        kind="exploration",
        count=args.candidates,
    )
    print(
        f"Reserved {reservation['count']} cloud jobs as reservation "
        f"{reservation['id']} ({args.candidates} exploration candidates)."
    )
    design = load_design_module()
    candidates = design.create_exploration_simulations()
    if not isinstance(candidates, dict) or not candidates:
        raise HarnessError("Exploration factory must return a non-empty dictionary")
    evaluations = {
        name: named_simulations(value, name=name) for name, value in candidates.items()
    }
    fingerprints = {
        name: evaluation_fingerprint(simulations, single=single)
        for name, (simulations, single) in evaluations.items()
    }
    if fingerprints != reservation.get("candidate_sha256"):
        raise HarnessError(
            "Exploration candidates differ from the ones check.py validated and the "
            "reservation recorded; the exploration factory must be deterministic"
        )
    # check.py checked exactly these candidates: their fingerprints match its evidence.
    assert_execution_matches_reservation(reservation)
    outcomes = run_evaluations(args, reservation, design, evaluations)
    print("=== Exploration Results ===")
    rows = []
    for name, outcome in outcomes.items():
        task_id = manifest_entry(outcome)["task_id"] or "NA"
        try:
            if outcome["error"] is not None:
                raise outcome["error"]
            metric, _ = primary_metric(outcome["value"])
        # One failed candidate must not hide the other candidates' results.
        except Exception as exc:  # noqa: BLE001
            rows.append(
                f"{args.experiment}\t{name}\t{task_id}\tNA\terror: {type(exc).__name__}\n"
            )
            print(f"{name}: evaluation failed ({type(exc).__name__}: {exc})")
            continue
        rows.append(f"{args.experiment}\t{name}\t{task_id}\t{metric:.6f}\tok\n")
        print(f"{name}: {metric}")
    append_exploration_rows(rows)


def run_estimate(args) -> None:
    """Print the FlexCredit estimate of each first-stage job of the checked baseline.

    The dry estimate before the budget question: it uploads each job as a draft task,
    starts none and reserves no budget, so it costs nothing. A heat or charge job gets
    no estimate here, because its solve can be estimated only after its billed mesh
    step; neither does a follow-up stage, which exists only after real results.
    """
    disable_local_result_cache()
    evidence = read_check_evidence(experiment=0)
    design = load_design_module()
    simulations, single = named_simulations(design.create_simulation(), name="baseline")
    if evaluation_fingerprint(simulations, single=single) != evidence.get(
        "primary_sha256"
    ):
        raise HarnessError(
            "create_simulation() returned other simulations than the ones check.py "
            "checked; run scripts/check.py 0 again"
        )
    for name, simulation in simulations.items():
        job = web.Job(
            simulation=simulation,
            task_name=f"autodesign_{args.run_id}_estimate_{name}",
            verbose=False,
        )
        if job.is_multi_step:
            print(
                f"estimate[{name}]: none before its billed mesh step "
                "(a heat or charge job)"
            )
            continue
        maximum, typical, error = estimate_next_step(job)
        if maximum is None and typical is None:
            cause = "" if error is None else f" ({type(error).__name__}: {error})"
            print(f"estimate[{name}]: not available{cause}")
            continue
        parts = [] if maximum is None else [f"up to {maximum:.6g}"]
        if typical is not None:
            parts.append(f"typically {typical:.6g}")
        print(
            f"estimate[{name}]: {', '.join(parts)} FlexCredits (draft task, not started)"
        )
    if has_followup(design):
        print(
            f"The {FOLLOWUP_FACTORY}() simulations have no estimate before the first "
            "stage ran."
        )
    print("No job started and no budget was reserved.")


def append_exploration_rows(rows: list[str]) -> None:
    """Atomically add one row per exploration candidate to output/exploration.tsv."""
    path = OUTPUT / "exploration.tsv"
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = (
        path.read_text(encoding="utf-8") if path.is_file() else EXPLORATION_HEADER
    )
    temporary = path.with_suffix(".tsv.tmp")
    temporary.write_text(existing + "".join(rows), encoding="utf-8")
    temporary.replace(path)
    print(f"Saved {path}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--experiment", type=int)
    # "costs" submits nothing: it fills in and prints the run's billed FlexCredits.
    # "estimate" starts nothing: it prints the baseline jobs' estimates before approval.
    parser.add_argument(
        "--kind",
        choices=("primary", "exploration", "costs", "estimate"),
        required=True,
    )
    parser.add_argument("--retry", action="store_true")
    # The number of exploration candidates that check.py printed; each candidate is
    # one evaluation of the approved cloud jobs per evaluation.
    parser.add_argument("--candidates", type=int)
    # Reuse a checked exploration candidate's result as the primary attempt.
    parser.add_argument("--promote", metavar="CANDIDATE")
    return parser


DEFAULT_CLOUD_ENDPOINT = "https://tidy3d-api.simulation.cloud"
# Proxy ports when the proxy URL names none, as the HTTP client that Tidy3D uses assumes.
PROXY_DEFAULT_PORTS = {
    "https": 443,
    "socks4": 1080,
    "socks4a": 1080,
    "socks5": 1080,
    "socks5h": 1080,
}


def cloud_endpoint() -> str:
    """Return the Tidy3D web API endpoint this environment submits to."""
    try:
        from tidy3d import config

        endpoint = getattr(config.web, "api_endpoint", None)
    except Exception:  # noqa: BLE001 - an older configuration layout has no `config.web`
        endpoint = None
    return str(endpoint or DEFAULT_CLOUD_ENDPOINT)


def service_address(endpoint: str) -> tuple[str, int] | None:
    """The host and port of the Tidy3D web API endpoint."""
    parsed = urlsplit(endpoint)
    if not parsed.hostname:
        return None
    return parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80)


def proxy_for(endpoint: str) -> SplitResult | None:
    """The proxy a submission goes through, or None for a direct connection.

    Uses the proxy settings that Tidy3D's HTTP client reads (the *_proxy variables, and
    the system settings on Windows and macOS), including the hosts that bypass a proxy.
    """
    parsed = urlsplit(endpoint)
    proxies = urllib.request.getproxies()
    proxy = proxies.get(parsed.scheme) or proxies.get("all")
    if not proxy or not parsed.hostname or urllib.request.proxy_bypass(parsed.hostname):
        return None
    proxied = urlsplit(proxy if "://" in proxy else f"http://{proxy}")
    return proxied if proxied.hostname else None


def open_tunnel(proxy: SplitResult, host: str, port: int, timeout: float) -> None:
    """Ask a plain HTTP proxy for a tunnel to the service, as an HTTPS request through it does.

    Raises OSError when the proxy cannot be reached or refuses the tunnel, for example a
    sandbox proxy that allows only some hosts ("Tunnel connection failed: 403 Forbidden").
    Only for an http:// proxy: the request goes to it in plain text.
    """
    proxy_port = proxy.port or PROXY_DEFAULT_PORTS.get(proxy.scheme, 80)
    connection = http.client.HTTPConnection(proxy.hostname, proxy_port, timeout=timeout)
    headers = {}
    if proxy.username:
        credentials = f"{unquote(proxy.username)}:{unquote(proxy.password or '')}"
        token = base64.b64encode(credentials.encode()).decode()
        headers["Proxy-Authorization"] = f"Basic {token}"
    connection.set_tunnel(host, port, headers=headers)
    try:
        connection.connect()
    finally:
        connection.close()


def require_cloud_reachable(timeout: float = 5.0) -> None:
    """Stop before any job is reserved when the Tidy3D service cannot be reached.

    A reservation is consumed even when the submission fails, so a sandbox without network
    access (Codex's default) used to cost one approved job although nothing ran. Behind an
    http:// proxy the check asks the proxy for a tunnel to the service, so a proxy that is
    down, or that refuses the service, stops the run here too. Behind an https:// or a
    SOCKS proxy it connects to the proxy only: an https:// proxy expects TLS to itself
    before the tunnel request, with the certificates that Tidy3D's own client trusts.
    """
    endpoint = cloud_endpoint()
    service = service_address(endpoint)
    if service is None:
        return
    proxy = proxy_for(endpoint)
    try:
        if proxy is None:
            target = f"the Tidy3D service at {service[0]}:{service[1]}"
            with socket.create_connection(service, timeout=timeout):
                pass
        else:
            proxy_port = proxy.port or PROXY_DEFAULT_PORTS.get(proxy.scheme, 80)
            target = (
                f"the Tidy3D service at {service[0]}:{service[1]} through the proxy "
                f"at {proxy.hostname}:{proxy_port}"
            )
            if proxy.scheme == "http":
                open_tunnel(proxy, *service, timeout)
            else:
                with socket.create_connection(
                    (proxy.hostname, proxy_port), timeout=timeout
                ):
                    pass
    except OSError as exc:
        message = (
            f"cannot reach {target} ({exc}). No job was reserved. If this runs in a "
            "sandbox without network access, run the same command again with network "
            "access."
        )
        raise HarnessError(message) from exc


def main() -> int:
    args = build_parser().parse_args()
    start = time.monotonic()
    try:
        if args.kind == "costs":
            report_cloud_cost(args.run_id)
            return 0
        if args.kind == "estimate":
            require_cloud_reachable()
            run_estimate(args)
            return 0
        if args.experiment is None:
            raise HarnessError(
                "--experiment is required for a primary or exploration run"
            )
        if args.kind == "primary":
            if args.candidates is not None:
                raise HarnessError("--candidates is valid only for an exploration run")
            if args.promote and args.retry:
                raise HarnessError("--promote and --retry cannot be combined")
            if args.promote:
                run_promotion(args)
            else:
                require_cloud_reachable()
                run_primary(args)
        else:
            if args.promote:
                raise HarnessError("--promote is valid only for a primary run")
            require_cloud_reachable()
            run_exploration(args)
        print(f"wall_time_s: {time.monotonic() - start:.1f}")
    except HarnessError as exc:
        print(f"STOP before cloud execution: {exc}", file=sys.stderr)
        return 2
    # Convert any runtime failure into the harness crash marker.
    except Exception:  # noqa: BLE001
        print(f"CRASH after {time.monotonic() - start:.1f}s", file=sys.stderr)
        traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
