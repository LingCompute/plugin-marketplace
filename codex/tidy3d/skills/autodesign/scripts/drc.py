"""Load the project design and run its offline top-view DRC rules.

A design states its layout rules as DRC_RULES: each rule names a fabricated medium
(a key of DRC_MEDIA), the top-view plane z = z_um where its shapes are cut, a GDS
layer and datatype, and the minimum width and spacing of those shapes. A design
without top-view layout rules, such as a cross-section of an active device, sets
DRC_RULES = None.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import gdstk
import klayout.db as pya
import numpy as np
import tidy3d as td
from matplotlib import pyplot as plt
from matplotlib.collections import LineCollection
from orchestrate import (
    DESIGN,
    DRC_STATE,
    FOLLOWUP_FACTORY,
    primary_design_sha256,
    read_design_drc_contract,
    validate_design_source_safe,
)
from tidy3d.components.base import Tidy3dBaseModel

plt.switch_backend("Agg")
OUTPUT = Path("output")
FIELD_MONITOR = "field_xy"


def load_design_module():
    """Validate design.py before importing any project-specific code.

    The harness runs from the project's scripts/ folder while design.py stays at
    the project root, so the module is loaded from the exact file just validated.
    """
    validate_design_source_safe()
    loaded = sys.modules.get("design")
    if loaded is not None:
        return loaded
    spec = importlib.util.spec_from_file_location("design", DESIGN.resolve())
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {DESIGN}")
    design = importlib.util.module_from_spec(spec)
    sys.modules["design"] = design
    try:
        spec.loader.exec_module(design)
    except BaseException:
        del sys.modules["design"]
        raise
    return design


def has_followup(design) -> bool:
    return callable(getattr(design, FOLLOWUP_FACTORY, None))


def named_simulations(value, *, name: str) -> tuple[dict, bool]:
    """Return what a factory made for one evaluation as {name: simulation}.

    A factory returns one Tidy3D simulation of any type the cloud runs, or a
    dictionary of them (for example one per excitation). The flag says which, so
    evaluate() later receives the result in the same shape.
    """
    if isinstance(value, dict):
        if not value:
            raise RuntimeError(f"{name}: the dictionary of simulations is empty")
        simulations = dict(value)
        single = False
    else:
        simulations = {name: value}
        single = True
    for key, simulation in simulations.items():
        if not isinstance(key, str) or not key:
            raise RuntimeError(f"{name}: simulation names must be non-empty strings")
        if not isinstance(simulation, Tidy3dBaseModel):
            raise RuntimeError(
                f"{name}: {key!r} is a {type(simulation).__name__}, not a Tidy3D "
                "simulation"
            )
    return simulations, single


def evaluation_fingerprint(simulations: dict, *, single: bool) -> str:
    """One fingerprint for the first stage of an evaluation.

    For a dictionary it covers the keys in their order, since evaluate() and the
    maps receive the results in that order.
    """
    if single:
        return next(iter(simulations.values()))._hash_self()
    hashes = [[key, simulation._hash_self()] for key, simulation in simulations.items()]
    return hashlib.sha256(json.dumps(hashes).encode("utf-8")).hexdigest()


def assert_uploadable(simulations: dict) -> None:
    """Run each simulation's own pre-upload validation offline.

    The cloud runs the same validation at upload; running it here catches an
    invalid setup before any cloud job is reserved.
    """
    for key, simulation in simulations.items():
        validate = getattr(simulation, "validate_pre_upload", None)
        if validate is None:
            continue
        try:
            validate()
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(
                f"{key} fails Tidy3D's pre-upload validation: "
                f"{type(exc).__name__}: {exc}"
            ) from exc


CHARGE_REL_TOL_MAX = 1e-10


def assert_charge_tolerance(simulations: dict) -> None:
    """Refuse a charge simulation whose rel_tol is looser than 1e-10, or that is
    set to the CPU charge solver.

    Every charge analysis, DC or small-signal, derives from SteadyChargeDCAnalysis.
    Heat, FDTD and mode simulations are not checked. The CPU charge solver returns no
    DC convergence record, so simulate.py would refuse its results after the run.
    """
    for key, simulation in simulations.items():
        analysis = getattr(simulation, "analysis_spec", None)
        if not isinstance(analysis, td.SteadyChargeDCAnalysis):
            continue
        if getattr(simulation, "use_accelerated_solver", True) is False:
            raise RuntimeError(
                f"{key} sets use_accelerated_solver=False: the CPU charge solver "
                "returns no DC convergence record, so its results cannot be checked "
                "and would be refused after the run. Keep the default accelerated solver"
            )
        rel_tol = analysis.tolerance_settings.rel_tol
        if rel_tol > CHARGE_REL_TOL_MAX:
            raise RuntimeError(
                f"{key} sets ChargeToleranceSpec.rel_tol={rel_tol:g}: a charge "
                f"simulation needs {CHARGE_REL_TOL_MAX:g} or tighter. If the solve "
                "does not converge there, fix the setup instead: a finer bias list, "
                "nm mesh cells at junctions and heterointerfaces, or the default direct "
                'linear solver if linear_solver="iterative" was set by choice (a run that '
                "the direct solver rejected as too large stays on the iterative one)"
            )


def assert_module_charge_tolerance(design) -> None:
    """Refuse a loose charge rel_tol among the design module's top-level values.

    A follow-up stage is built only after the first stage ran and was billed, so its
    simulations cannot be checked before approval. The charge analysis and its
    tolerances are defined at module level, where they can.
    """
    for name, value in vars(design).items():
        if isinstance(value, td.ChargeToleranceSpec):
            rel_tol = value.rel_tol
        elif isinstance(value, td.SteadyChargeDCAnalysis):
            rel_tol = value.tolerance_settings.rel_tol
        elif isinstance(value, td.HeatChargeSimulation):
            assert_charge_tolerance({name: value})
            continue
        else:
            continue
        if rel_tol > CHARGE_REL_TOL_MAX:
            raise RuntimeError(
                f"{name} in design.py sets ChargeToleranceSpec.rel_tol={rel_tol:g}: a "
                f"charge simulation needs {CHARGE_REL_TOL_MAX:g} or tighter"
            )


def base_simulation(simulation):
    """The simulation that holds the structures and monitors.

    An S-matrix component modeler wraps one simulation and runs it once per port
    excitation; the setup, DRC and maps read that inner simulation.
    """
    if not hasattr(simulation, "structures") and hasattr(simulation, "simulation"):
        return simulation.simulation
    return simulation


def planar_field_monitor(simulation):
    """The FDTD field monitor the maps draw: field_xy, else the first planar one."""
    monitors = [
        monitor
        for monitor in getattr(base_simulation(simulation), "monitors", ())
        if isinstance(monitor, td.FieldMonitor)
        and sum(size == 0 for size in monitor.size) == 1
    ]
    for monitor in monitors:
        if monitor.name == FIELD_MONITOR:
            return monitor
    return monitors[0] if monitors else None


def design_rules(design) -> list[dict]:
    """The design's literal DRC rules, each with its Tidy3D medium object."""
    rules = read_design_drc_contract()["drc_rules"]
    if rules is None:
        return []
    media = getattr(design, "DRC_MEDIA", None)
    if not isinstance(media, dict):
        raise RuntimeError(
            "DRC_RULES names media, so design.py needs DRC_MEDIA = {name: medium}"
        )
    resolved = []
    for rule in rules:
        if rule["medium"] not in media:
            raise RuntimeError(
                f"DRC rule medium {rule['medium']!r} is not a key of DRC_MEDIA"
            )
        resolved.append({**rule, "medium_object": media[rule["medium"]]})
    return resolved


def _exported_layer(simulation, structures: list, rule: dict) -> list:
    """Tidy3D's GDS export of these structures in the rule plane, on the rule layer.

    The rule medium and the background medium both go to the rule layer.
    """
    layer = (rule["layer"], rule["datatype"])
    cell = gdstk.Cell("MAIN")
    simulation.updated_copy(structures=structures).to_gds(
        cell,
        z=rule["z_um"],
        gds_layer_dtype_map={rule["medium_object"]: layer, simulation.medium: layer},
    )
    return [
        polygon
        for polygon in cell.polygons
        if (polygon.layer, polygon.datatype) == layer
    ]


def _finite_polygon(polygon, lower: tuple, upper: tuple):
    """The polygon with each infinite coordinate replaced by the plane's bounds.

    A structure of size td.inf (a port waveguide through the boundary, a substrate)
    has infinite coordinates, and gdstk's boolean drops such a polygon. Whatever
    lies beyond the bounds is clipped away afterwards, as Tidy3D's own export does.
    """
    points = np.asarray(polygon.points, dtype=float)
    if np.isfinite(points).all():
        return polygon
    points = np.where(
        np.isposinf(points),
        np.asarray(upper, dtype=float),
        np.where(np.isneginf(points), np.asarray(lower, dtype=float), points),
    )
    return gdstk.Polygon(points, layer=polygon.layer, datatype=polygon.datatype)


def _layer_polygons(simulation, rule: dict) -> list:
    """The rule medium's shapes in the plane z = z_um, as gdstk polygons.

    A later structure covers an earlier one where they overlap, as in the
    simulation itself, so a hole or trench of any other medium cuts the layer.
    """
    layer, datatype = rule["layer"], rule["datatype"]
    simulation = base_simulation(simulation)
    if isinstance(simulation, td.Simulation):
        # The product's own export: it also traces custom media and symmetry. It
        # collects shapes per GDS layer, and a later structure clears area only on its
        # own layer and only with the background medium; a trench of air or oxide on
        # another layer would leave this medium solid. So the export runs on a copy
        # in which every other structure has the background medium, on this layer.
        # The export keeps background shapes as positive shapes when the layer has
        # no shape of a filled medium: a plane that misses the rule medium would then
        # check the cladding or substrate around it. So the result keeps only the area
        # of the rule medium's own shapes, and it is empty without them, as in the
        # path for the other simulation types below.
        medium = rule["medium_object"]
        background = simulation.medium
        own = _exported_layer(
            simulation,
            [
                structure
                for structure in simulation.structures
                if structure.medium == medium
            ],
            rule,
        )
        cut = _exported_layer(
            simulation,
            [
                structure
                if structure.medium == medium
                else structure.updated_copy(medium=background)
                for structure in simulation.structures
            ],
            rule,
        )
        return gdstk.boolean(cut, own, "and", layer=layer, datatype=datatype)
    (xmin, ymin, _), (xmax, ymax, _) = simulation.bounds
    clip = gdstk.rectangle((xmin, ymin), (xmax, ymax))
    shapes = []
    for structure in simulation.scene.sorted_structures:
        polygons = [
            _finite_polygon(polygon, (xmin, ymin), (xmax, ymax))
            for polygon in structure.geometry.to_gdstk(
                z=rule["z_um"], gds_layer=layer, gds_dtype=datatype
            )
        ]
        if not polygons:
            continue
        operation = "or" if structure.medium == rule["medium_object"] else "not"
        if operation == "not" and not shapes:
            continue
        shapes = gdstk.boolean(
            shapes, polygons, operation, layer=layer, datatype=datatype
        )
    return gdstk.boolean(shapes, clip, "and", layer=layer, datatype=datatype)


def run_drc(simulation, *, rule: dict, gds_path: Path):
    """Return the width and spacing violations of one rule's layer."""
    gds_path.parent.mkdir(parents=True, exist_ok=True)
    library = gdstk.Library()
    cell = library.new_cell("MAIN")
    cell.add(*_layer_polygons(simulation, rule))
    library.write_gds(str(gds_path))
    layout = pya.Layout()
    layout.read(str(gds_path))
    top = layout.top_cell()
    region = pya.Region()
    if top is not None:
        index = layout.layer(rule["layer"], rule["datatype"])
        region = pya.Region(top.begin_shapes_rec(index))
        region.merge()
    if region.is_empty():
        raise RuntimeError(
            f"DRC layer {rule['layer']}/{rule['datatype']} ({rule['medium']} at "
            f"z = {rule['z_um']:g} um) is empty"
        )
    width = region.width_check(int(round(rule["min_width_um"] / layout.dbu)))
    spacing = region.space_check(int(round(rule["min_space_um"] / layout.dbu)))
    return width, spacing, layout.dbu


def rule_applies(simulation, rule: dict) -> bool:
    return any(
        structure.medium == rule["medium_object"]
        for structure in getattr(base_simulation(simulation), "structures", ())
    )


def has_top_view(simulation) -> bool:
    """False for a cross-section (no extent in x or y), which has no layout to check."""
    (xmin, ymin, _), (xmax, ymax, _) = base_simulation(simulation).bounds
    return xmax > xmin and ymax > ymin


def drc_violations(simulations: dict, *, design, gds_stem: Path) -> list[tuple]:
    """Check every rule on every simulation that contains its medium.

    A cross-section simulation (for example a charge solve beside a planar optical
    simulation) has no top view, so it is skipped. Returns (simulation name, rule,
    width violations, spacing violations, dbu) for each failing pair; raises when a
    rule matches no simulation that has a top view.
    """
    failures = []
    for rule in design_rules(design):
        matched = False
        skipped = []
        for key, simulation in simulations.items():
            if not rule_applies(simulation, rule):
                continue
            if not has_top_view(simulation):
                skipped.append(key)
                continue
            matched = True
            suffix = f"-{key}" if len(simulations) > 1 else ""
            width, spacing, dbu = run_drc(
                simulation,
                rule=rule,
                gds_path=gds_stem.with_name(
                    f"{gds_stem.name}{suffix}-L{rule['layer']}_{rule['datatype']}.gds"
                ),
            )
            print(
                f"DRC {rule['medium']} z={rule['z_um']:g} um "
                f"(layer {rule['layer']}/{rule['datatype']}){' in ' + key if suffix else ''}: "
                f"{width.size()} width, {spacing.size()} spacing violations"
            )
            if width.size() or spacing.size():
                failures.append((key, rule, width, spacing, dbu))
        if not matched and skipped:
            raise RuntimeError(
                f"DRC rule medium {rule['medium']!r} is only in cross-section "
                f"simulations ({', '.join(skipped)}), which have no top view to "
                "check: use DRC_RULES = None for a cross-section design"
            )
        if not matched:
            raise RuntimeError(
                f"No simulation contains DRC rule medium {rule['medium']!r}"
            )
        if skipped:
            print(
                f"DRC {rule['medium']}: skipped cross-section simulation(s) "
                f"{', '.join(skipped)} (no top view)"
            )
    return failures


def assert_drc_clean(simulations: dict, *, design, gds_stem: Path) -> None:
    """Raise before cloud execution when a simulation fails a DRC rule."""
    failures = drc_violations(simulations, design=design, gds_stem=gds_stem)
    if failures:
        key, rule, width, spacing, _ = failures[0]
        raise RuntimeError(
            f"DRC failed in {key} for {rule['medium']} at z = {rule['z_um']:g} um "
            f"with {width.size()} width and {spacing.size()} spacing violations"
        )


def save_violation_plot(simulations: dict, failures: list[tuple]) -> None:
    columns = len(failures)
    fig, axes = plt.subplots(1, columns, figsize=(10 * columns, 5), squeeze=False)
    for axis, (key, rule, width, spacing, database_unit) in zip(axes[0], failures):
        base_simulation(simulations[key]).plot(z=rule["z_um"], ax=axis)
        for violations, color, label in (
            (width, "red", "width"),
            (spacing, "blue", "spacing"),
        ):
            lines = []
            for index in range(violations.size()):
                edge_pair = violations[index]
                for edge in (edge_pair.first, edge_pair.second):
                    lines.append(
                        [
                            (edge.p1.x * database_unit, edge.p1.y * database_unit),
                            (edge.p2.x * database_unit, edge.p2.y * database_unit),
                        ]
                    )
            if lines:
                axis.add_collection(
                    LineCollection(lines, colors=color, linewidths=2, label=label)
                )
        axis.legend()
        axis.set_aspect("equal")
        axis.set_title(f"DRC violations: {rule['medium']} at z = {rule['z_um']:g} um")
    fig.tight_layout()
    fig.savefig(OUTPUT / "drc.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def check_primary_drc(simulations: dict, *, design, experiment: int) -> bool:
    """Run DRC on the primary design and record evidence only when it passes."""
    rules = design_rules(design)
    if not rules:
        print("DRC: no top-view layout rules (DRC_RULES = None)")
    failures = drc_violations(simulations, design=design, gds_stem=OUTPUT / "layout")
    if not failures:
        DRC_STATE.parent.mkdir(parents=True, exist_ok=True)
        DRC_STATE.write_text(
            json.dumps(
                {
                    "experiment": experiment,
                    "primary_design_sha256": primary_design_sha256(),
                    "rules": len(rules),
                },
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )
        print("DRC PASSED")
        return True
    DRC_STATE.unlink(missing_ok=True)
    save_violation_plot(simulations, failures)
    print(f"DRC FAILED; inspect {OUTPUT / 'drc.png'}")
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", type=int)
    args = parser.parse_args()
    design = load_design_module()
    simulations, _ = named_simulations(design.create_simulation(), name="primary")
    return (
        0
        if check_primary_drc(simulations, design=design, experiment=args.experiment)
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
