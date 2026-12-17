"""Reference arithmetic, simulated clock boundaries and invalid inputs."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from config import FLAT_IDS
from modules.processing import process_batch
from modules.simulator import SensorBatch


@pytest.fixture
def example():
    return SensorBatch(
        timestamp=datetime(2026, 1, 1, 7),
        elapsed_minutes=2,
        main_lpm=30,
        flat_lpm=dict(zip(FLAT_IDS, (4, 5, 6, 3, 7), strict=True)),
        pressure_bar=1.5,
    )


def test_worked_example(example):
    result = process_batch(example)
    assert result.recorded_lpm == 25
    assert result.imbalance_lpm == 5
    assert result.interval.supply_l == 60
    assert result.interval.recorded_l == 50
    assert result.interval.imbalance_l == 10
    assert result.today.flat_l == {"A101": 8, "A102": 10, "A103": 12, "A104": 6, "A105": 14}
    assert result.interval == result.cumulative == result.today


def test_varying_intervals_and_negative_imbalance(example):
    first = process_batch(example)
    second = process_batch(
        replace(example, timestamp=first.end_time, elapsed_minutes=0.5, main_lpm=24), first
    )
    assert second.end_time == datetime(2026, 1, 1, 7, 2, 30)
    assert second.imbalance_lpm == -1
    assert second.interval.imbalance_l == -0.5
    assert second.cumulative.supply_l == 72
    assert second.cumulative.recorded_l == 62.5
    assert second.cumulative.imbalance_l == 9.5
    assert second.today.flat_l["A101"] == 10
    assert first.today.flat_l["A101"] == 8


def test_midnight_splits_litres_and_preserves_running_totals(example):
    start = datetime(2026, 12, 31, 23, 57)
    first = process_batch(replace(example, timestamp=start))
    crossing = process_batch(replace(example, timestamp=first.end_time), first)
    assert crossing.end_time == datetime(2027, 1, 1, 0, 1)
    assert crossing.daily[start.date()].flat_l["A101"] == 12
    assert crossing.today.flat_l["A101"] == 4
    assert crossing.today.imbalance_l == 5
    assert crossing.cumulative.flat_l["A101"] == 16
    following = process_batch(replace(example, timestamp=crossing.end_time), crossing)
    assert following.today.flat_l["A101"] == 12
    assert following.cumulative.flat_l["A101"] == 24
    assert len(following.daily) == 1


def test_ending_exactly_at_midnight_starts_new_day_at_zero(example):
    start = datetime(2026, 1, 1, 23, 58)
    result = process_batch(replace(example, timestamp=start))
    assert result.daily[start.date()] == result.interval
    assert result.today.recorded_l == result.today.supply_l == 0
    assert result.cumulative.recorded_l == 50


def test_zero_sensor_values_are_valid(example):
    batch = replace(example, main_lpm=0, pressure_bar=0, flat_lpm=dict.fromkeys(FLAT_IDS, 0))
    result = process_batch(batch)
    assert result.imbalance_lpm == result.today.recorded_l == 0


@pytest.mark.parametrize("value", [None, -1, float("nan"), float("inf"), -float("inf"), True, "3"])
@pytest.mark.parametrize("field", ["main_lpm", "pressure_bar", "flat_lpm", "elapsed_minutes"])
def test_invalid_input_cannot_change_previous_result(example, field, value):
    previous = process_batch(example)
    if field == "flat_lpm":
        value = {**example.flat_lpm, "A102": value}
    invalid = replace(example, timestamp=previous.end_time, **{field: value})
    with pytest.raises(ValueError):
        process_batch(invalid, previous)
    assert previous == process_batch(example)
    recovered = process_batch(replace(example, timestamp=previous.end_time), previous)
    assert recovered.today.recorded_l == 100


@pytest.mark.parametrize("flat_ids", [FLAT_IDS[:-1], (*FLAT_IDS, "A106"), (*FLAT_IDS[1:], "B101")])
def test_wrong_meter_set(example, flat_ids):
    with pytest.raises(ValueError, match="one flow"):
        process_batch(replace(example, flat_lpm=dict.fromkeys(flat_ids, 2)))


@pytest.mark.parametrize("offset", [-2, -1, 1])
def test_duplicate_overlap_or_gap_is_rejected(example, offset):
    previous = process_batch(example)
    start = previous.end_time + timedelta(minutes=offset)
    with pytest.raises(ValueError, match="previous interval"):
        process_batch(replace(example, timestamp=start), previous)


@pytest.mark.parametrize(
    "changes",
    [
        {"timestamp": None},
        {"timestamp": "07:00"},
        {"timestamp": datetime(2026, 1, 1, tzinfo=timezone.utc)},
        {"flat_lpm": None},
        {"elapsed_minutes": 0},
        {"elapsed_minutes": 1e30},
        {"main_lpm": 1e308},
        {"main_lpm": 10**400},
        {"flat_lpm": dict.fromkeys(FLAT_IDS, 10**308)},
    ],
)
def test_missing_invalid_or_overflowing_batch(example, changes):
    with pytest.raises(ValueError):
        process_batch(replace(example, **changes))
