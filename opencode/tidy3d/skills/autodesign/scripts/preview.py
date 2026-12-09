"""Render an offline preview of the current primary design.

The preview draws each first-stage simulation in its device plane: the plane of a
cross-section simulation (zero size along one axis), else the plane of an FDTD
field monitor, else z = 0. Optical simulations show their permittivity; heat and
charge simulations show their media, and the doping regions of a semiconductor
medium are outlined (donors blue, acceptors red).
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import tidy3d as td
from drc import (
    base_simulation,
    load_design_module,
    named_simulations,
    planar_field_monitor,
)
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle
from orchestrate import PREVIEW_STATE, primary_design_sha256

plt.switch_backend("Agg")
OUTPUT = Path("output")
AXES = "xyz"
MAX_PANELS = 4


def device_plane(simulation) -> dict[str, float]:
    """The plane that shows the device: {axis name: position}."""
    simulation = base_simulation(simulation)
    sizes = tuple(simulation.size)
    for axis, size in enumerate(sizes):
        if size == 0:
            return {AXES[axis]: float(simulation.center[axis])}
    monitor = planar_field_monitor(simulation)
    if monitor is not None:
        axis = list(monitor.size).index(0)
        return {AXES[axis]: float(monitor.center[axis])}
    (_, _, zmin), (_, _, zmax) = simulation.bounds
    return {"z": 0.0 if zmin <= 0 <= zmax else float(simulation.center[2])}


def _doping_boxes(simulation):
    """(kind, concentration, center, size) of every doping box in the media."""
    seen = set()
    for structure in getattr(simulation, "structures", ()):
        charge = getattr(structure.medium, "charge", None)
        for kind, attribute in (("donor", "N_d"), ("acceptor", "N_a")):
            regions = getattr(charge, attribute, None)
            if not isinstance(regions, (list, tuple)):
                continue
            for region in regions:
                # A custom doping is a data array, not one box: it is not outlined.
                if not isinstance(region, (td.ConstantDoping, td.GaussianDoping)):
                    continue
                box = (
                    kind,
                    float(region.concentration),
                    tuple(region.center),
                    tuple(region.size),
                )
                if box in seen:
                    continue
                seen.add(box)
                yield box


def _doping_rectangles(simulation, plane: dict[str, float]) -> list[tuple]:
    """(kind, concentration, (h0, h1), (v0, v1)) of each doping box the plane cuts."""
    ((name, position),) = plane.items()
    normal = AXES.index(name)
    in_plane = [index for index in range(3) if index != normal]
    lower, upper = simulation.bounds
    rectangles = []
    for kind, concentration, center, size in _doping_boxes(simulation):
        # A box that does not reach the preview plane is not in the picture.
        if abs(position - center[normal]) > size[normal] / 2 + 1e-9:
            continue
        corners = []
        for index in in_plane:
            low = max(center[index] - size[index] / 2, lower[index])
            high = min(center[index] + size[index] / 2, upper[index])
            corners.append((low, high))
        (h0, h1), (v0, v1) = corners
        finite = math.isfinite(h1 - h0) and math.isfinite(v1 - v0)
        if not finite or h1 <= h0 or v1 <= v0:
            continue
        rectangles.append((kind, concentration, (h0, h1), (v0, v1)))
    return rectangles


def overlay_doping(simulation, plane: dict[str, float], axis) -> int:
    """Outline the doping boxes in the preview plane and zoom to them.

    Returns how many boxes were drawn. Only boxes wide enough to read get a label.
    """
    rectangles = _doping_rectangles(simulation, plane)
    if not rectangles:
        return 0
    h_low = min(r[2][0] for r in rectangles)
    h_high = max(r[2][1] for r in rectangles)
    v_low = min(r[3][0] for r in rectangles)
    v_high = max(r[3][1] for r in rectangles)
    margin = 0.15 * max(h_high - h_low, v_high - v_low)
    axis.set_xlim(h_low - margin, h_high + margin)
    axis.set_ylim(v_low - margin, v_high + margin)
    view = (h_high - h_low) + 2 * margin
    drawn = 0
    for kind, concentration, (h0, h1), (v0, v1) in rectangles:
        color = "tab:blue" if kind == "donor" else "tab:red"
        axis.add_patch(
            Rectangle(
                (h0, v0),
                h1 - h0,
                v1 - v0,
                fill=False,
                edgecolor=color,
                linewidth=1.0,
                linestyle="--",
            )
        )
        if h1 - h0 >= 0.1 * view:
            axis.annotate(
                f"{'n' if kind == 'donor' else 'p'} {concentration:.1e}",
                ((h0 + h1) / 2, v1),
                color=color,
                fontsize=7,
                ha="center",
                va="bottom",
            )
        drawn += 1
    return drawn


def draw_setup(simulation, axis) -> str:
    """Draw one simulation in its device plane and return the panel title."""
    wrapper = simulation
    simulation = base_simulation(simulation)
    plane = device_plane(simulation)
    name, position = next(iter(plane.items()))
    try:
        simulation.plot_eps(**plane, ax=axis)
        kind = "permittivity"
    except Exception:  # noqa: BLE001
        # Heat and charge media need not have an optical part to draw.
        axis.cla()
        simulation.plot(**plane, ax=axis)
        kind = "media"
    axis.set_aspect("equal")
    if overlay_doping(simulation, plane, axis):
        kind += " and doping (dashed: n blue, p red)"
    return f"{type(wrapper).__name__}: {kind}, {name} = {position:g} um"


def render_preview(simulations: dict, *, experiment: int) -> None:
    """Save the preview of the primary design and record evidence."""
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / "previews").mkdir(exist_ok=True)
    shown = list(simulations.items())[:MAX_PANELS]
    figure, axes = plt.subplots(
        1, len(shown), figsize=(10 * len(shown), 5), squeeze=False
    )
    for axis, (key, simulation) in zip(axes[0], shown):
        title = draw_setup(simulation, axis)
        axis.set_title(title if len(shown) == 1 else f"{key}: {title}")
    figure.tight_layout()
    figure.savefig(OUTPUT / "preview.png", dpi=150, bbox_inches="tight")
    figure.savefig(
        OUTPUT / "previews" / f"experiment-{experiment}.png",
        dpi=300,
        bbox_inches="tight",
    )
    plt.close(figure)
    PREVIEW_STATE.write_text(
        json.dumps(
            {
                "experiment": experiment,
                "primary_design_sha256": primary_design_sha256(),
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    for key, wrapper in simulations.items():
        simulation = base_simulation(wrapper)
        prefix = f"{key}: " if len(simulations) > 1 else ""
        print(
            f"{prefix}{type(wrapper).__name__}, domain "
            f"{tuple(round(value, 3) for value in simulation.size)} um, "
            f"{len(getattr(simulation, 'structures', ()))} structures, "
            f"{len(getattr(simulation, 'sources', ()) or ())} sources, "
            f"{len(getattr(simulation, 'monitors', ()) or ())} monitors"
        )
    if len(simulations) > MAX_PANELS:
        print(f"Preview shows the first {MAX_PANELS} of {len(simulations)} simulations")
    print(f"Saved {OUTPUT / 'preview.png'}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", type=int)
    args = parser.parse_args()
    design = load_design_module()
    simulations, _ = named_simulations(design.create_simulation(), name="primary")
    render_preview(simulations, experiment=args.experiment)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
