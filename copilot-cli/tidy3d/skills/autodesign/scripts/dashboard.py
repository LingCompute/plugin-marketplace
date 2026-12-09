"""Build the autodesign progress dashboard from the run's saved files.

dashboard.qmd prints render(). A render reads saved files only: run_state.json,
cloud_jobs.json, program.md, the design snapshots, and the map images that
simulate.py saves after each primary attempt. It never imports design.py,
Tidy3D, or the cloud API, so rendering cannot start cloud work, and it loads no
result file.

The page is built from dashboard_style.py, the same building blocks as other
Tidy3D result dashboards: a quiet reading page in the Tidy3D viewers' colours,
and a timeline over the experiments that the report panel can drive.
"""

from __future__ import annotations

import base64
import json
import re
from pathlib import Path

import dashboard_style as ds
from orchestrate import (
    CLOUD_JOBS,
    DESIGN_SNAPSHOTS,
    MAPS,
    PROGRAM,
    STATE,
    read_manifest,
)

MAX_POINT_LABELS = 12
STATUS_LABELS = {
    "initialized": ("Waiting for budget approval", "waiting"),
    "approved": ("Running", "running"),
    "complete": ("Complete", "done"),
}
STEP_STATES = {"KEPT": "kept", "DISCARDED": "discarded", "CRASH": "crashed"}
PROGRAM_FIELD = re.compile(r"^- (Device|Primary metric): `([^`]*)`\s*$", re.MULTILINE)


def read_json(path: Path) -> dict | None:
    """Read a JSON object, or None when it is missing or unreadable."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def number(value) -> str:
    return "no metric" if value is None else f"{value:.6g}"


def short(value) -> str:
    """A metric for labels: three decimals for small values, else four digits."""
    if value is None:
        return "–"
    return f"{value:.3f}" if abs(value) < 10 else f"{value:.4g}"


def program_fields() -> dict[str, str]:
    """The device and primary-metric lines of program.md, when they are filled in."""
    try:
        source = PROGRAM.read_text(encoding="utf-8")
    except OSError:
        return {}
    return {
        name: value
        for name, value in PROGRAM_FIELD.findall(source)
        if value and "REPLACE" not in value
    }


def run_jobs(state: dict) -> list[dict]:
    """The cloud jobs recorded for this run, from output/cloud_jobs.json."""
    jobs = read_json(CLOUD_JOBS) or {}
    return [
        job
        for job in jobs.values()
        if isinstance(job, dict) and job.get("run_id") == state.get("run_id")
    ]


def billed(jobs: list[dict]) -> tuple[float, int]:
    """Billed FlexCredits, and how many jobs have a billed figure yet."""
    figures = [
        job["billed_flexcredits"]
        for job in jobs
        if job.get("billed_flexcredits") is not None
    ]
    return sum(figures), len(figures)


def flexcredit_text(jobs: list[dict]) -> str:
    total, count = billed(jobs)
    return f"FlexCredits billed {total:.6g} ({count} of {len(jobs)} tasks billed)"


def job_count(jobs: list[dict]) -> int:
    """Cloud jobs, not tasks: a heat or charge job runs a mesh task and a solve task."""
    return len({(job.get("reservation_id"), job.get("name")) for job in jobs})


def results_text(outcome: dict) -> str:
    """The other numbers evaluate() returned, such as the parts of a combined metric."""
    results = outcome.get("results") or {}
    return " · ".join(f"{key} {value:.4g}" for key, value in results.items())


def outcomes(state: dict) -> list[tuple[int, dict]]:
    """Logged experiments in order, each with its persisted outcome."""
    recorded = state.get("experiment_outcomes", {})
    return [
        (experiment, recorded[str(experiment)])
        for experiment in state.get("logged_experiments", [])
        if str(experiment) in recorded
    ]


def parents(rows: list[tuple[int, dict]]) -> dict[int, int | None]:
    """The design each experiment started from: the best experiment logged before it.

    After every log the harness restores design.py to the best design so far, so
    the next experiment edits that one. Before any experiment is kept, that is the
    approved baseline, which the first experiment ran: a crashed first experiment
    still leaves its design as the start of the next one.
    """
    best = None
    first = None
    result = {}
    for experiment, outcome in rows:
        result[experiment] = best if best is not None else first
        if first is None:
            first = experiment
        if outcome.get("status") == "KEPT":
            best = experiment
    return result


def header(state: dict, rows: list[tuple[int, dict]], jobs: list[dict]) -> str:
    fields = program_fields()
    run_id = state.get("run_id")
    status, kind = STATUS_LABELS.get(
        state.get("status"), (str(state.get("status", "unknown")), "running")
    )
    best = state.get("best_metric")
    best_experiment = state.get("best_experiment")
    baseline = rows[0][1].get("metric") if rows else None
    gain = ""
    if best is not None and baseline is not None and best_experiment != 1:
        gain = f"{best - baseline:+.3g} vs baseline"
    budget = state.get("experiment_budget")
    jobs_budget = state.get("total_cloud_job_budget")
    reserved = state.get("reserved_total", 0)
    total, count = billed(jobs)
    stats = [
        (
            short(best),
            (
                f"Best · exp {best_experiment:02d}"
                if best is not None and isinstance(best_experiment, int)
                else "Best"
            ),
            True,
            gain,
        ),
        (
            f"{len(rows)} / {budget}",
            "Experiments",
            False,
            "done / budget",
            len(rows) / budget if budget else None,
        ),
        (
            f"{reserved} / {jobs_budget}",
            "Cloud jobs",
            False,
            "used / approved",
            reserved / jobs_budget if jobs_budget else None,
        ),
        (
            f"{total:.3g}",
            "FlexCredits billed",
            False,
            f"{count} of {len(jobs)} tasks billed",
        ),
    ]
    best_path = None
    for experiment, outcome in rows:
        if experiment == best_experiment:
            best_path = result_path(state, experiment, outcome)
    return ds.header(
        f"Autodesign progress · Run {run_id}",
        fields.get("Device") or f"Run {run_id}",
        stats,
        status=status,
        status_kind=kind,
        open_path=best_path,
        open_label="Best result",
    )


def tooltip(experiment: int, outcome: dict, jobs: list[dict]) -> str:
    lines = [
        f"Experiment {experiment}: {number(outcome.get('metric'))}, "
        f"{outcome.get('status')}",
        f"Hypothesis: {outcome.get('hypothesis', '')}",
        f"Lesson: {outcome.get('lesson', '')}",
    ]
    if results_text(outcome):
        lines.append(f"Results: {results_text(outcome)}")
    lines.append(flexcredit_text(jobs))
    return "\n".join(lines)


def chart(state: dict, rows: list[tuple[int, dict]], jobs: list[dict]) -> str:
    """The metric against the experiment, with the best result so far as a step line."""
    metric_name = program_fields().get("Primary metric")
    caption = f"{metric_name} · higher is better" if metric_name else "Higher is better"
    if not any(o.get("metric") is not None for _, o in rows):
        return ds.card("Metric by experiment", caption, ds.empty_text("No metric yet."))
    budget = max(int(state.get("experiment_budget") or 1), rows[-1][0])
    by_experiment = {}
    for job in jobs:
        by_experiment.setdefault(job.get("experiment"), []).append(job)
    best_experiment = state.get("best_experiment")
    labels = len(rows) <= MAX_POINT_LABELS
    best, best_x, best_y = None, [], []
    for experiment, outcome in rows:
        if outcome.get("status") == "KEPT" and outcome.get("metric") is not None:
            best = outcome["metric"]
        if best is not None:
            best_x.append(experiment)
            best_y.append(best)
    kinds = []
    for experiment, outcome in rows:
        if experiment == best_experiment:
            kinds.append("best")
        elif outcome.get("status") == "KEPT":
            kinds.append("filled")
        else:
            kinds.append("open")
    series = []
    if best_x:
        series.append(
            {
                "name": "Best so far",
                "x": best_x,
                "y": best_y,
                "shape": "hv",
                "color": ds.COLORS[0],
            }
        )
    series.append(
        {
            "name": "Experiments",
            "color": ds.COLORS[0],
            "x": [experiment for experiment, _ in rows],
            "y": [outcome.get("metric") for _, outcome in rows],
            "line": False,
            "legend": False,
            "steps": [experiment for experiment, _ in rows],
            "kinds": kinds,
            "labels": [
                (
                    short(outcome.get("metric"))
                    if outcome.get("metric") is not None
                    and (labels or experiment == best_experiment)
                    else None
                )
                for experiment, outcome in rows
            ],
            "tips": [
                tooltip(experiment, outcome, by_experiment.get(experiment, []))
                for experiment, outcome in rows
            ],
        }
    )
    keys = [("Kept", "filled"), ("Discarded", "open")]
    if any(o.get("metric") is None for _, o in rows):
        keys.append(("Crashed", "cross"))
    body = ds.line_chart(
        series,
        "Experiment",
        x_integer=True,
        x_range=(0.6, budget + 0.4),
        y_label="Metric",
    )
    return ds.card("Metric by experiment", caption, body, series, keys)


def design_change(experiment: int, parent: int | None) -> str:
    """What changed in design.py since the design this experiment started from."""
    if parent is None:
        return ds.block(
            "What changed",
            ds.empty_text("Baseline design. There is nothing to compare yet."),
        )
    try:
        before = (DESIGN_SNAPSHOTS / f"experiment-{parent}.py").read_text(
            encoding="utf-8"
        )
        after = (DESIGN_SNAPSHOTS / f"experiment-{experiment}.py").read_text(
            encoding="utf-8"
        )
    except OSError:
        return ds.block("What changed", ds.empty_text("No design snapshot saved."))
    note = f"from experiment {parent:02d}"
    diff = ds.code_diff(before, after)
    if not diff:
        return ds.block(
            "What changed",
            ds.empty_text(f"Same design as experiment {parent:02d}."),
            note,
        )
    return ds.block("What changed", diff, note)


def result_path(state: dict, experiment: int, outcome: dict) -> str | None:
    """The saved first-stage result of a logged experiment's attempt, if it exists.

    simulate.py lists each reservation's result files in a manifest; a promoted
    primary lists the explored candidate's files.
    """
    reservation_id = outcome.get("reservation_id")
    kinds = {
        reservation.get("id"): reservation.get("kind")
        for reservation in state.get("reservations", [])
    }
    if kinds.get(reservation_id) not in {"primary", "retry"}:
        return None
    for entry in (read_manifest(reservation_id).get("evaluations") or {}).values():
        for path in (entry.get("stage1") or {}).values():
            if Path(path).is_file():
                return Path(path).as_posix()
    return None


def map_image(experiment: int) -> str | None:
    """The experiment's saved map image as an inline data URI."""
    try:
        data = (MAPS / f"experiment-{experiment}.png").read_bytes()
    except OSError:
        return None
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def map_caption(experiment: int) -> str:
    """What the experiment's map shows, as simulate.py saved it."""
    saved = read_json(MAPS / f"experiment-{experiment}.json") or {}
    caption = saved.get("caption")
    if isinstance(caption, str) and caption:
        return f"Experiment {experiment}: {caption}"
    return f"Experiment {experiment}: setup and result maps"


def promotion(state: dict, outcome: dict) -> dict | None:
    for reservation in state.get("reservations", []):
        if reservation.get("id") == outcome.get("reservation_id"):
            return reservation.get("promoted_from")
    return None


def step_section(
    state: dict,
    experiment: int,
    outcome: dict,
    *,
    parent: int | None,
    jobs: list[dict],
    selected: bool,
) -> str:
    status = str(outcome.get("status", ""))
    is_best = experiment == state.get("best_experiment")
    state_name = STEP_STATES.get(status, "neutral")
    tags = [
        ds.tag(
            state_name.capitalize() if state_name != "neutral" else status, state_name
        )
    ]
    if is_best:
        tags.append(ds.tag("Best", "best"))
    details = [
        "Baseline" if parent is None else f"From experiment {parent:02d}",
    ]
    source = promotion(state, outcome)
    if source:
        details.append(
            f"Primary reused explored candidate {source.get('candidate')} "
            "(no new cloud job)"
        )
    count = job_count(jobs)
    details.append(f"{count} cloud job" + ("" if count == 1 else "s"))
    details.append(flexcredit_text(jobs))
    image = map_image(experiment)
    picture = (
        ds.empty_text("No map saved for this experiment.")
        if image is None
        else ds.image(image, map_caption(experiment))
    )
    notes = [
        ("Hypothesis", outcome.get("hypothesis", "")),
        ("Lesson", outcome.get("lesson", "")),
    ]
    if results_text(outcome):
        notes.insert(0, ("Results", results_text(outcome)))
    body = (
        ds.media(picture, result_path(state, experiment, outcome))
        + ds.notes(notes)
        + design_change(experiment, parent)
    )
    return ds.step_card(
        experiment,
        f"Experiment {experiment:02d}",
        body,
        tags=tags,
        value=number(outcome.get("metric")),
        value_label="Metric",
        meta=" · ".join(details),
        selected=selected,
        accent=is_best,
    )


def timeline(rows: list[tuple[int, dict]]) -> str:
    return ds.timeline(
        [
            {
                "step": experiment,
                "label": f"{experiment:02d}",
                "value": short(outcome.get("metric")),
                "state": STEP_STATES.get(outcome.get("status")),
            }
            for experiment, outcome in rows
        ],
        "Experiments",
        "Choose one to see its map, notes and design change",
    )


def render() -> str:
    """The whole dashboard as one raw HTML block for dashboard.qmd to print."""
    state = read_json(STATE)
    if state is None:
        return ds.page(
            [
                ds.header("Autodesign progress", "Autodesign progress", []),
                ds.empty("The run has not started yet."),
            ]
        )
    rows = outcomes(state)
    jobs = run_jobs(state)
    parts = [header(state, rows, jobs)]
    if not rows:
        parts.append(ds.empty("No finished experiment yet."))
        return ds.page(parts)
    by_experiment = {}
    for job in jobs:
        by_experiment.setdefault(job.get("experiment"), []).append(job)
    parent_of = parents(rows)
    parts.append(chart(state, rows, jobs))
    parts.append(timeline(rows))
    for index, (experiment, outcome) in enumerate(rows):
        parts.append(
            step_section(
                state,
                experiment,
                outcome,
                parent=parent_of[experiment],
                jobs=by_experiment.get(experiment, []),
                selected=index == len(rows) - 1,
            )
        )
    return ds.page(parts)
