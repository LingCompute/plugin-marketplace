"""Deterministic state, budget, recovery, and logging for autodesign."""

from __future__ import annotations

import argparse
import ast
import errno
import hashlib
import json
import math
import re
import shutil
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

try:
    import fcntl
except ImportError:  # native Windows has msvcrt file locks instead
    fcntl = None
    import msvcrt

OUTPUT = Path("output")
STATE = OUTPUT / "run_state.json"
STATE_LOCK = OUTPUT / "run_state.lock"
# Held by a primary, retry, promotion or exploration attempt (see attempt_lock).
ATTEMPT_LOCK = OUTPUT / "attempt.lock"
DRC_STATE = OUTPUT / "drc_state.json"
PREVIEW_STATE = OUTPUT / "preview_state.json"
CHECK_STATE = OUTPUT / "check_state.json"
CLOUD_JOBS = OUTPUT / "cloud_jobs.json"
RUN_LOG = OUTPUT / "run.log"
RESULTS_TSV = OUTPUT / "results.tsv"
JOURNAL_MD = OUTPUT / "journal.md"
BEST_DESIGN = OUTPUT / "best_design.py"
BEST_METRIC = OUTPUT / "best_metric.txt"
DESIGN_SNAPSHOTS = OUTPUT / "design_snapshots"
MAPS = OUTPUT / "maps"
SIM_DATA = OUTPUT / "sim_data"
# What check.py, drc.py and preview.py write in output/. A check run before
# `orchestrate.py init` leaves only these, and init adopts such a folder.
OFFLINE_CHECK_FILES = frozenset(
    {
        "check_state.json",
        "drc_state.json",
        "preview_state.json",
        "preview.png",
        "drc.png",
    }
)
OFFLINE_CHECK_FOLDERS = {"previews": ".png", "exploration_drc": ".gds"}
DESIGN = Path("design.py")
PROGRAM = Path("program.md")

TSV_HEADER = "experiment\tmetric\twall_time_s\tstatus\tdescription\n"
JOURNAL_HEADER = "# Experiment Journal\n\n"
NUM_LINE = re.compile(
    r"^([A-Za-z_][A-Za-z0-9_]*)\s*:\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s*$"
)
CRASH_LINE = re.compile(r"^CRASH after \d+(?:\.\d+)?s$")
RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")
PROGRAM_VALUE = re.compile(r"^`([^`]*)`")
# How many extra numbers from evaluate() an experiment's outcome keeps.
MAX_LOGGED_RESULTS = 12
EDITABLE_FACTORIES = {"create_simulation", "create_exploration_simulations"}
ATTEMPT_MARKER = "=== Primary Attempt ==="
ALLOWED_DESIGN_IMPORT_ROOTS = {"__future__", "math", "numpy", "tidy3d"}
FORBIDDEN_DESIGN_CALLS = {
    "__import__",
    "compile",
    "from_file",
    "from_hdf5",
    "eval",
    "exec",
    "getattr",
    "globals",
    "load",
    "loadtxt",
    "locals",
    "memmap",
    "open",
    "popen",
    "request",
    "read",
    "run",
    "run_async",
    "save",
    "savez",
    "savez_compressed",
    "savetxt",
    "submit",
    "system",
    "to_file",
    "to_hdf5",
    "tofile",
    "upload",
    "urlopen",
    "vars",
    "write",
}
PROGRAM_CONTRACT_LABELS = {
    "Run id": "run_id",
    "Experiment count": "experiments",
    "Exploration evaluations per experiment": "exploration_per_experiment",
    "Cloud jobs per evaluation": "jobs_per_evaluation",
    "Total cloud-job maximum": "total_cloud_jobs",
    # Every run has one: the user chooses it after the dry estimate of the baseline.
    "FlexCredit cap per job": "max_flexcredits_per_job",
    "DRC rules": "drc_rules",
    "Manual minimum bend radius (um)": "manual_minimum_bend_radius_um",
}
# Older programs name the cap "Maximum FlexCredits per job"; it is checked against
# each job's typical estimate (the maximum when Tidy3D gives none), so it is now
# named a cap.
OPTIONAL_PROGRAM_CONTRACT_LABELS = {
    "Maximum FlexCredits per job": "max_flexcredits_per_job",
}
# The program's own words for a field, for messages: the first label of each key.
PROGRAM_LABEL_OF_KEY: dict[str, str] = {}
for _label, _key in {
    **PROGRAM_CONTRACT_LABELS,
    **OPTIONAL_PROGRAM_CONTRACT_LABELS,
}.items():
    PROGRAM_LABEL_OF_KEY.setdefault(_key, _label)
DESIGN_DRC_CONSTANTS = {
    "DRC_RULES": "drc_rules",
    "MANUAL_MIN_BEND_RADIUS_UM": "manual_minimum_bend_radius_um",
}
# One DRC rule checks one fabricated medium in one top-view plane (z = z_um) on one
# GDS layer: the minimum width and spacing of its shapes there.
DRC_RULE_KEYS = (
    "medium",
    "z_um",
    "layer",
    "datatype",
    "min_width_um",
    "min_space_um",
)
# The second, frozen stage of an evaluation, built from the first stage's results.
FOLLOWUP_FACTORY = "create_followup_simulations"


class HarnessError(RuntimeError):
    """A safe stop raised when a harness invariant is violated."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def file_sha256(path: Path) -> str:
    if not path.is_file():
        raise HarnessError(f"Required file is missing: {path}")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _qualified_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parent = _qualified_name(node.value)
        return f"{parent}.{node.attr}" if parent else node.attr
    return None


def _is_forbidden_design_name(qualified: str) -> bool:
    parts = qualified.split(".")
    return "web" in parts or "random" in parts or parts[-1] in FORBIDDEN_DESIGN_CALLS


def validate_design_source_safe(path: Path | None = None) -> None:
    """Reject forbidden references in the supported static source profile."""
    path = DESIGN if path is None else path
    if not path.is_file():
        raise HarnessError(f"Required file is missing: {path}")
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    violations = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".", 1)[0]
                parts = alias.name.split(".")
                if (
                    root not in ALLOWED_DESIGN_IMPORT_ROOTS
                    or alias.name.startswith("tidy3d.web")
                    or "random" in parts
                ):
                    violations.append(
                        f"line {node.lineno}: import {alias.name!r} is not allowed"
                    )
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            root = module.split(".", 1)[0]
            module_parts = module.split(".")
            imports_web = module.startswith("tidy3d.web") or any(
                alias.name == "web" for alias in node.names
            )
            imports_random = "random" in module_parts or any(
                alias.name == "random" for alias in node.names
            )
            imports_forbidden = any(
                _is_forbidden_design_name(alias.name) for alias in node.names
            )
            if (
                root not in ALLOWED_DESIGN_IMPORT_ROOTS
                or imports_web
                or imports_random
                or imports_forbidden
            ):
                violations.append(
                    f"line {node.lineno}: import from {module!r} is not allowed"
                )
        elif isinstance(node, ast.Call):
            qualified = _qualified_name(node.func)
            if qualified and _is_forbidden_design_name(qualified):
                violations.append(
                    f"line {node.lineno}: call {qualified!r} is not allowed"
                )
        elif isinstance(node, ast.Attribute):
            qualified = _qualified_name(node)
            if qualified and (
                _is_forbidden_design_name(qualified) or node.attr == "__dict__"
            ):
                violations.append(
                    f"line {node.lineno}: attribute {qualified!r} is not allowed"
                )
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.NamedExpr)):
            qualified = _qualified_name(node.value)
            if qualified and _is_forbidden_design_name(qualified):
                violations.append(
                    f"line {node.lineno}: alias of {qualified!r} is not allowed"
                )
        elif isinstance(node, ast.Name) and node.id == "__builtins__":
            violations.append(
                f"line {node.lineno}: access to __builtins__ is not allowed"
            )
        elif isinstance(
            node,
            (
                ast.Await,
                ast.Global,
                ast.Nonlocal,
                ast.Yield,
                ast.YieldFrom,
            ),
        ):
            violations.append(
                f"line {getattr(node, 'lineno', '?')}: "
                f"{type(node).__name__} is not allowed"
            )
    if violations:
        details = "; ".join(sorted(set(violations)))
        raise HarnessError(f"design.py violates the offline safety profile: {details}")


def design_fingerprint(
    *,
    path: Path | None = None,
    ignored_factory_bodies: set[str],
) -> str:
    """Hash design.py while ignoring selected approved factory bodies."""
    path = DESIGN if path is None else path
    if not path.is_file():
        raise HarnessError(f"Required file is missing: {path}")
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found = set()
    for node in tree.body:
        if (
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name in ignored_factory_bodies
        ):
            found.add(node.name)
            node.body = [ast.Pass()]
    missing = ignored_factory_bodies - found
    if missing:
        raise HarnessError(
            f"design.py is missing editable factories: {sorted(missing)}"
        )
    normalized = ast.dump(tree, annotate_fields=True, include_attributes=False)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def design_contract_sha256(path: Path | None = None) -> str:
    """Hash design.py while ignoring both approved editable bodies."""
    return design_fingerprint(path=path, ignored_factory_bodies=EDITABLE_FACTORIES)


def primary_design_sha256(path: Path | None = None) -> str:
    """Hash the protected setup and primary factory, ignoring exploration."""
    return design_fingerprint(
        path=path,
        ignored_factory_bodies={"create_exploration_simulations"},
    )


def read_state(*, run_id: str | None = None) -> dict:
    if not STATE.is_file():
        raise HarnessError(f"Run state is missing: {STATE}")
    try:
        state = json.loads(STATE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        raise HarnessError(f"Run state is unreadable: {STATE}") from exc
    if state.get("schema_version") != 1:
        raise HarnessError("Unsupported or corrupt run-state schema")
    if run_id is not None and state.get("run_id") != run_id:
        raise HarnessError(
            f"Run id mismatch: state belongs to {state.get('run_id')!r}, not {run_id!r}"
        )
    return state


def write_state(state: dict) -> None:
    temporary = STATE.with_suffix(".json.tmp")
    temporary.write_text(
        json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    temporary.replace(STATE)


def write_text_atomic(path: Path, text: str) -> None:
    """Atomically replace one derived run output with complete text."""
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def copy_file_atomic(source: Path, destination: Path) -> None:
    """Atomically replace one derived run file with a complete copy."""
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    shutil.copy2(source, temporary)
    temporary.replace(destination)


def _lock_file(handle, *, wait: bool) -> bool:
    """Lock an open file exclusively; without ``wait``, False when another holds it.

    fcntl on Linux and macOS; on native Windows, msvcrt locks the file's first byte.
    """
    if fcntl is not None:
        try:
            fcntl.flock(
                handle.fileno(),
                fcntl.LOCK_EX if wait else fcntl.LOCK_EX | fcntl.LOCK_NB,
            )
        except BlockingIOError:
            return False
        return True
    handle.seek(0)
    while True:
        try:
            msvcrt.locking(
                handle.fileno(), msvcrt.LK_LOCK if wait else msvcrt.LK_NBLCK, 1
            )
            return True
        except OSError as exc:
            # A byte that another handle holds: EACCES at once (LK_NBLCK), EDEADLOCK
            # after about ten seconds (LK_LOCK, which then keeps waiting, as flock does).
            if not wait and exc.errno in {errno.EACCES, errno.EDEADLOCK}:
                return False
            if exc.errno != errno.EDEADLOCK:
                raise


def _unlock_file(handle) -> None:
    if fcntl is not None:
        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    else:
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


@contextmanager
def exclusive_lock(path: Path):
    """Hold an exclusive lock on the file at ``path``, created when missing, for the block."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as handle:
        _lock_file(handle, wait=True)
        try:
            yield
        finally:
            _unlock_file(handle)


@contextmanager
def attempt_lock():
    """Hold the run's attempt lock for the block; stop at once when another holds it.

    A primary, retry or promotion attempt holds it from before its reservation until
    its run.log is written. run.log exists only after an attempt ends, so without the
    lock a retry or a log started meanwhile would read the running primary as a crash.
    An exploration holds it until its candidates' rows are saved, so a primary or a
    promotion never starts before the candidates it could reuse are scored.
    The operating system releases the lock when its process ends, also when it is
    killed, so a held lock always means a live attempt and an interrupted one never
    blocks its retry.
    """
    ATTEMPT_LOCK.parent.mkdir(parents=True, exist_ok=True)
    with ATTEMPT_LOCK.open("a+b") as handle:
        if not _lock_file(handle, wait=False):
            raise HarnessError(
                "A primary, retry, promotion or exploration attempt of this run is still "
                "running; wait until it ends, then run this command again"
            )
        try:
            yield
        finally:
            _unlock_file(handle)


@contextmanager
def locked_state():
    """Serialize every read-check-write transaction on run state."""
    with exclusive_lock(STATE_LOCK):
        yield


def validate_run_id(run_id: str) -> None:
    if not RUN_ID.fullmatch(run_id):
        raise HarnessError(
            "Run id must be 1-80 filename-safe characters and start with a letter or digit"
        )


def _parse_program_number(value: str, *, key: str, integer: bool) -> int | float:
    try:
        parsed = int(value) if integer else float(value)
    except ValueError as exc:
        kind = "an integer" if integer else "a number"
        label = PROGRAM_LABEL_OF_KEY.get(key, key)
        raise HarnessError(
            f"program.md field {label!r} must be {kind}, alone inside its backticks with "
            f"any note after them (it reads {value!r})"
        ) from exc
    return parsed


def normalize_drc_rules(value, *, source: str) -> list[dict] | None:
    """Validate literal DRC rules and return them in one comparable form.

    None (or the program word "none") means the design has no top-view layout rule, as
    for a cross-section device. Otherwise each rule is a mapping with exactly the keys
    of DRC_RULE_KEYS.
    """
    if value is None:
        return None
    if not isinstance(value, (list, tuple)) or not value:
        raise HarnessError(
            f"{source} DRC rules must be a non-empty list of rules or none"
        )
    rules = []
    for index, rule in enumerate(value, start=1):
        if not isinstance(rule, dict) or set(rule) != set(DRC_RULE_KEYS):
            raise HarnessError(
                f"{source} DRC rule {index} must have exactly the keys {list(DRC_RULE_KEYS)}"
            )
        if not isinstance(rule["medium"], str) or not rule["medium"]:
            raise HarnessError(f"{source} DRC rule {index} medium must be a name")
        for key in ("layer", "datatype"):
            if type(rule[key]) is not int or rule[key] < 0:
                raise HarnessError(
                    f"{source} DRC rule {index} {key} must be a non-negative integer"
                )
        numbers = {}
        for key in ("z_um", "min_width_um", "min_space_um"):
            number_value = rule[key]
            if type(number_value) not in {int, float} or not math.isfinite(
                number_value
            ):
                raise HarnessError(
                    f"{source} DRC rule {index} {key} must be a finite number"
                )
            numbers[key] = float(number_value)
        if numbers["min_width_um"] <= 0 or numbers["min_space_um"] <= 0:
            raise HarnessError(
                f"{source} DRC rule {index} width and spacing must be positive"
            )
        rules.append({**rule, **numbers})
    planes = [(rule["layer"], rule["datatype"]) for rule in rules]
    if len(set(planes)) != len(planes):
        raise HarnessError(f"{source} DRC rules use one GDS layer twice")
    return rules


def read_program_contract() -> dict:
    """Parse and validate the resolved budget and DRC fields in program.md.

    Every problem is reported at once, so an agent can fix the whole program in one
    pass before the user reviews it (``orchestrate.py check-program``).
    """
    text = PROGRAM.read_text(encoding="utf-8")
    if "[REPLACE:" in text:
        raise HarnessError(
            "program.md still contains unresolved [REPLACE: ...] markers"
        )
    problems: list[str] = []

    def attempt(check):
        try:
            return check()
        except HarnessError as exc:
            problems.append(str(exc))
            return None

    values = {}
    labels = {**PROGRAM_CONTRACT_LABELS, **OPTIONAL_PROGRAM_CONTRACT_LABELS}
    for line in text.splitlines():
        for label, key in labels.items():
            prefix = f"- {label}:"
            if not line.startswith(prefix):
                continue
            if key in values:
                problems.append(f"program.md repeats the {label!r} field")
                continue
            raw = line.removeprefix(prefix).strip()
            # The value is the backticked text; a note after it is a comment, as in
            # "`4` (1 charge solve + 3 mode solves)".
            quoted = PROGRAM_VALUE.match(raw)
            values[key] = quoted.group(1).strip() if quoted else raw.strip(chr(96))
    missing = [
        label for label, key in PROGRAM_CONTRACT_LABELS.items() if key not in values
    ]
    if missing:
        problems.append(
            f"program.md is missing required run-contract fields: {missing}"
        )
    if "run_id" in values:
        attempt(lambda: validate_run_id(values["run_id"]))
    counts = (
        "experiments",
        "exploration_per_experiment",
        "jobs_per_evaluation",
        "total_cloud_jobs",
    )
    for key in counts:
        if key in values:
            values[key] = attempt(
                lambda key=key: _parse_program_number(
                    values[key], key=key, integer=True
                )
            )
    if all(values.get(key) is not None for key in counts):
        if values["experiments"] <= 0 or values["exploration_per_experiment"] < 0:
            problems.append(
                "program.md experiments must be positive and exploration must be non-negative"
            )
        if values["jobs_per_evaluation"] <= 0:
            problems.append("program.md cloud jobs per evaluation must be positive")
        exact_total = (
            values["experiments"]
            * (1 + values["exploration_per_experiment"])
            * values["jobs_per_evaluation"]
        )
        if values["total_cloud_jobs"] != exact_total:
            problems.append(
                "program.md total cloud-job maximum does not match its experiment arithmetic"
            )
    if "drc_rules" in values:
        values["drc_rules"] = attempt(
            lambda: _parse_program_drc_rules(values["drc_rules"])
        )
    if "manual_minimum_bend_radius_um" in values:
        values["manual_minimum_bend_radius_um"] = attempt(
            lambda: _parse_program_bend_radius(values["manual_minimum_bend_radius_um"])
        )
    if "max_flexcredits_per_job" in values:
        values["max_flexcredits_per_job"] = attempt(
            lambda: _parse_program_flexcredit_cap(values["max_flexcredits_per_job"])
        )
    if len(problems) == 1:
        raise HarnessError(problems[0])
    if problems:
        listed = "\n".join(f"- {problem}" for problem in problems)
        raise HarnessError(f"program.md has {len(problems)} problems:\n{listed}")
    return values


def _parse_program_drc_rules(rules_text: str) -> list[dict] | None:
    if rules_text.lower() == "none":
        return None
    try:
        parsed_rules = ast.literal_eval(rules_text)
    except (ValueError, SyntaxError) as exc:
        raise HarnessError(
            "program.md DRC rules must be a literal list of rules or none"
        ) from exc
    return normalize_drc_rules(parsed_rules, source="program.md")


def _parse_program_bend_radius(value: str) -> float | None:
    if value.lower() == "none":
        return None
    radius = _parse_program_number(
        value, key="manual_minimum_bend_radius_um", integer=False
    )
    if not math.isfinite(radius) or radius <= 0:
        raise HarnessError("program.md manual bend radius must be positive or none")
    return radius


def _parse_program_flexcredit_cap(value: str) -> float:
    if value.lower() == "none":
        raise HarnessError(
            "program.md FlexCredit cap per job must be a positive number, not none: "
            "every autodesign run caps each job. Run scripts/simulate.py --kind "
            "estimate for the baseline job's estimate, then ask the user for a cap"
        )
    cap = _parse_program_number(value, key="max_flexcredits_per_job", integer=False)
    if not math.isfinite(cap) or cap <= 0:
        raise HarnessError("program.md FlexCredit cap per job must be positive")
    return cap


def approved_flexcredit_cap(run_id: str) -> float | None:
    """Return the approved FlexCredit cap per job (None only for an old run without one)."""
    state = read_state(run_id=run_id)
    return (state.get("program_contract") or {}).get("max_flexcredits_per_job")


def read_design_drc_contract(path: Path | None = None) -> dict:
    """Read the literal DRC constants without importing project code."""
    path = DESIGN if path is None else path
    if not path.is_file():
        raise HarnessError(f"Required file is missing: {path}")
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    values = {}
    for node in tree.body:
        name = None
        value_node = None
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
        ):
            name = node.targets[0].id
            value_node = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            name = node.target.id
            value_node = node.value
        if name not in DESIGN_DRC_CONSTANTS:
            continue
        key = DESIGN_DRC_CONSTANTS[name]
        if key in values:
            raise HarnessError(f"design.py repeats DRC constant {name}")
        try:
            values[key] = ast.literal_eval(value_node)
        except (ValueError, TypeError, SyntaxError) as exc:
            raise HarnessError(
                f"design.py DRC constant {name} must be literal"
            ) from exc
    missing = [name for name, key in DESIGN_DRC_CONSTANTS.items() if key not in values]
    if missing:
        raise HarnessError(f"design.py is missing DRC constants: {missing}")
    values["drc_rules"] = normalize_drc_rules(values["drc_rules"], source="design.py")
    bend_radius = values["manual_minimum_bend_radius_um"]
    if bend_radius is not None:
        if (
            type(bend_radius) not in {int, float}
            or not math.isfinite(bend_radius)
            or bend_radius <= 0
        ):
            raise HarnessError("MANUAL_MIN_BEND_RADIUS_UM must be positive or None")
        values["manual_minimum_bend_radius_um"] = float(bend_radius)
    return values


def verify_program_matches_design_drc(program_contract: dict) -> None:
    """Bind the approved human-readable DRC contract to executable constants."""
    design_contract = read_design_drc_contract()
    mismatches = {}
    for key, design_value in design_contract.items():
        program_value = program_contract[key]
        if isinstance(design_value, float) and isinstance(program_value, float):
            matches = math.isclose(
                design_value,
                program_value,
                rel_tol=0,
                abs_tol=1e-12,
            )
        else:
            matches = design_value == program_value
        if not matches:
            mismatches[key] = (program_value, design_value)
    if mismatches:
        raise HarnessError(
            f"program.md DRC fields do not match design.py constants: {mismatches}"
        )


def offline_check_output(path: Path) -> bool:
    """True when ``path`` holds only what the offline checks write, and nothing of a run."""
    for entry in path.iterdir():
        if entry.is_file() and (
            entry.name in OFFLINE_CHECK_FILES
            or (entry.name.startswith("layout") and entry.suffix == ".gds")
        ):
            continue
        suffix = OFFLINE_CHECK_FOLDERS.get(entry.name)
        if (
            suffix is not None
            and entry.is_dir()
            and all(
                child.is_file() and child.suffix == suffix for child in entry.iterdir()
            )
        ):
            continue
        return False
    return True


def cmd_init(args) -> None:
    validate_run_id(args.run_id)
    file_sha256(DESIGN)
    file_sha256(PROGRAM)
    adopted = False
    if OUTPUT.exists():
        if STATE.is_file():
            state = read_state(run_id=args.run_id)
            print(f"Run {state['run_id']} already initialized; resume state preserved.")
            return
        # A check.py run before init leaves only its own files: no budget, no result.
        if not offline_check_output(OUTPUT):
            raise HarnessError(
                "output/ already exists without owned run state; use a new project directory"
            )
        adopted = True

    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / "previews").mkdir(exist_ok=True)
    (OUTPUT / "sim_data").mkdir()
    DESIGN_SNAPSHOTS.mkdir()
    shutil.copy2(DESIGN, BEST_DESIGN)
    RESULTS_TSV.write_text(TSV_HEADER, encoding="utf-8")
    JOURNAL_MD.write_text(JOURNAL_HEADER, encoding="utf-8")
    write_state(
        {
            "schema_version": 1,
            "run_id": args.run_id,
            "status": "initialized",
            "created_at": utc_now(),
            "reservations": [],
            "reserved_total": 0,
            "primary_jobs_by_experiment": {},
            "exploration_jobs_by_experiment": {},
            "retry_jobs_by_experiment": {},
            "logged_experiments": [],
            "experiment_outcomes": {},
            "best_experiment": None,
            "best_metric": None,
        }
    )
    print(f"Initialized run {args.run_id}; baseline saved to {BEST_DESIGN}.")
    if adopted:
        print("Kept the offline check files that were already in output/.")


def cmd_check_program(args) -> None:
    """Check program.md the way budget approval will read it, before the user reviews it.

    It reads only program.md, design.py's literal DRC constants and, when it is current,
    check.py's evidence. It imports no project code and needs no run state.
    """
    contract = read_program_contract()
    verify_program_matches_design_drc(contract)
    if CHECK_STATE.is_file():
        try:
            evidence = read_check_evidence(experiment=0)
        except HarnessError:
            evidence = None  # evidence of an older design.py is check.py's business
        if evidence is not None:
            verify_evaluation_size(
                evidence, jobs_per_evaluation=contract["jobs_per_evaluation"]
            )
    print(
        f"PROGRAM OK: run {contract['run_id']}, at most "
        f"{contract['total_cloud_jobs']} cloud jobs"
    )


def cmd_approve_budget(args) -> None:
    if args.experiments <= 0 or args.exploration_per_experiment < 0:
        raise HarnessError(
            "Experiments must be positive and exploration must be non-negative"
        )
    if args.jobs_per_evaluation <= 0:
        raise HarnessError("Cloud jobs per evaluation must be positive")
    exact_total = (
        args.experiments
        * (1 + args.exploration_per_experiment)
        * args.jobs_per_evaluation
    )
    if args.confirm_total_cloud_jobs != exact_total:
        raise HarnessError(
            f"Confirmed total {args.confirm_total_cloud_jobs} does not equal exact total {exact_total}"
        )
    supplied_contract = {
        "run_id": args.run_id,
        "experiments": args.experiments,
        "exploration_per_experiment": args.exploration_per_experiment,
        "jobs_per_evaluation": args.jobs_per_evaluation,
        "total_cloud_jobs": args.confirm_total_cloud_jobs,
    }

    with locked_state():
        state = read_state(run_id=args.run_id)
        if state.get("status") != "initialized":
            raise HarnessError(
                "Budget approval is allowed only once for an initialized run"
            )
        if state["reserved_total"]:
            raise HarnessError("Budget cannot change after the first reservation")
        program_contract = read_program_contract()
        mismatches = {
            key: (program_contract[key], supplied_contract[key])
            for key in supplied_contract
            if program_contract[key] != supplied_contract[key]
        }
        if mismatches:
            raise HarnessError(
                f"Budget approval arguments do not match program.md: {mismatches}"
            )
        validate_design_source_safe()
        verify_program_matches_design_drc(program_contract)
        verify_offline_checks(experiment=0)
        verify_evaluation_size(
            read_check_evidence(experiment=0),
            jobs_per_evaluation=args.jobs_per_evaluation,
        )
        shutil.copy2(DESIGN, BEST_DESIGN)
        state.update(
            {
                "status": "approved",
                "approved_at": utc_now(),
                "experiment_budget": args.experiments,
                "exploration_jobs_per_experiment": args.exploration_per_experiment,
                "jobs_per_evaluation": args.jobs_per_evaluation,
                "total_cloud_job_budget": exact_total,
                "program_contract": program_contract,
                "program_sha256": file_sha256(PROGRAM),
                "design_contract_sha256": design_contract_sha256(),
                "approved_baseline_sha256": file_sha256(BEST_DESIGN),
                "approved_primary_design_sha256": primary_design_sha256(),
            }
        )
        write_state(state)
    print(f"Approved {exact_total} total cloud jobs for run {args.run_id}.")


def verify_evaluation_size(evidence: dict, *, jobs_per_evaluation: int) -> None:
    """The checked first stage must fit the approved cloud jobs per evaluation.

    Without a follow-up stage, every evaluation runs exactly the simulations that
    create_simulation() returns, so their number must equal the jobs per evaluation.
    With one, the first stage must leave room for at least one follow-up job.
    """
    stage_jobs = evidence.get("stage1_jobs")
    has_followup = evidence.get("followup")
    if type(stage_jobs) is not int or stage_jobs <= 0:
        raise HarnessError(
            "check.py evidence has no first-stage job count; run scripts/check.py again"
        )
    if has_followup and stage_jobs >= jobs_per_evaluation:
        raise HarnessError(
            f"create_simulation() returns {stage_jobs} simulations, which leaves no "
            f"follow-up job within {jobs_per_evaluation} cloud jobs per evaluation"
        )
    if not has_followup and stage_jobs != jobs_per_evaluation:
        raise HarnessError(
            f"create_simulation() returns {stage_jobs} simulations, but the program "
            f"approves {jobs_per_evaluation} cloud jobs per evaluation and the design "
            "has no follow-up stage"
        )


def verify_approved_contract(state: dict) -> None:
    if state.get("status") != "approved":
        raise HarnessError("Run is not approved for cloud execution")
    if file_sha256(PROGRAM) != state.get("program_sha256"):
        raise HarnessError("program.md changed after approval; cloud execution stopped")
    if design_contract_sha256() != state.get("design_contract_sha256"):
        raise HarnessError("Protected design.py contract changed after approval")


def verify_offline_checks(*, experiment: int) -> None:
    """Require DRC and preview evidence for the current primary design."""
    fingerprint = primary_design_sha256()
    for name, path in (("DRC", DRC_STATE), ("preview", PREVIEW_STATE)):
        if not path.is_file():
            raise HarnessError(
                f"{name} evidence is missing for experiment {experiment}"
            )
        try:
            evidence = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            raise HarnessError(f"{name} evidence is unreadable: {path}") from exc
        if evidence.get("experiment") != experiment:
            raise HarnessError(
                f"{name} evidence is for experiment {evidence.get('experiment')}, "
                f"not {experiment}: run scripts/check.py {experiment} first"
            )
        if evidence.get("primary_design_sha256") != fingerprint:
            raise HarnessError(
                f"{name} evidence does not match the current primary design"
            )


def read_check_evidence(*, experiment: int) -> dict:
    """Return check.py's evidence for this experiment and the current design.py."""
    if not CHECK_STATE.is_file():
        raise HarnessError(
            f"Run scripts/check.py {experiment} first: it checks the design and its candidates"
        )
    try:
        evidence = json.loads(CHECK_STATE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        raise HarnessError(f"Check evidence is unreadable: {CHECK_STATE}") from exc
    if evidence.get("experiment") != experiment:
        raise HarnessError(
            f"Check evidence is for experiment {evidence.get('experiment')}, not "
            f"{experiment}: run scripts/check.py {experiment} first"
        )
    if evidence.get("design_sha256") != file_sha256(DESIGN):
        raise HarnessError(
            "design.py changed after check.py; run scripts/check.py again"
        )
    return evidence


def verify_exploration_check(*, experiment: int, count: int) -> dict[str, str]:
    """Return the candidates check.py validated for this exact design.py and experiment."""
    evidence = read_check_evidence(experiment=experiment)
    candidates = evidence.get("candidates")
    if not isinstance(candidates, dict) or not candidates:
        raise HarnessError("check.py found no exploration candidates")
    if len(candidates) != count:
        raise HarnessError(
            f"check.py validated {len(candidates)} exploration candidates, "
            f"not --candidates {count}"
        )
    return candidates


def jobs_per_evaluation(state: dict) -> int:
    """The approved cloud jobs per evaluation."""
    return int(state["jobs_per_evaluation"])


def reserve_jobs(*, run_id: str, experiment: int, kind: str, count: int) -> dict:
    """Reserve cloud jobs under an exclusive state lock before executing design code.

    ``count`` is the number of evaluations: 1 for a primary or retry attempt, or the
    number of exploration candidates. Each evaluation reserves the approved cloud jobs
    per evaluation (its first-stage simulations plus any follow-up simulations).
    """
    validate_design_source_safe()
    with locked_state():
        state = read_state(run_id=run_id)
        verify_approved_contract(state)
        if not 1 <= experiment <= state["experiment_budget"]:
            raise HarnessError(
                f"Experiment {experiment} is outside 1..{state['experiment_budget']}"
            )
        if count <= 0:
            raise HarnessError("Reservation count must be positive")
        if kind not in {"primary", "exploration", "retry"}:
            raise HarnessError(f"Unknown reservation kind: {kind}")
        verify_offline_checks(experiment=experiment)
        evidence = read_check_evidence(experiment=experiment)
        per_evaluation = jobs_per_evaluation(state)
        verify_evaluation_size(evidence, jobs_per_evaluation=per_evaluation)
        candidates = (
            verify_exploration_check(experiment=experiment, count=count)
            if kind == "exploration"
            else None
        )
        jobs = count * per_evaluation

        primary_fingerprint = primary_design_sha256()
        execution_fingerprint = file_sha256(DESIGN)
        if experiment == 1 and primary_fingerprint != state.get(
            "approved_primary_design_sha256"
        ):
            raise HarnessError(
                "Experiment 1 must use the primary design approved as the baseline"
            )
        key = str(experiment)
        if kind == "primary":
            current_primary = state["primary_jobs_by_experiment"].get(key, 0)
            if count != 1 or current_primary != 0:
                raise HarnessError(
                    "Each experiment allows exactly one primary reservation"
                )
            scored = scored_candidate(
                state, experiment=experiment, fingerprint=evidence.get("primary_sha256")
            )
            if scored is not None:
                raise HarnessError(
                    f"The primary design is exploration candidate {scored!r}, which "
                    "already ran and was scored: promote it with --promote "
                    f"{scored}, which uses no new cloud job"
                )
            state["primary_jobs_by_experiment"][key] = 1
        else:
            exploration = state["exploration_jobs_by_experiment"].get(key, 0)
            retries = state["retry_jobs_by_experiment"].get(key, 0)
            if kind == "retry" and (count != 1 or retries != 0):
                raise HarnessError("Each experiment allows at most one retry")
            if exploration + retries + count > state["exploration_jobs_per_experiment"]:
                raise HarnessError(
                    f"Experiment {experiment} would exceed its exploration/retry allowance"
                )
            if kind == "retry":
                primary_reservations = [
                    reservation
                    for reservation in state["reservations"]
                    if reservation["experiment"] == experiment
                    and reservation["kind"] == "primary"
                ]
                if not primary_reservations:
                    raise HarnessError("A retry requires a prior primary reservation")
                primary_reservation = primary_reservations[-1]
                if (
                    primary_reservation.get("primary_design_sha256")
                    != primary_fingerprint
                ):
                    raise HarnessError(
                        "A retry must use the same primary design as the original attempt"
                    )
                # A retry repeats the same setup, so it would fail the same way and
                # be billed again.
                failed = (
                    read_manifest(primary_reservation["id"]).get("evaluations") or {}
                )
                prefix = "ChargeConvergenceError: "
                recorded = [
                    str((entry or {}).get("error") or "") for entry in failed.values()
                ]
                unusable = list(
                    dict.fromkeys(
                        error.removeprefix(prefix)
                        for error in recorded
                        if error.startswith(prefix)
                    )
                )
                if unusable:
                    # The recorded error names the fix of its own cause.
                    raise HarnessError(
                        "No retry after a charge result that could not be used: the "
                        "same setup fails again and is billed again. Change the setup "
                        "under a new program. " + " ".join(unusable)
                    )
                prior_attempt = parse_run_log(
                    RUN_LOG,
                    run_id=run_id,
                    experiment=experiment,
                    primary_design_fingerprint=primary_fingerprint,
                )
                if (
                    not prior_attempt["missing"]
                    and prior_attempt["reservation_id"] != primary_reservation["id"]
                ):
                    raise HarnessError(
                        "The latest run log is not the original primary attempt"
                    )
                if not prior_attempt["crashed"]:
                    raise HarnessError(
                        "Retry is allowed only after a failed primary attempt"
                    )
            target = (
                state["exploration_jobs_by_experiment"]
                if kind == "exploration"
                else state["retry_jobs_by_experiment"]
            )
            target[key] = target.get(key, 0) + count

        if state["reserved_total"] + jobs > state["total_cloud_job_budget"]:
            raise HarnessError(
                "Submission would exceed the approved total cloud-job budget"
            )

        reservation = {
            "id": len(state["reservations"]) + 1,
            "reserved_at": utc_now(),
            "experiment": experiment,
            "kind": kind,
            "count": jobs,
            "jobs_per_evaluation": per_evaluation,
            "stage1_jobs": evidence["stage1_jobs"],
            "primary_design_sha256": primary_fingerprint,
            "execution_design_sha256": execution_fingerprint,
        }
        if candidates is not None:
            # The batch must reproduce exactly these check.py-validated candidates.
            reservation["candidate_sha256"] = candidates
        else:
            # The attempt must upload exactly the simulations check.py validated.
            if not evidence.get("primary_sha256"):
                raise HarnessError(
                    "check.py evidence has no primary fingerprint; run scripts/check.py again"
                )
            reservation["primary_sha256"] = evidence["primary_sha256"]
        state["reservations"].append(reservation)
        state["reserved_total"] += jobs
        write_state(state)
        return reservation


def manifest_path(reservation_id: int) -> Path:
    """Where simulate.py lists the saved result files of one reservation."""
    return SIM_DATA / f"reservation-{reservation_id}.json"


def read_manifest(reservation_id: int) -> dict:
    """The saved results of one reservation, or an empty record before any exist.

    Shape: {"evaluations": {name: {"task_id", "stage1": {simulation: path},
    "followup": {simulation: path}, "single": bool}}}.
    """
    try:
        value = json.loads(manifest_path(reservation_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def evaluation_paths(entry: dict) -> list[str]:
    """Every saved result file of one evaluation, first stage first."""
    return [
        *(entry.get("stage1") or {}).values(),
        *(entry.get("followup") or {}).values(),
    ]


def exploration_status(*, experiment: int, candidate: str, task_id: str) -> str | None:
    """The status simulate.py logged for one exploration candidate: "ok", an error, or None."""
    path = OUTPUT / "exploration.tsv"
    if not path.is_file():
        return None
    status = None
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        fields = line.split("\t")
        if len(fields) == 5 and fields[:3] == [str(experiment), candidate, task_id]:
            status = fields[4]
    return status


def candidate_result(
    source: dict, *, experiment: int, candidate: str
) -> tuple[dict | None, str | None]:
    """The saved and scored result of one exploration candidate, or why there is none."""
    entry = (read_manifest(source["id"]).get("evaluations") or {}).get(candidate)
    if not isinstance(entry, dict) or not entry.get("task_id"):
        return None, f"No saved result for candidate {candidate!r}"
    paths = evaluation_paths(entry)
    missing = [path for path in paths if not Path(path).is_file()]
    if not paths or missing:
        return None, (
            f"The result of candidate {candidate!r} is missing: "
            f"{', '.join(missing) or 'no result files'}"
        )
    # A saved result whose evaluate() failed would fail again as the primary.
    status = exploration_status(
        experiment=experiment, candidate=candidate, task_id=entry["task_id"]
    )
    if status != "ok":
        return None, (
            f"Candidate {candidate!r} has no successful evaluation in "
            f"output/exploration.tsv (status: {status or 'none'}); run a normal "
            "primary instead"
        )
    return entry, None


def scored_candidate(state: dict, *, experiment: int, fingerprint) -> str | None:
    """The exploration candidate of this experiment that already ran this design.

    Only a candidate with a saved result and a successful evaluation counts: its
    primary is a promotion, and running the same design again would pay twice.
    """
    if not fingerprint:
        return None
    for source in reversed(state["reservations"]):
        if source["experiment"] != experiment or source["kind"] != "exploration":
            continue
        for candidate, candidate_sha256 in (
            source.get("candidate_sha256") or {}
        ).items():
            if candidate_sha256 != fingerprint:
                continue
            entry, _ = candidate_result(
                source, experiment=experiment, candidate=candidate
            )
            if entry is not None:
                return candidate
    return None


def reserve_promotion(*, run_id: str, experiment: int, candidate: str) -> dict:
    """Use an experiment's primary slot for an exploration result: no new cloud job.

    The promoted candidate must come from an exploration reservation of the same
    experiment; simulate.py then requires the current primary design to be exactly that
    candidate's simulation before it reuses the saved result.
    """
    validate_design_source_safe()
    with locked_state():
        state = read_state(run_id=run_id)
        verify_approved_contract(state)
        if not 1 <= experiment <= state["experiment_budget"]:
            raise HarnessError(
                f"Experiment {experiment} is outside 1..{state['experiment_budget']}"
            )
        verify_offline_checks(experiment=experiment)
        key = str(experiment)
        if state["primary_jobs_by_experiment"].get(key, 0) != 0:
            raise HarnessError("Each experiment allows exactly one primary reservation")
        sources = [
            reservation
            for reservation in state["reservations"]
            if reservation["experiment"] == experiment
            and reservation["kind"] == "exploration"
            and candidate in (reservation.get("candidate_sha256") or {})
        ]
        if not sources:
            raise HarnessError(
                f"No exploration of experiment {experiment} ran candidate {candidate!r}"
            )
        source = sources[-1]
        # Refuse before the primary slot is used: a refused promotion leaves a normal
        # primary run possible.
        evidence = read_check_evidence(experiment=experiment)
        if evidence.get("primary_sha256") != source["candidate_sha256"][candidate]:
            raise HarnessError(
                f"create_simulation() is not exactly candidate {candidate!r}; make it "
                "return the same simulation, run scripts/check.py again, then promote"
            )
        entry, problem = candidate_result(
            source, experiment=experiment, candidate=candidate
        )
        if problem is not None:
            raise HarnessError(problem)
        primary_fingerprint = primary_design_sha256()
        if experiment == 1 and primary_fingerprint != state.get(
            "approved_primary_design_sha256"
        ):
            raise HarnessError(
                "Experiment 1 must use the primary design approved as the baseline"
            )
        state["primary_jobs_by_experiment"][key] = 1
        reservation = {
            "id": len(state["reservations"]) + 1,
            "reserved_at": utc_now(),
            "experiment": experiment,
            "kind": "primary",
            "count": 0,
            "primary_design_sha256": primary_fingerprint,
            "execution_design_sha256": file_sha256(DESIGN),
            "promoted_from": {
                "reservation_id": source["id"],
                "candidate": candidate,
                "candidate_sha256": source["candidate_sha256"][candidate],
                "task_id": entry["task_id"],
                "result": entry,
            },
        }
        state["reservations"].append(reservation)
        write_state(state)
        return reservation


def assert_execution_matches_reservation(reservation: dict) -> None:
    """Stop before cloud execution if design.py changed after reservation."""
    validate_design_source_safe()
    if file_sha256(DESIGN) != reservation.get("execution_design_sha256"):
        raise HarnessError("design.py changed after the cloud-job reservation")
    if primary_design_sha256() != reservation.get("primary_design_sha256"):
        raise HarnessError("Primary design changed after the cloud-job reservation")


def parse_run_log(
    path: Path,
    *,
    run_id: str,
    experiment: int,
    primary_design_fingerprint: str,
) -> dict:
    """Parse only the latest primary attempt and verify its identity."""
    missing_attempt = {
        "metric": None,
        "wall_time": None,
        "crashed": True,
        "missing": True,
        "reservation_id": None,
        "results": {},
    }
    if not path.exists():
        return missing_attempt
    text = path.read_text(encoding="utf-8", errors="replace")
    marker_index = text.rfind(ATTEMPT_MARKER)
    if marker_index == -1:
        raise HarnessError("run.log does not contain an autonomous-design attempt")
    section = text[marker_index + len(ATTEMPT_MARKER) :]
    metadata = {}
    results_index = section.find("=== Results ===")
    metadata_section = section[:results_index] if results_index != -1 else section
    for line in metadata_section.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip()
    expected = {
        "run_id": run_id,
        "experiment": str(experiment),
        "primary_design_sha256": primary_design_fingerprint,
    }
    missing_identity = sorted(set(expected) - set(metadata))
    if missing_identity:
        raise HarnessError(f"run.log identity metadata is missing: {missing_identity}")
    mismatches = {
        key: (expected_value, metadata.get(key))
        for key, expected_value in expected.items()
        if metadata.get(key) != expected_value
    }
    if mismatches:
        # run.log is a single-slot latest-attempt record. A valid record for a
        # different identity means this experiment's attempt never wrote one.
        return missing_attempt
    try:
        reservation_id = int(metadata["reservation_id"])
    except (KeyError, ValueError) as exc:
        raise HarnessError("run.log reservation_id is missing or invalid") from exc
    if metadata.get("kind") not in {"primary", "retry"}:
        raise HarnessError("run.log kind must be primary or retry")
    crashed = any(CRASH_LINE.fullmatch(line.strip()) for line in section.splitlines())
    results = section[results_index:] if results_index != -1 else ""
    metric = None
    wall_time = None
    auxiliary = {}
    for line in results.splitlines():
        match = NUM_LINE.match(line.strip())
        if not match:
            continue
        key, value = match.group(1), float(match.group(2))
        if key == "metric":
            metric = value
        elif key == "wall_time_s":
            wall_time = value
        elif math.isfinite(value) and len(auxiliary) < MAX_LOGGED_RESULTS:
            # The other numbers evaluate() returned, such as the parts of a combined
            # metric: the journal and the dashboard show them beside the metric.
            auxiliary[key] = value
    if metric is None or not math.isfinite(metric):
        crashed = True
        metric = None
    return {
        "metric": metric,
        "wall_time": wall_time,
        "crashed": crashed,
        "missing": False,
        "reservation_id": reservation_id,
        "results": {} if crashed else auxiliary,
    }


def format_result_row(experiment: int, outcome: dict) -> str:
    """Format one persisted experiment outcome for results.tsv."""
    metric = outcome["metric"]
    wall_time = outcome["wall_time"]
    metric_text = f"{metric:.6f}" if metric is not None else "NA"
    wall_text = f"{wall_time:.1f}" if wall_time is not None else "NA"
    safe_description = outcome["hypothesis"].replace("\t", " ").replace("\n", " ")
    return (
        f"{experiment}\t{metric_text}\t{wall_text}\t{outcome['status']}\t"
        f"{safe_description}\n"
    )


def format_journal_entry(experiment: int, outcome: dict) -> str:
    """Format one persisted experiment outcome for the experiment journal."""
    metric = outcome["metric"]
    previous_best = outcome["previous_best"]
    metric_text = "CRASH" if metric is None else f"{metric:.6f}"
    previous_text = "none" if previous_best is None else f"{previous_best:.6f}"
    results = outcome.get("results") or {}
    results_line = (
        "- Results: "
        + ", ".join(f"{key} {value:.6g}" for key, value in results.items())
        + "\n"
        if results
        else ""
    )
    return (
        f"## Experiment {experiment}\n\n"
        f"- Hypothesis: {outcome['hypothesis']}\n"
        f"- Metric: {metric_text}\n"
        f"{results_line}"
        f"- Previous best: {previous_text}\n"
        f"- Verdict: {outcome['status']}\n"
        f"- Lesson: {outcome['lesson']}\n\n"
    )


def materialize_logged_outputs(state: dict) -> None:
    """Rebuild derived logs and the best design from persisted outcomes."""
    outcomes = state.get("experiment_outcomes", {})
    ordered_outcomes = []
    for experiment in state["logged_experiments"]:
        outcome = outcomes.get(str(experiment))
        if outcome is None:
            raise HarnessError(
                f"Run state is missing the persisted outcome for experiment {experiment}"
            )
        ordered_outcomes.append((experiment, outcome))

    write_text_atomic(
        RESULTS_TSV,
        TSV_HEADER
        + "".join(
            format_result_row(experiment, outcome)
            for experiment, outcome in ordered_outcomes
        ),
    )
    write_text_atomic(
        JOURNAL_MD,
        JOURNAL_HEADER
        + "".join(
            format_journal_entry(experiment, outcome)
            for experiment, outcome in ordered_outcomes
        ),
    )

    best_experiment = state.get("best_experiment")
    best_metric = state.get("best_metric")
    if best_experiment is None:
        if best_metric is not None:
            raise HarnessError("Run state has a best metric without a best experiment")
        BEST_METRIC.unlink(missing_ok=True)
        copy_file_atomic(BEST_DESIGN, DESIGN)
        return

    best_outcome = outcomes.get(str(best_experiment))
    if best_outcome is None or best_outcome.get("status") != "KEPT":
        raise HarnessError("Run state does not contain the recorded best experiment")
    if (
        type(best_metric) not in {int, float}
        or not math.isfinite(best_metric)
        or best_outcome.get("metric") != best_metric
    ):
        raise HarnessError("Run state does not contain a valid recorded best metric")
    snapshot = DESIGN_SNAPSHOTS / f"experiment-{best_experiment}.py"
    if file_sha256(snapshot) != best_outcome.get("design_snapshot_sha256"):
        raise HarnessError("Best-design snapshot does not match the persisted outcome")
    copy_file_atomic(snapshot, BEST_DESIGN)
    copy_file_atomic(snapshot, DESIGN)
    write_text_atomic(BEST_METRIC, f"{best_metric}\n")


def cmd_log(args) -> None:
    # A running attempt has no run.log yet: logging now would record it as a crash.
    with attempt_lock(), locked_state():
        state = read_state(run_id=args.run_id)
        verify_approved_contract(state)
        key = str(args.experiment)
        if state["primary_jobs_by_experiment"].get(key) != 1:
            raise HarnessError(
                "Cannot log an experiment without its primary reservation"
            )
        persisted_outcome = state.get("experiment_outcomes", {}).get(key)
        if args.experiment in state["logged_experiments"]:
            if persisted_outcome is None:
                raise HarnessError(
                    f"Experiment {args.experiment} is logged without a persisted outcome"
                )
            if (
                persisted_outcome.get("hypothesis") != args.hypothesis
                or persisted_outcome.get("lesson") != args.lesson
            ):
                raise HarnessError(
                    f"Experiment {args.experiment} is already logged with different text"
                )
            materialize_logged_outputs(state)
            status = persisted_outcome["status"]
            print(f"Experiment {args.experiment}: {status} (already logged)")
            print(progress_line(state, experiment=args.experiment, status=status))
            return
        attempt_reservations = [
            reservation
            for reservation in state["reservations"]
            if reservation["experiment"] == args.experiment
            and reservation["kind"] in {"primary", "retry"}
        ]
        if not attempt_reservations:
            raise HarnessError("No primary or retry reservation exists to log")
        latest_reservation = attempt_reservations[-1]
        current_fingerprint = primary_design_sha256()
        if current_fingerprint != latest_reservation.get("primary_design_sha256"):
            raise HarnessError(
                "Current primary design does not match the reserved simulation"
            )
        attempt = parse_run_log(
            RUN_LOG,
            run_id=args.run_id,
            experiment=args.experiment,
            primary_design_fingerprint=current_fingerprint,
        )
        if (
            not attempt["missing"]
            and attempt["reservation_id"] != latest_reservation["id"]
        ):
            prior_reservation_ids = {
                reservation["id"] for reservation in attempt_reservations[:-1]
            }
            if (
                latest_reservation["kind"] == "retry"
                and attempt["reservation_id"] in prior_reservation_ids
                and attempt["crashed"]
            ):
                # The retry stopped before replacing the crashed primary's
                # single-slot run.log record, so the retry has no result.
                attempt = {
                    "metric": None,
                    "wall_time": None,
                    "crashed": True,
                    "missing": True,
                    "reservation_id": None,
                    "results": {},
                }
            else:
                raise HarnessError(
                    "run.log does not belong to the latest primary or retry reservation"
                )

        metric = attempt["metric"]
        wall_time = attempt["wall_time"]
        previous_best = state.get("best_metric")
        if attempt["crashed"]:
            status = "CRASH"
        elif previous_best is None or metric > previous_best:
            status = "KEPT"
        else:
            status = "DISCARDED"

        DESIGN_SNAPSHOTS.mkdir(exist_ok=True)
        design_snapshot = DESIGN_SNAPSHOTS / f"experiment-{args.experiment}.py"
        copy_file_atomic(DESIGN, design_snapshot)
        outcome = {
            "reservation_id": latest_reservation["id"],
            "primary_design_sha256": current_fingerprint,
            "design_snapshot_sha256": file_sha256(design_snapshot),
            "metric": metric,
            "wall_time": wall_time,
            "results": attempt.get("results") or {},
            "status": status,
            "hypothesis": args.hypothesis,
            "lesson": args.lesson,
            "previous_best": previous_best,
        }
        state.setdefault("experiment_outcomes", {})[key] = outcome
        state["logged_experiments"].append(args.experiment)
        if status == "KEPT":
            state["best_experiment"] = args.experiment
            state["best_metric"] = metric
        write_state(state)
        materialize_logged_outputs(state)
    print(f"Experiment {args.experiment}: {status}")
    print(progress_line(state, experiment=args.experiment, status=status))


def read_cloud_jobs() -> dict:
    """Read output/cloud_jobs.json, or an empty record before the first cloud job."""
    try:
        return json.loads(CLOUD_JOBS.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def progress_line(state: dict, *, experiment: int, status: str) -> str:
    """One line for the user after each logged experiment."""
    metric = state["experiment_outcomes"][str(experiment)]["metric"]
    shown = "no metric" if metric is None else f"metric {metric:.6g}"
    best = state.get("best_metric")
    best_text = (
        "no best yet"
        if best is None
        else f"best {best:.6g} (experiment {state.get('best_experiment')})"
    )
    billed = []
    try:
        jobs = read_cloud_jobs()
        billed = [
            job["billed_flexcredits"]
            for job in jobs.values()
            if job.get("run_id") == state["run_id"]
            and job.get("billed_flexcredits") is not None
        ]
    except (json.JSONDecodeError, KeyError, AttributeError):
        pass
    return (
        f"progress: experiment {experiment} of {state['experiment_budget']}, {shown}, "
        f"{status}; {best_text}; cloud jobs {state['reserved_total']} of "
        f"{state['total_cloud_job_budget']}; FlexCredits billed so far "
        f"{sum(billed):.6g} ({len(billed)} tasks billed)"
    )


def cmd_status(args) -> None:
    state = read_state(run_id=args.run_id)
    print(json.dumps(state, indent=2, sort_keys=True))


def cmd_complete(args) -> None:
    with locked_state():
        state = read_state(run_id=args.run_id)
        verify_approved_contract(state)
        expected = set(range(1, state["experiment_budget"] + 1))
        logged = set(state["logged_experiments"])
        if logged != expected:
            missing = sorted(expected - logged)
            raise HarnessError(f"Cannot complete; unlogged experiments: {missing}")
        state["status"] = "complete"
        state["completed_at"] = utc_now()
        write_state(state)
    print(
        f"Completed run {args.run_id}: {state['reserved_total']}/"
        f"{state['total_cloud_job_budget']} cloud jobs reserved."
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    init = subparsers.add_parser("init")
    init.add_argument("--run-id", required=True)
    init.set_defaults(function=cmd_init)

    check_program = subparsers.add_parser("check-program")
    check_program.set_defaults(function=cmd_check_program)

    approve = subparsers.add_parser("approve-budget")
    approve.add_argument("--run-id", required=True)
    approve.add_argument("--experiments", type=int, required=True)
    approve.add_argument("--exploration-per-experiment", type=int, required=True)
    approve.add_argument("--jobs-per-evaluation", type=int, required=True)
    approve.add_argument("--confirm-total-cloud-jobs", type=int, required=True)
    approve.set_defaults(function=cmd_approve_budget)

    log = subparsers.add_parser("log")
    log.add_argument("experiment", type=int)
    log.add_argument("--run-id", required=True)
    log.add_argument("--hypothesis", required=True)
    log.add_argument("--lesson", required=True)
    log.set_defaults(function=cmd_log)

    status = subparsers.add_parser("status")
    status.add_argument("--run-id", required=True)
    status.set_defaults(function=cmd_status)

    complete = subparsers.add_parser("complete")
    complete.add_argument("--run-id", required=True)
    complete.set_defaults(function=cmd_complete)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        args.function(args)
    except HarnessError as exc:
        print(f"STOP: {exc}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
