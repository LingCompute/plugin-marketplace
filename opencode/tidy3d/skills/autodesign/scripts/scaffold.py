"""Install the autonomous-design harness without overwriting project files."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
# The project keeps what the user and the agent read and edit at its root; the
# harness scripts run from the project's scripts/ folder.
FILES = {
    SKILL_ROOT / "scripts" / "design.py": Path("design.py"),
    SKILL_ROOT / "scripts" / "check.py": Path("scripts/check.py"),
    SKILL_ROOT / "scripts" / "dashboard.py": Path("scripts/dashboard.py"),
    SKILL_ROOT / "scripts" / "dashboard_style.py": Path("scripts/dashboard_style.py"),
    SKILL_ROOT / "scripts" / "drc.py": Path("scripts/drc.py"),
    SKILL_ROOT / "scripts" / "maps.py": Path("scripts/maps.py"),
    SKILL_ROOT / "scripts" / "orchestrate.py": Path("scripts/orchestrate.py"),
    SKILL_ROOT / "scripts" / "preview.py": Path("scripts/preview.py"),
    SKILL_ROOT / "scripts" / "simulate.py": Path("scripts/simulate.py"),
    SKILL_ROOT / "references" / "program-template.md": Path("program.md"),
    SKILL_ROOT / "references" / "dashboard.qmd": Path("dashboard.qmd"),
    SKILL_ROOT / "pyproject.toml": Path("pyproject.toml"),
    SKILL_ROOT / "LICENSE": Path("LICENSE.autodesign"),
}


def install(destination: Path, *, apply: bool) -> int:
    """Preview or apply a collision-safe harness copy."""
    missing = [source for source in FILES if not source.is_file()]
    if missing:
        for source in missing:
            print(f"MISSING SOURCE: {source}")
        return 1

    collisions = [
        destination / relative
        for relative in FILES.values()
        if (destination / relative).exists()
    ]
    if collisions:
        for path in collisions:
            print(f"COLLISION: {path}")
        print("No files copied. Resume this run or choose a new directory.")
        return 2

    for source, relative in FILES.items():
        target = destination / relative
        print(f"{'COPY' if apply else 'WOULD COPY'}: {source} -> {target}")

    if not apply:
        print("Dry-run complete. Re-run with --apply to copy the harness.")
        return 0

    for source, relative in FILES.items():
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    print("Harness copied without overwriting existing files.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    return install(args.destination.resolve(), apply=args.apply)


if __name__ == "__main__":
    raise SystemExit(main())
