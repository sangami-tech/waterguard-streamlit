"""Test evidence rules, alert transitions and the real simulation pipeline."""

from datetime import datetime
from random import Random

import pytest

from config import FLAT_IDS, PERSISTENCE_READINGS, SIMULATION_SEED, SIMULATION_START
from modules.detector import detect
from modules.model import AnomalyResult, get_model, score_batches
from modules.processing import process_batch
from modules.simulator import Scenario, SensorBatch, generate_batch

NORMAL_PREDICTION = AnomalyResult(0.1, 1)
OUTLIER = AnomalyResult(-0.2, -1)


def step(
    previous=None, *, gap=0, pressure=3, flows=None, minutes=2,
    start=SIMULATION_START, prediction=None,
):
    """Create a new validated batch using the preceding calculation and detection."""
    last_batch, last_detection = previous or (None, None)
    flat_lpm = dict.fromkeys(FLAT_IDS, 1.0)
    flat_lpm.update(flows or {})
    reading = SensorBatch(
        timestamp=last_batch.end_time if last_batch else start,
        elapsed_minutes=minutes,
        main_lpm=sum(flat_lpm.values()) + gap,
        flat_lpm=flat_lpm,
        pressure_bar=pressure,
    )
    batch = process_batch(reading, last_batch)
    return batch, detect(batch, last_detection, prediction)


@pytest.mark.parametrize("gap, pressure", [(0, 3), (2, 1.5), (-4, 1.5)])
def test_no_positive_gap_above_tolerance(gap, pressure):
    pair = None
    for _ in range(5):
        pair = step(pair, gap=gap, pressure=pressure, prediction=NORMAL_PREDICTION)
        assert pair[1].status == "Normal usage"
        assert not pair[1].active and not pair[1].new_alerts


@pytest.mark.parametrize("prediction", [None, NORMAL_PREDICTION, OUTLIER])
@pytest.mark.parametrize(
    "pressure, expected", [(1.99, "Suspected leakage"), (2.0, "Suspicious water loss")]
)
def test_persistent_gap_classification_is_independent_of_model(pressure, expected, prediction):
    pair = None
    for index in range(PERSISTENCE_READINGS):
        pair = step(pair, gap=5, pressure=pressure, prediction=prediction)
        if index < PERSISTENCE_READINGS - 1:
            assert pair[1].status in ("Monitoring imbalance", "General anomaly")
    batch, result = pair
    assert result.status == expected
    assert result.active == result.new_alerts
    alert, = result.active
    assert alert.timestamp == batch.end_time
    assert alert.flat_id is None
    assert alert.severity in ("High", "Warning")
    assert alert.evidence["consecutive_readings"] == 3
    assert alert.evidence["pressure_bar"] == pressure
    assert "5.00 L/min" in alert.explanation and "bar" in alert.explanation
    assert "theft" not in alert.explanation.lower()


def test_streak_resets_and_continuing_gap_updates_without_duplicates():
    pair = step(gap=5)
    pair = step(pair, gap=5)
    pair = step(pair, gap=2)
    assert pair[1].gap_streak == 0
    for _ in range(3):
        pair = step(pair, gap=6)
    repeated = step(pair, gap=7)
    assert not repeated[1].new_alerts
    assert repeated[1].active[0].evidence["imbalance_lpm"] == 7
    assert pair[1].active[0].evidence["imbalance_lpm"] == 6
    changed = step(repeated, gap=7, pressure=1.5)
    assert changed[1].new_alerts[0].kind == "Suspected leakage"
    cleared = step(changed)
    assert cleared[1].status == "Normal usage"
    for _ in range(3):
        cleared = step(cleared, gap=7, pressure=1.5)
    assert len(cleared[1].new_alerts) == 1


def test_advisory_only_when_model_has_no_rule_explanation():
    pair = step(prediction=OUTLIER)
    advisory, = pair[1].new_alerts
    assert advisory.kind == "General anomaly"
    assert advisory.severity == "Advisory"
    assert advisory.evidence["decision_score"] == -0.2
    assert "-0.2000" in advisory.explanation
    assert not step(pair, prediction=OUTLIER)[1].new_alerts
    assert not step(pair, prediction=NORMAL_PREDICTION)[1].active


def test_strict_daily_limit_multiple_flats_and_coexisting_loss():
    pair = step(gap=5, flows={"A101": 10, "A104": 10}, minutes=50)
    assert pair[0].today.flat_l["A104"] == 500
    assert not pair[1].active
    pair = step(pair, gap=5, prediction=NORMAL_PREDICTION)
    assert {alert.flat_id for alert in pair[1].new_alerts} == {"A101", "A104"}
    for alert in pair[1].active:
        assert alert.kind == "Overuse"
        assert alert.evidence == {"daily_l": 502, "limit_l": 500}
        assert alert.flat_id in alert.explanation and "500 L" in alert.explanation
    pair = step(pair, gap=5, prediction=OUTLIER)
    assert len(pair[1].active) == 3
    assert [alert.kind for alert in pair[1].new_alerts] == ["Suspicious water loss"]


def test_midnight_closing_event_retained_once_and_daily_limit_resets():
    start = datetime(2026, 1, 1, 23, 9)
    pair = step(start=start, flows={"A102": 10}, minutes=50)
    pair = step(pair, flows={"A102": 10})
    assert pair[0].today.flat_l["A102"] == 10
    assert not pair[1].active
    closing, = pair[1].new_alerts
    assert closing.timestamp == datetime(2026, 1, 2)
    assert closing.usage_day == start.date()
    assert closing.evidence["daily_l"] == 510
    next_day = step(pair, flows={"A102": 10}, minutes=50)
    assert next_day[1].new_alerts[0].usage_day == datetime(2026, 1, 2).date()


def test_active_overuse_does_not_repeat_at_midnight():
    pair = step(start=datetime(2026, 1, 1, 23, 8), flows={"A102": 11}, minutes=50)
    assert pair[1].active
    pair = step(pair)
    assert not pair[1].active and not pair[1].new_alerts


def test_duplicate_cannot_advance_persistence():
    batch, result = step(gap=5)
    with pytest.raises(ValueError, match="consecutive"):
        detect(batch, result)
    assert result.gap_streak == 1


@pytest.mark.parametrize(
    "scenario, steps, expected",
    [
        (Scenario.NORMAL, 15, "Normal usage"),
        (Scenario.LEAKAGE, 3, "Suspected leakage"),
        (Scenario.SUSPECTED_THEFT, 3, "Suspicious water loss"),
        (Scenario.OVERUSE, 14, "Overuse"),
    ],
)
def test_end_to_end_demo(scenario, steps, expected):
    rng = Random(SIMULATION_SEED)
    batch = result = None
    start = SIMULATION_START
    for _ in range(steps):
        batch = process_batch(generate_batch(scenario, start, rng), batch)
        prediction, = score_batches(get_model(), [batch])
        result = detect(batch, result, prediction)
        start = batch.end_time
        if scenario == Scenario.NORMAL:
            assert result.status == "Normal usage"
            assert not result.active and not result.new_alerts
    assert result.status == expected
    if scenario == Scenario.OVERUSE:
        assert result.new_alerts[0].flat_id == "A103"
        assert result.new_alerts[0].evidence["daily_l"] == 501.34
