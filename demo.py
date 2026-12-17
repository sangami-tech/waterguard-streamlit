"""Run a reproducible console demonstration of the M1 simulation."""

from random import Random

from config import (
    DAILY_LIMIT_L,
    FLAT_IDS,
    OVERUSE_FLAT,
    SIMULATED_MINUTES,
    SIMULATION_SEED,
    SIMULATION_START,
)
from modules.processing import process_batch
from modules.simulator import Scenario, generate_batch


def main() -> None:
    """Compare the four scenarios from the same starting conditions."""
    print("Water Guard | Simulated readings | Flow in L/min, pressure in bar")
    print(f"{SIMULATION_START:%Y-%m-%d} | {SIMULATED_MINUTES} simulated minutes per batch")
    print(
        f"{'Scenario':<16} {'Time':5}",
        *(f"{flat:>6}" for flat in FLAT_IDS),
        " Supply Recorded    Gap Pressure",
    )
    for scenario in Scenario:
        rng = Random(SIMULATION_SEED)
        batch = generate_batch(scenario, SIMULATION_START, rng)
        result = process_batch(batch)
        print(
            f"{scenario.value:<16} {batch.timestamp:%H:%M}",
            *(f"{batch.flat_lpm[flat]:6.2f}" for flat in FLAT_IDS),
            f"{batch.main_lpm:7.2f} {result.recorded_lpm:8.2f}",
            f"{result.imbalance_lpm:6.2f} {batch.pressure_bar:8.2f}",
        )

    # Use a fresh run to show how sustained high flow adds up over time.
    rng = Random(SIMULATION_SEED)
    result = None
    timestamp = SIMULATION_START
    for step in range(1, 101):
        batch = generate_batch(Scenario.OVERUSE, timestamp, rng)
        result = process_batch(batch, result)
        timestamp = result.end_time
        litres = result.today.flat_l[OVERUSE_FLAT]
        if litres > DAILY_LIMIT_L:
            print(
                f"\n{OVERUSE_FLAT} used {litres:.2f} L by {timestamp:%H:%M} "
                f"after {step} batches (daily limit {DAILY_LIMIT_L:g} L)."
            )
            break
    else:
        print("The daily limit was not exceeded during the 100-batch demonstration.")


if __name__ == "__main__":
    main()
