"""Draw the result maps that the progress dashboard shows for one experiment.

One figure per experiment: the setup of the first first-stage simulation in its
device plane, then the most telling field of each result type:

- FDTD: |E|^2 on the planar field monitor (field_xy first);
- mode solver: |E| of the first mode, with its effective index;
- EME: |E| on the first EME field monitor;
- heat: the temperature; charge: the carrier density at the highest bias, else
  the electric potential;
- a follow-up stage adds a panel for its first result (for example the optical
  mode at the first bias of an active device).

A result drawn in the setup's plane shows the setup's region; a result in
another plane keeps its own. Every drawing is best effort: a map must never invalidate a completed cloud run.
"""

from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

import numpy as np
import tidy3d as td
from drc import planar_field_monitor
from matplotlib import pyplot as plt
from orchestrate import MAPS
from preview import draw_setup

plt.switch_backend("Agg")
OUTPUT = Path("output")


def wavelength_label(freq: float) -> str:
    return f"λ = {td.C_0 / freq:.3f} µm"


def field_frequency(simulation, monitor) -> float:
    """The monitor frequency closest to the first source's centre frequency."""
    freqs = sorted(monitor.freqs)
    sources = [s for s in simulation.sources if hasattr(s, "source_time")]
    target = sources[0].source_time.freq0 if sources else freqs[len(freqs) // 2]
    return min(freqs, key=lambda freq: abs(freq - target))


def _fdtd(data, axis, overlay: float) -> str | None:
    monitor = planar_field_monitor(data.simulation)
    if monitor is None:
        return None
    freq = field_frequency(data.simulation, monitor)
    data.plot_field(monitor.name, "E", val="abs^2", f=freq, eps_alpha=overlay, ax=axis)
    return f"|E|² on {monitor.name} at {wavelength_label(freq)}"


def _mode(data, axis, overlay: float) -> str | None:
    modes = data.modes if hasattr(data, "modes") else data
    freqs = list(np.atleast_1d(modes.n_eff.coords["f"].values))
    freq = freqs[len(freqs) // 2]
    if modes is data:
        # A mode solver result without its solver: Tidy3D draws it only through the
        # solver (ModeSolverData.plot_field raises), so draw |E| from its fields.
        intensity = data.symmetry_expanded_copy.intensity
        _plot_dataset(np.sqrt(intensity.sel(f=freq).isel(mode_index=0)), axis, "|E|")
    else:
        data.plot_field(
            "E", val="abs", mode_index=0, f=freq, eps_alpha=overlay, ax=axis
        )
    n_eff = float(modes.n_eff.sel(f=freq).isel(mode_index=0).values)
    return f"Mode 0 |E|, n_eff = {n_eff:.4f} at {wavelength_label(freq)}"


def _with_mode_solver(data, simulation):
    """A ModeSolver's result with its solver, in the form that Tidy3D draws.

    In Tidy3D 2.12, ModeSolverData.plot_field raises: a mode solver result is drawn
    through its solver. A ModeSimulation, which replaces the ModeSolver, takes the
    solver and its result and draws them with the structures, without solving
    again. Any other result is returned unchanged.
    """
    if (
        type(data).__name__ != "ModeSolverData"
        or type(simulation).__name__ != "ModeSolver"
    ):
        return data
    try:
        return td.ModeSimulationData(
            simulation=td.ModeSimulation.from_mode_solver(simulation), modes_raw=data
        )
    # The result alone still draws, without the structures.
    except Exception:  # noqa: BLE001
        return data


def _eme(data, axis, overlay: float) -> str | None:
    monitors = [
        monitor
        for monitor in data.simulation.monitors
        if isinstance(monitor, td.EMEFieldMonitor)
    ]
    if not monitors:
        return None
    monitor = monitors[0]
    freq = data.simulation.freqs[len(data.simulation.freqs) // 2]
    data.plot_field(
        monitor.name,
        "E",
        val="abs",
        eps_alpha=overlay,
        ax=axis,
        f=freq,
        eme_port_index=0,
        mode_index=0,
    )
    return f"EME |E| on {monitor.name} at {wavelength_label(freq)}"


def _highest_bias(dataset):
    coords = getattr(dataset, "coords", None) or getattr(
        getattr(dataset, "values", None), "coords", {}
    )
    if "voltage" not in coords:
        return dataset, None
    voltages = np.atleast_1d(coords["voltage"].values)
    voltage = float(voltages[np.argmax(np.abs(voltages))])
    return dataset.sel(voltage=voltage), voltage


def _plot_dataset(dataset, axis, label: str, vmin: float | None = None) -> None:
    """Draw a plane of data with its axes in Tidy3D's order, as the setup has them.

    In Tidy3D's order the horizontal axis is the first in-plane coordinate: y, then
    z for the x = 0 plane. An unstructured dataset draws itself that way. xarray
    puts the first coordinate of a structured dataset on the vertical axis instead,
    so its axes are named here.
    """
    if hasattr(dataset, "normal_axis"):
        dataset.plot(
            ax=axis,
            grid=False,
            cmap="magma",
            vmin=vmin,
            cbar_kwargs={"label": label},
        )
        return
    plane = dataset.squeeze(drop=True)
    in_plane = [name for name in "xyz" if name in plane.dims]
    if len(in_plane) != 2 or len(plane.dims) != 2:
        raise ValueError(f"expected one plane of data, not dimensions {plane.dims}")
    plane.plot(
        ax=axis,
        x=in_plane[0],
        y=in_plane[1],
        cmap="magma",
        vmin=vmin,
        cbar_kwargs={"label": label},
    )


def _heat_charge(data, axis, overlay: float) -> str | None:
    monitors = list(data.simulation.monitors)
    for monitor in monitors:
        if isinstance(monitor, td.TemperatureMonitor):
            # A coupled (non-isothermal) charge solve stores one temperature per
            # bias: draw the highest bias, where the device is hottest.
            name = (
                "" if monitor.name.lower() == "temperature" else f" on {monitor.name}"
            )
            temperature, voltage = _highest_bias(data[monitor.name].temperature)
            if voltage is None:
                data.plot_field(monitor.name, structures_alpha=overlay, ax=axis)
                return f"Temperature{name} (K)"
            _plot_dataset(temperature, axis, "temperature [K]")
            return f"Temperature{name} at {voltage:g} V (K)"
    for monitor in monitors:
        if isinstance(monitor, td.SteadyFreeCarrierMonitor):
            carriers = data[monitor.name]
            electrons, voltage = _highest_bias(carriers.electrons)
            holes, _ = _highest_bias(carriers.holes)
            total = np.log10(np.abs(electrons + holes) + 1.0)
            # Below 1e10 cm^-3 is depleted: the scale starts there so the
            # depletion region stands out from the doped silicon.
            _plot_dataset(total, axis, "log10(n + p) [cm⁻³]", vmin=10.0)
            at = "" if voltage is None else f" at {voltage:g} V"
            return f"Carrier density log10(n + p){at}"
    for monitor in monitors:
        if isinstance(monitor, td.SteadyPotentialMonitor):
            potential, voltage = _highest_bias(data[monitor.name].potential)
            _plot_dataset(potential, axis, "potential [V]")
            at = "" if voltage is None else f" at {voltage:g} V"
            return f"Electric potential{at}"
    return None


def _smatrix(data, axis, overlay: float) -> str | None:
    """|S|^2 between the ports of a component modeler, first mode and frequency."""
    smatrix = data.smatrix()
    ports_out = [str(port) for port in smatrix.coords["port_out"].values]
    ports_in = [str(port) for port in smatrix.coords["port_in"].values]
    first = {dim: 0 for dim in smatrix.dims if dim not in ("port_out", "port_in")}
    power = np.abs(smatrix.isel(**first).transpose("port_out", "port_in").values) ** 2
    image = axis.imshow(power, vmin=0, vmax=max(1.0, float(power.max())), cmap="magma")
    axis.set_xticks(range(len(ports_in)), ports_in)
    axis.set_yticks(range(len(ports_out)), ports_out)
    axis.set_xlabel("input port")
    axis.set_ylabel("output port")
    for row, column in np.ndindex(power.shape):
        axis.text(
            column,
            row,
            f"{power[row, column]:.3f}",
            ha="center",
            va="center",
            color="white" if power[row, column] < 0.5 else "black",
        )
    axis.figure.colorbar(image, ax=axis, label="|S|²")
    return "|S|² between ports (first mode and frequency)"


DRAWERS = {
    "SimulationData": _fdtd,
    "ModeSimulationData": _mode,
    "ModeSolverData": _mode,
    "EMESimulationData": _eme,
    "HeatChargeSimulationData": _heat_charge,
    "HeatSimulationData": _heat_charge,
    "ModalComponentModelerData": _smatrix,
    "TerminalComponentModelerData": _smatrix,
}
# Drawers whose map has spatial coordinates on both axes, as the setup has, so the
# map can show the setup's region. The |S|² map of a component modeler has port
# indices on its axes instead: the setup's limits would clip it.
SPATIAL_DRAWERS = {_fdtd, _mode, _eme, _heat_charge}


def draw_result(data, axis) -> str | None:
    """Draw the telling field of one result on axis; None when there is none.

    Tidy3D overlays the structures on a field plot. Some media cannot be overlaid
    (for example a custom medium on an unstructured mesh, as in the optical stage of
    an active device), so a failed drawing is tried once more without the overlay.
    """
    drawer = DRAWERS.get(type(data).__name__)
    if drawer is None:
        return None
    before = list(axis.figure.axes)
    for overlay in (0.2, 0.0):
        try:
            axis.cla()
            return drawer(data, axis, overlay)
        except Exception:  # noqa: BLE001
            failure = traceback.format_exc()
            # A failed drawing may have added a colour bar of its own.
            for extra in [a for a in axis.figure.axes if a not in before]:
                extra.remove()
    print(
        f"WARNING: could not draw the {type(data).__name__} result\n{failure}",
        file=sys.stderr,
    )
    axis.cla()
    return None


def _first(value):
    if isinstance(value, dict):
        return next(iter(value.values()), None)
    return value


def _plane_axes(axis) -> tuple[str, str] | None:
    """The coordinates on a panel's horizontal and vertical axes, or None.

    Tidy3D and xarray start the axis labels of a plane plot with the coordinate:
    "y (μm)", "y" or "y position [um]". Other labels, such as the port axes of an
    S-matrix, give None.
    """
    names = tuple(
        label.split(" ", 1)[0] for label in (axis.get_xlabel(), axis.get_ylabel())
    )
    return names if all(name in ("x", "y", "z") for name in names) else None


def _same_plane(setup, result) -> bool:
    """Whether two panels show the same coordinates on the same axes."""
    plane = _plane_axes(setup)
    return plane is not None and plane == _plane_axes(result)


def _align_fdtd(simulation, axes) -> None:
    """Show the setup and the FDTD field on the same region of the field monitor."""
    monitor = planar_field_monitor(simulation)
    if monitor is None:
        return
    normal = list(monitor.size).index(0)
    in_plane = [index for index in range(3) if index != normal]
    (m0, m1), (s0, s1) = monitor.bounds, simulation.bounds
    limits = [
        (max(m0[index], s0[index]), min(m1[index], s1[index])) for index in in_plane
    ]
    for axis in axes:
        axis.set_aspect("equal", adjustable="box")
        axis.set_xlim(*limits[0])
        axis.set_ylim(*limits[1])


def save_maps(
    simulations: dict, results, followup_results, *, experiment: int
) -> str | None:
    """Save output/maps/experiment-<n>.png and its caption; returns the caption."""
    path = MAPS / f"experiment-{experiment}.png"
    try:
        simulation = next(iter(simulations.values()))
        data = _with_mode_solver(_first(results), simulation)
        follow = _first(followup_results) if followup_results else None
        panels = 2 + (follow is not None)
        width = 5.5
        figure, axes = plt.subplots(1, panels, figsize=(panels * (width + 1.0), 5))
        titles = [draw_setup(simulation, axes[0])]
        axes[0].set_title("Setup", fontsize=10)
        if len(simulations) > 1:
            # The maps show the first of several first-stage simulations: name it.
            first = next(iter(simulations))
            titles[0] = f"{first} (1 of {len(simulations)}): {titles[0]}"
            axes[0].set_title(f"Setup: {first}", fontsize=10)
        drawn = [axes[0]]
        result_title = draw_result(data, axes[1]) if data is not None else None
        if result_title is None:
            axes[1].axis("off")
            axes[1].text(0.5, 0.5, "No field to draw", ha="center", va="center")
        else:
            titles.append(result_title)
            axes[1].set_title(result_title, fontsize=10)
            drawn.append(axes[1])
        if follow is not None:
            follow_title = draw_result(follow, axes[2])
            if follow_title is None:
                axes[2].axis("off")
            else:
                name = next(iter(followup_results))
                titles.append(f"{name}: {follow_title}")
                axes[2].set_title(f"{name}: {follow_title}", fontsize=10)
        if type(data).__name__ == "SimulationData":
            _align_fdtd(simulation, drawn)
        elif (
            result_title is not None
            and DRAWERS.get(type(data).__name__) in SPATIAL_DRAWERS
            and _same_plane(axes[0], axes[1])
        ):
            # Show the result on the same region as the setup (zoomed to the doping
            # of a semiconductor device). A result in another plane, such as the
            # mode plane of a 3D mode solve, keeps its own region.
            axes[1].set_xlim(axes[0].get_xlim())
            axes[1].set_ylim(axes[0].get_ylim())
            axes[1].set_aspect("equal", adjustable="box")
        figure.tight_layout()
        MAPS.mkdir(parents=True, exist_ok=True)
        figure.savefig(path, dpi=80, bbox_inches="tight")
        figure.savefig(OUTPUT / "field.png", dpi=150, bbox_inches="tight")
        caption = " · ".join(titles)
        (MAPS / f"experiment-{experiment}.json").write_text(
            json.dumps({"caption": caption}, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        print(f"Saved {path}")
        return caption
    except Exception:  # noqa: BLE001
        print("WARNING: optional dashboard map failed", file=sys.stderr)
        traceback.print_exc()
        return None
    finally:
        plt.close("all")
