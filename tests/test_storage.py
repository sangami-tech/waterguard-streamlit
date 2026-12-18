"""End-to-end checks of the live simulator, model, detector and session storage."""

import csv
import json
from dataclasses import replace
from datetime import timedelta
from io import StringIO
from random import Random

import pytest

from config import (
    FLAT_IDS,
    MAX_HISTORY_ALERTS,
    MAX_HISTORY_BATCHES,
    REFRESH_SECONDS,
    SIMULATED_MINUTES,
    SIMULATION_SEED,
    SIMULATION_START as OFFLINE_START,
)
from modules import storage, timing
from modules.model import AnomalyResult, get_model, score_batches
from modules.simulator import AUTO_SEQUENCE, Scenario, generate_batch
from modules.storage import SimulationSession
from modules.timing import IST, SessionClock, TimingMode

SIMULATION_START = OFFLINE_START.replace(tzinfo=IST)


@pytest.fixture(autouse=True)
def demo_start(monkeypatch):
    monkeypatch.setattr(timing, "ist_now", lambda: SIMULATION_START)


def demo_session():
    """Reproduce the original numerical fixtures without seeding live sessions."""
    return SimulationSession(timer=SessionClock(TimingMode.DEMO), _rng=Random(SIMULATION_SEED))


def advance(session, steps, choice=None, start=0):
    """Move a monotonic test clock, never sleeping between samples."""
    session.start(start * REFRESH_SECONDS)
    for step in range(start, start + steps):
        assert session.tick((step + 1) * REFRESH_SECONDS, choice)


def csv_rows(data):
    return list(csv.DictReader(StringIO(data.decode("utf-8"))))


@pytest.mark.parametrize(("scenario", "status"), [
    (Scenario.NORMAL, "Normal usage"),
    (Scenario.LEAKAGE, "Suspected leakage"),
    (Scenario.SUSPECTED_THEFT, "Suspicious water loss"),
    (Scenario.OVERUSE, "Overuse"),
])
def test_four_manual_runs_use_real_inference_and_continuous_time(scenario, status):
    session = demo_session()
    advance(session, 15, scenario)
    samples = list(session.readings)
    assert [s.anomaly for s in samples] == score_batches(get_model(), [s.batch for s in samples])
    assert all(sample.scenario == scenario for sample in samples)
    assert session.detection.status == samples[-1].status == status
    assert session.clock == SIMULATION_START + timedelta(minutes=15 * SIMULATED_MINUTES)
    if scenario == Scenario.NORMAL:
        assert not session.alerts and not session.detection.active
    else:
        events = [event for event in session.alerts if event.kind == status]
        assert len(events) == 1
        event, = events
        step = 14 if scenario == Scenario.OVERUSE else 3
        assert event.timestamp == samples[step - 1].batch.end_time
        assert session.detection.active[0].timestamp == session.clock
        if scenario == Scenario.OVERUSE:
            assert event.flat_id == "A103" and event.evidence["daily_l"] == 501.34


def test_automatic_cycle_repeats_and_manual_does_not_consume_automatic_steps():
    session = demo_session()
    steps = len(AUTO_SEQUENCE)
    advance(session, steps)
    assert tuple(sample.scenario for sample in session.readings) == AUTO_SEQUENCE
    assert set(AUTO_SEQUENCE) == set(Scenario)
    assert session.auto_index == 0
    assert [alert.kind for alert in session.alerts if alert.severity != "Advisory"] == [
        "Suspected leakage", "Suspicious water loss", "Overuse"
    ]
    advance(session, 3, Scenario.LEAKAGE, start=steps)
    assert session.detection.status == "Suspected leakage, Overuse"
    assert session.readings[-1].active_count == 2
    advance(session, 1, start=steps + 3)
    assert session.readings[-1].scenario == Scenario.NORMAL
    assert session.detection.status == "Overuse"
    assert session.auto_index == 1


def test_timer_ignores_repeated_reruns_and_does_not_backfill_delays():
    session = demo_session()
    assert not session.tick(0)
    session.start(0)
    session.start(0.5)
    for now in (0, 0.5, REFRESH_SECONDS - 0.01):
        assert not session.tick(now)
    assert session.tick(REFRESH_SECONDS)
    assert session.tick(500)
    assert not session.tick(500)
    session.pause()
    assert not session.tick(750)
    session.start(900)
    assert not session.tick(900)
    assert session.tick(900 + REFRESH_SECONDS)
    assert len(session.readings) == session.auto_index == 3


def test_sessions_do_not_share_alerts_clocks_or_random_generators():
    first, second = demo_session(), demo_session()
    advance(first, 4, Scenario.LEAKAGE)
    assert first.alerts and not second.alerts and not second.readings
    assert second.clock == SIMULATION_START and not second.running
    advance(second, 1, Scenario.LEAKAGE)
    assert first.readings[0] == second.readings[0]
    second.pause()
    assert first.running and first.detection.gap_streak == 4


@pytest.mark.parametrize("failure", ["sensor", "model"])
def test_rejected_step_pauses_and_can_retry_without_losing_data(monkeypatch, failure):
    session, reference = demo_session(), demo_session()
    advance(session, 7)
    advance(reference, 8)
    before = (session.clock, session.readings_csv(), session.alerts_csv(), session.detection)

    def invalid(*args):
        return replace(generate_batch(*args), main_lpm=-1.0)

    def unavailable(*args):
        raise RuntimeError("Model failed")

    with monkeypatch.context() as patch:
        if failure == "sensor":
            patch.setattr(storage, "generate_batch", invalid)
        else:
            patch.setattr(storage, "score_batches", unavailable)
        with pytest.raises((ValueError, RuntimeError)):
            session.tick(8 * REFRESH_SECONDS)
    assert not session.running and session.auto_index == 7
    assert (session.clock, session.readings_csv(), session.alerts_csv(), session.detection) == before
    session.start(100)
    assert session.tick(100 + REFRESH_SECONDS)
    assert session.readings == reference.readings and session.alerts == reference.alerts


def test_bounds_keep_old_totals_and_midnight_closes_the_right_day(monkeypatch):
    # Isolate storage under load. Alternate model verdicts to create many events.
    def alternate(_forest, batches):
        unusual = batches[0].reading.timestamp.minute % 4 == 0
        return [AnomalyResult(-0.1, -1) if unusual else AnomalyResult(0.1, 1)]

    monkeypatch.setattr(storage, "score_batches", alternate)
    session = demo_session()
    to_midnight = (24 - SIMULATION_START.hour) * 60 // SIMULATED_MINUTES
    advance(session, to_midnight - 1, Scenario.NORMAL)
    assert len(session.readings) == MAX_HISTORY_BATCHES
    assert len(session.alerts) == MAX_HISTORY_ALERTS
    assert session.alerts[0].timestamp > SIMULATION_START + timedelta(hours=1)
    prior = session.readings[-1].batch
    assert prior.today == prior.cumulative
    assert prior.today.recorded_l > sum(s.batch.interval.recorded_l for s in session.readings)
    advance(session, 1, Scenario.OVERUSE, start=to_midnight - 1)
    last = session.readings[-1].batch
    assert last.end_time.hour == last.end_time.minute == 0
    assert last.today.recorded_l == 0
    assert last.cumulative.recorded_l == pytest.approx(prior.cumulative.recorded_l
                                                     + last.interval.recorded_l)
    assert len(csv_rows(session.readings_csv())) == MAX_HISTORY_BATCHES
    assert len(csv_rows(session.alerts_csv())) == MAX_HISTORY_ALERTS


def test_csv_snapshots_include_all_meters_and_only_new_alert_evidence():
    session = demo_session()
    assert not session.readings_csv() and not session.alerts_csv()
    advance(session, 15, Scenario.OVERUSE)
    readings = csv_rows(session.readings_csv())
    events = csv_rows(session.alerts_csv())
    assert len(readings) == 15
    assert len(events) == 2
    assert readings[0]["timestamp"] == str(SIMULATION_START)
    assert readings[-1]["observed"] == str(session.clock)
    for flat in FLAT_IDS:
        assert float(readings[-1][f"{flat}_lpm"]) == session.readings[-1].batch.reading.flat_lpm[flat]
        assert float(readings[-1][f"{flat}_daily_l"]) == session.readings[-1].batch.today.flat_l[flat]
    assert readings[-1]["status"] == events[-1]["kind"] == "Overuse"
    assert events[-1]["flat_id"] == "A103" and events[-1]["severity"] == "Warning"
    assert events[-1]["usage_day"] == "2026-01-01"
    assert json.loads(events[-1]["evidence"]) == {"daily_l": 501.34, "limit_l": 500.0}
    assert events[0]["explanation"] == session.alerts[0].explanation
    assert events[-1]["timestamp"] == readings[13]["observed"]
    assert len(session.readings) == 15 and len(session.alerts) == 2
