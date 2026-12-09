"""Run every offline check for one experiment before any cloud reservation.

First checks that evaluate() and any follow-up factory accept the calls that
simulate.py makes only after cloud jobs ran. Then checks the primary design
(Tidy3D's own pre-upload validation, the rel_tol of every charge simulation and,
with a follow-up stage, of the module-level charge tolerances it will use, the
DRC rules and the preview) and runs the exploration factory offline to check each
candidate the same way and record its fingerprint. It also records how many
first-stage simulations one evaluation runs and whether the design has a
follow-up stage, so the reservation can hold the approved cloud jobs per
evaluation. This process never loads tidy3d.web, so project code runs here
without cloud access; simulate.py later reserves exactly the candidates recorded
here.
"""

from __future__ import annotations

import argparse
import inspect
import json

import tidy3d as td
from drc import (
    OUTPUT,
    assert_charge_tolerance,
    assert_drc_clean,
    assert_module_charge_tolerance,
    assert_uploadable,
    check_primary_drc,
    evaluation_fingerprint,
    has_followup,
    load_design_module,
    named_simulations,
    planar_field_monitor,
)
from orchestrate import (
    CHECK_STATE,
    DESIGN,
    FOLLOWUP_FACTORY,
    PROGRAM,
    HarnessError,
    file_sha256,
    primary_design_sha256,
    read_program_contract,
)
from preview import render_preview


def check_followup_signature(design) -> None:
    """A follow-up factory must take the first-stage results as its only argument.

    simulate.py calls create_followup_simulations(results) after the first-stage
    jobs ran and were billed. A factory that cannot take that call, or a value of
    that name that is not a function, would fail every evaluation only then.
    """
    if not hasattr(design, FOLLOWUP_FACTORY):
        return
    factory = getattr(design, FOLLOWUP_FACTORY)
    if not callable(factory):
        raise RuntimeError(
            f"{FOLLOWUP_FACTORY} in design.py is a {type(factory).__name__}, not a "
            f"function: define {FOLLOWUP_FACTORY}(results) for a follow-up stage, "
            "or remove the name for a design without one"
        )
    try:
        inspect.signature(factory).bind(None)
    except (TypeError, ValueError) as exc:
        raise RuntimeError(
            f"{FOLLOWUP_FACTORY}() must take the first-stage results as its only "
            f"argument, because simulate.py calls {FOLLOWUP_FACTORY}(results): {exc}"
        ) from exc


def check_evaluate_signature(design) -> None:
    """evaluate() takes the follow-up results exactly when a follow-up stage exists.

    simulate.py calls evaluate(results, followup_results) with a follow-up stage and
    evaluate(results) without one; a mismatch would fail every evaluation only after
    its cloud jobs ran.
    """
    evaluate = getattr(design, "evaluate", None)
    if not callable(evaluate):
        raise RuntimeError("design.py must define evaluate()")
    signature = inspect.signature(evaluate)
    arguments = (None, None) if has_followup(design) else (None,)
    try:
        signature.bind(*arguments)
    except TypeError as exc:
        expected = (
            "(results, followup_results), because design.py defines "
            f"{FOLLOWUP_FACTORY}()"
            if has_followup(design)
            else f"(results) alone, because design.py has no {FOLLOWUP_FACTORY}()"
        )
        raise RuntimeError(f"evaluate() must accept {expected}: {exc}") from exc


def warn_without_field_maps(simulations: dict) -> None:
    for key, simulation in simulations.items():
        if isinstance(simulation, td.Simulation) and not planar_field_monitor(
            simulation
        ):
            print(
                f"WARNING: {key} has no planar FieldMonitor (field_xy); the dashboard "
                "map will show its permittivity only"
            )


def check_candidates(design, *, experiment: int, shape: tuple) -> dict[str, str]:
    """Check every exploration candidate and return its evaluation fingerprint."""
    candidates = design.create_exploration_simulations()
    if not isinstance(candidates, dict):
        raise RuntimeError("create_exploration_simulations() must return a dictionary")
    fingerprints = {}
    # simulate.py names each cloud task after its candidate and, for a dictionary,
    # its key; two equal names would collide after the budget is reserved.
    task_names: set[str] = set()
    for index, (name, value) in enumerate(candidates.items(), start=1):
        if not isinstance(name, str) or not name:
            raise RuntimeError("Exploration candidate names must be non-empty strings")
        try:
            simulations, single = named_simulations(value, name=name)
            if (single, None if single else list(simulations)) != shape:
                raise RuntimeError(
                    "it must have the primary design's form: one simulation, or a "
                    "dictionary with the same keys in the same order"
                )
            names = {name} if single else {f"{name}_{key}" for key in simulations}
            if names & task_names:
                raise RuntimeError(
                    "its cloud task names would repeat another candidate's: rename it"
                )
            task_names |= names
            assert_uploadable(simulations)
            assert_charge_tolerance(simulations)
            assert_drc_clean(
                simulations,
                design=design,
                gds_stem=OUTPUT
                / "exploration_drc"
                / f"experiment-{experiment}-candidate-{index}",
            )
        except RuntimeError as exc:
            raise RuntimeError(f"Exploration candidate {name} failed: {exc}") from exc
        fingerprints[name] = evaluation_fingerprint(simulations, single=single)
    return fingerprints


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", type=int)
    args = parser.parse_args()
    OUTPUT.mkdir(exist_ok=True)
    # Stale evidence must never vouch for a design that failed this run.
    CHECK_STATE.unlink(missing_ok=True)
    design = load_design_module()
    # simulate.py makes these calls only after cloud jobs ran: a call that cannot
    # work must stop here, before any budget is reserved.
    try:
        check_followup_signature(design)
        check_evaluate_signature(design)
    except RuntimeError as exc:
        print(f"CHECK FAILED: {exc}")
        return 1
    simulations, single = named_simulations(design.create_simulation(), name="primary")
    assert_uploadable(simulations)
    try:
        assert_charge_tolerance(simulations)
        # The follow-up simulations exist only after the paid first stage.
        if has_followup(design):
            assert_module_charge_tolerance(design)
    except RuntimeError as exc:
        print(f"CHECK FAILED: {exc}")
        return 1
    warn_without_field_maps(simulations)
    if not check_primary_drc(simulations, design=design, experiment=args.experiment):
        return 1
    render_preview(simulations, experiment=args.experiment)
    try:
        candidates = check_candidates(
            design,
            experiment=args.experiment,
            shape=(single, None if single else list(simulations)),
        )
    except RuntimeError as exc:
        print(f"EXPLORATION CHECK FAILED: {exc}")
        return 1
    # Budget approval reads program.md's run contract; a format it refuses must show
    # here, before the user reviews the program, not after.
    program_text = PROGRAM.read_text(encoding="utf-8") if PROGRAM.is_file() else ""
    if not program_text or "[REPLACE:" in program_text:
        print(
            "program.md is not resolved yet: after you resolve it, run "
            "scripts/orchestrate.py check-program"
        )
    else:
        try:
            read_program_contract()
        except HarnessError as exc:
            print(f"PROGRAM CHECK FAILED: {exc}")
            return 1
    followup = has_followup(design)
    CHECK_STATE.write_text(
        json.dumps(
            {
                "experiment": args.experiment,
                "design_sha256": file_sha256(DESIGN),
                "primary_design_sha256": primary_design_sha256(),
                "primary_sha256": evaluation_fingerprint(simulations, single=single),
                "candidates": candidates,
                "stage1_jobs": len(simulations),
                "followup": followup,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    stage = f"{len(simulations)} first-stage simulation" + (
        "" if len(simulations) == 1 else "s"
    )
    print(
        f"One evaluation: {stage}"
        + (f" plus the {FOLLOWUP_FACTORY}() simulations" if followup else "")
    )
    if candidates:
        print(
            f"Exploration candidates: {len(candidates)} ({', '.join(candidates)}); "
            f"run them with --candidates {len(candidates)}"
        )
    else:
        print("Exploration candidates: 0")
    print("CHECK PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
