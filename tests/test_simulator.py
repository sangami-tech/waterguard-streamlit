"""Check the sensors and synthetic conditions without using an anomaly model."""

from datetime import datetime, timedelta
from math import isfinite, nextafter
from random import Random
from unittest.mock import Mock, call

import pytest

from config import (
    DAILY_LIMIT_L,
    FLAT_IDS,
    IMBALANCE_TOLERANCE_LPM,
    LOW_PRESSURE_BAR,
    OVERUSE_FLAT,
    SIMULATED_MINUTES,
    SIMULATION_SEED,
    SIMULATION_START,
)
from modules.processing import process_batch
from modules.simulator import Scenario, generate_batch


def simulate(scenario, steps, seed=SIMULATION_SEED, start=SIMULATION_START):
    """Pass consecutive readings through the real validation and calculation path."""
    rng = Random(seed)
    previous = None
    for _ in range(steps):
        batch = generate_batch(scenario, start, rng)
        previous = process_batch(batch, previous)
        yield previous
        start = previous.end_time


@pytest.mark.parametrize("scenario", Scenario)
def test_synchronized_sensors_and_scenario_conditions(scenario):
    for step, result in enumerate(simulate(scenario, 50)):
        batch = result.reading
        assert batch.timestamp == SIMULATION_START + timedelta(minutes=step * SIMULATED_MINUTES)
        assert batch.elapsed_minutes == SIMULATED_MINUTES
        assert set(batch.flat_lpm) == {"A101", "A102", "A103", "A104", "A105"}
        inputs = [batch.main_lpm, batch.pressure_bar, *batch.flat_lpm.values()]
        assert all(isfinite(value) and value >= 0 for value in inputs)
        assert not hasattr(batch, "scenario")
        assert result.recorded_lpm == pytest.approx(sum(batch.flat_lpm.values()))

        if scenario in (Scenario.LEAKAGE, Scenario.SUSPECTED_THEFT):
            assert result.imbalance_lpm > IMBALANCE_TOLERANCE_LPM
        else:
            assert abs(result.imbalance_lpm) <= IMBALANCE_TOLERANCE_LPM
        if scenario == Scenario.LEAKAGE:
            assert batch.pressure_bar < LOW_PRESSURE_BAR
        else:
            assert batch.pressure_bar >= LOW_PRESSURE_BAR


def test_reproducible_random_variation():
    first = list(simulate(Scenario.NORMAL, 10))
    assert first == list(simulate(Scenario.NORMAL, 10))
    assert first != list(simulate(Scenario.NORMAL, 10, seed=123))
    assert len({result.reading.pressure_bar for result in first}) > 1


@pytest.mark.parametrize(("hours", "probability"), [
    ((0, 1, 2, 3, 4, 5, 23), 0.01),
    ((6, 7, 8, 18, 19, 20), 0.16),
    ((9, 10, 11, 12, 13, 14, 15, 16, 17, 21, 22), 0.055),
])
def test_activity_cutoffs_for_each_start_hour(hours, probability):
    """Draw at and just below each cutoff instead of estimating it from a sample."""
    for hour in hours:
        rng = Mock(spec=Random)
        rng.random.side_effect = [nextafter(probability, 0), probability, 0.99, 0.99, 0.99]
        rng.uniform.side_effect = [1.5, -0.15, 2.7]
        reading = generate_batch(Scenario.NORMAL, SIMULATION_START.replace(hour=hour), rng)
        assert list(reading.flat_lpm.values()) == [1.5, 0, 0, 0, 0]
        assert reading.main_lpm == 1.35 and reading.pressure_bar == 2.7
        assert rng.uniform.call_args_list == [call(1.5, 4.5), call(-0.15, 0.15), call(2.7, 3.3)]


@pytest.mark.parametrize(("scenario", "ranges", "main", "pressure"), [
    (Scenario.NORMAL, [(2.7, 3.3)], 0.0, 3.3),
    (Scenario.LEAKAGE, [(4.0, 8.0), (1.2, 1.8)], 8.0, 1.8),
    (Scenario.SUSPECTED_THEFT, [(4.0, 8.0), (2.7, 3.3)], 8.0, 3.3),
    (Scenario.OVERUSE, [(16.0, 20.0), (-0.15, 0.15), (2.7, 3.3)], 20.15, 3.3),
])
def test_scenario_draws_when_ordinary_flats_are_idle(scenario, ranges, main, pressure):
    rng = Mock(spec=Random)
    rng.random.return_value = 0.9
    rng.uniform.side_effect = lambda lower, upper: upper
    reading = generate_batch(scenario, SIMULATION_START, rng)
    assert rng.random.call_count == 5
    assert rng.uniform.call_args_list == [call(*bounds) for bounds in ranges]
    assert reading.main_lpm == main and reading.pressure_bar == pressure
    assert reading.flat_lpm["A103"] == (20.0 if scenario == Scenario.OVERUSE else 0.0)


def test_seeded_normal_day_has_quiet_periods_and_active_flats():
    midnight = datetime(2026, 1, 1)
    results = list(simulate(Scenario.NORMAL, 1440 // SIMULATED_MINUTES, start=midnight))
    assert any(result.recorded_lpm == 0 for result in results)
    assert all(0 < litres < DAILY_LIMIT_L for litres in results[-1].cumulative.flat_l.values())


def test_overuse_accumulates_for_one_flat():
    results = list(simulate(Scenario.OVERUSE, 16))
    volumes = [result.today.flat_l[OVERUSE_FLAT] for result in results]
    assert volumes[0] < DAILY_LIMIT_L < volumes[-1]
    assert all(before < after for before, after in zip(volumes, volumes[1:]))
    for flat in FLAT_IDS:
        if flat != OVERUSE_FLAT:
            assert results[-1].today.flat_l[flat] < DAILY_LIMIT_L


def test_unknown_scenario_is_rejected():
    with pytest.raises(ValueError):
        generate_batch("unknown", SIMULATION_START, Random(42))
