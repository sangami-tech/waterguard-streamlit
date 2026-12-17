"""Generate synchronized, synthetic sensor readings without any hardware."""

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


# Normal intervals separate the two loss events. The final block allows
# A103 to cross the daily limit even at the lowest simulated overuse flow.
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
    """Simulate short bursts of use, with more activity at breakfast and dinner."""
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
    """Generate one interval. Reuse the seeded generator for successive batches."""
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
