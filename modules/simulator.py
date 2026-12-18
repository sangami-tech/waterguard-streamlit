"""Generate synchronized, synthetic sensor readings without any hardware.

See docs/SIMULATOR_GUIDE.md for the probability model and worked examples.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from random import Random

from config import FLAT_IDS, OVERUSE_FLAT, SIMULATED_MINUTES


class Scenario(StrEnum):
    """Generation choices only. Sensor batches do not carry these labels."""

    NORMAL = "normal"
    LEAKAGE = "leakage"
    SUSPECTED_THEFT = "suspected_theft"
    OVERUSE = "overuse"


# Normal intervals separate the two loss events. In accelerated mode,
# 16 overuse intervals within one day suffice to cross the 500 L limit.
AUTO_SEQUENCE = (
    (Scenario.NORMAL,) * 5
    + (Scenario.LEAKAGE,) * 5
    + (Scenario.NORMAL,) * 3
    + (Scenario.SUSPECTED_THEFT,) * 5
    + (Scenario.NORMAL,) * 3
    + (Scenario.OVERUSE,) * 16
)


@dataclass(frozen=True)
class SensorBatch:
    """All seven sensors share the same interval, starting at timestamp."""

    timestamp: datetime
    elapsed_minutes: float
    main_lpm: float
    flat_lpm: dict[str, float]
    pressure_bar: float


def _normal_flow(hour: int, rng: Random) -> float:
    """One Bernoulli trial per flat per interval, then uniform flow if active.

    rng.random() draws from [0, 1). The interval start hour sets the activity
    probability to 16% during peaks, 5.5% otherwise by day or 1% overnight.
    An inactive flat uses 0 L/min. Active flow is uniform from 1.5 to 4.5 L/min.
    """
    if 6 <= hour < 9 or 18 <= hour < 21:
        active_probability = 0.16
    elif 9 <= hour < 23:
        active_probability = 0.055
    else:
        active_probability = 0.01
    if rng.random() < active_probability:
        return round(rng.uniform(1.5, 4.5), 2)
    return 0.0


def generate_batch(
    scenario: Scenario | str,
    timestamp: datetime,
    rng: Random,
    elapsed_minutes: float = SIMULATED_MINUTES,
) -> SensorBatch:
    """Generate a single interval from a session's random.Random stream.

    Draw normal flows for all five flats first. Overuse replaces A103 with
    U(16, 20) L/min. Supply is the sum of the rounded flat flows plus a uniform
    gap of 4–8 L/min for either loss case, or ±0.15 L/min for ordinary meter
    variation when flow is positive. A quiet normal interval has zero gap.
    Pressure is U(1.2, 1.8) bar for leakage and U(2.7, 3.3) bar otherwise.
    U denotes rng.uniform. Round each meter and pressure to two decimals.
    Processing multiplies each flow by elapsed_minutes to get litres.
    """
    scenario = Scenario(scenario)
    flows = {flat: _normal_flow(timestamp.hour, rng) for flat in FLAT_IDS}
    if scenario == Scenario.OVERUSE:
        flows[OVERUSE_FLAT] = round(rng.uniform(16.0, 20.0), 2)

    recorded = sum(flows.values())
    if scenario in (Scenario.LEAKAGE, Scenario.SUSPECTED_THEFT):
        gap = rng.uniform(4.0, 8.0)
    else:
        gap = rng.uniform(-0.15, 0.15) if recorded else 0.0

    pressure = rng.uniform(1.2, 1.8) if scenario == Scenario.LEAKAGE else rng.uniform(2.7, 3.3)
    return SensorBatch(
        timestamp=timestamp,
        elapsed_minutes=elapsed_minutes,
        main_lpm=round(recorded + gap, 2),
        flat_lpm=flows,
        pressure_bar=round(pressure, 2),
    )
