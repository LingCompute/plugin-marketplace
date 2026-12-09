"""Project-specific seed for the autonomous-design harness.

This 1x2 splitter is the passive starting point, not a universal design: one FDTD
simulation per evaluation and a planar field monitor named field_xy for the
dashboard maps. Replace all project-specific setup before approving a run. After
approval, only the bodies of create_simulation() and
create_exploration_simulations() may change.
"""

from __future__ import annotations

import numpy as np
import tidy3d as td

WAVELENGTH_UM = 1.55
FREQUENCY_HZ = td.C_0 / WAVELENGTH_UM
WG_WIDTH_UM = 0.5
WG_HEIGHT_UM = 0.22
OUTPUT_SEPARATION_UM = 2.0
DEVICE_LENGTH_UM = 10.0
BUFFER_UM = 2.0

# Literal top-view layout rules; program.md repeats them exactly. One rule per
# fabricated medium and plane; None for a design without a top view to check.
DRC_RULES = (
    {
        "medium": "silicon",
        "z_um": 0.0,
        "layer": 1,
        "datatype": 0,
        "min_width_um": 0.15,
        "min_space_um": 0.15,
    },
)
MANUAL_MIN_BEND_RADIUS_UM = None

SILICON = td.Medium.from_nk(n=3.47, k=0, freq=FREQUENCY_HZ)
SILICA = td.Medium.from_nk(n=1.44, k=0, freq=FREQUENCY_HZ)
DRC_MEDIA = {"silicon": SILICON}

INPUT_WAVEGUIDE = td.Structure(
    geometry=td.Box.from_bounds(
        rmin=(-1e3, -WG_WIDTH_UM / 2, -WG_HEIGHT_UM / 2),
        rmax=(0, WG_WIDTH_UM / 2, WG_HEIGHT_UM / 2),
    ),
    medium=SILICON,
)
OUTPUT_WAVEGUIDES = tuple(
    td.Structure(
        geometry=td.Box.from_bounds(
            rmin=(
                DEVICE_LENGTH_UM,
                sign * OUTPUT_SEPARATION_UM / 2 - WG_WIDTH_UM / 2,
                -WG_HEIGHT_UM / 2,
            ),
            rmax=(
                1e3,
                sign * OUTPUT_SEPARATION_UM / 2 + WG_WIDTH_UM / 2,
                WG_HEIGHT_UM / 2,
            ),
        ),
        medium=SILICON,
    )
    for sign in (-1, 1)
)
SOURCE = td.ModeSource(
    center=(-BUFFER_UM / 2, 0, 0),
    size=(0, WG_WIDTH_UM * 4, WG_HEIGHT_UM * 6),
    source_time=td.GaussianPulse(freq0=FREQUENCY_HZ, fwidth=FREQUENCY_HZ / 20),
    direction="+",
    mode_spec=td.ModeSpec(num_modes=1, target_neff=3.47),
    mode_index=0,
    name="input_mode",
)
MONITORS = (
    td.ModeMonitor(
        center=(
            DEVICE_LENGTH_UM + BUFFER_UM / 2,
            OUTPUT_SEPARATION_UM / 2,
            0,
        ),
        size=SOURCE.size,
        freqs=[FREQUENCY_HZ],
        mode_spec=td.ModeSpec(num_modes=1, target_neff=3.47),
        name="mode",
    ),
    td.FieldMonitor(
        size=(td.inf, td.inf, 0),
        freqs=[FREQUENCY_HZ],
        name="field_xy",
    ),
)
SIMULATION_BOX = td.Box.from_bounds(
    rmin=(-BUFFER_UM, -OUTPUT_SEPARATION_UM / 2 - BUFFER_UM, -1),
    rmax=(
        DEVICE_LENGTH_UM + BUFFER_UM,
        OUTPUT_SEPARATION_UM / 2 + BUFFER_UM,
        1,
    ),
)


def create_simulation() -> td.Simulation:
    """Return the primary simulation for the current experiment."""
    junction = td.Structure(
        geometry=td.PolySlab(
            vertices=(
                (0, -WG_WIDTH_UM / 2),
                (0, WG_WIDTH_UM / 2),
                (
                    DEVICE_LENGTH_UM,
                    OUTPUT_SEPARATION_UM / 2 + WG_WIDTH_UM / 2,
                ),
                (
                    DEVICE_LENGTH_UM,
                    -OUTPUT_SEPARATION_UM / 2 - WG_WIDTH_UM / 2,
                ),
            ),
            slab_bounds=(-WG_HEIGHT_UM / 2, WG_HEIGHT_UM / 2),
            axis=2,
        ),
        medium=SILICON,
    )
    return td.Simulation(
        center=SIMULATION_BOX.center,
        size=SIMULATION_BOX.size,
        grid_spec=td.GridSpec.auto(
            min_steps_per_wvl=20,
            wavelength=WAVELENGTH_UM,
        ),
        structures=(INPUT_WAVEGUIDE, junction, *OUTPUT_WAVEGUIDES),
        sources=(SOURCE,),
        monitors=MONITORS,
        run_time=2e-12,
        medium=SILICA,
        symmetry=(0, -1, 1),
    )


def create_exploration_simulations() -> dict[str, td.Simulation]:
    """Return a bounded mapping of exploration simulations for this experiment."""
    return {}


def evaluate(simulation_data) -> float:
    """Return the higher-is-better primary metric."""
    amplitude = (
        simulation_data["mode"]
        .amps.sel(
            mode_index=0,
            direction="+",
        )
        .values
    )
    return float(2 * np.abs(amplitude[0]) ** 2)
