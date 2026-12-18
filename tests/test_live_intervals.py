"""Exercise live meter sessions against a controllable IST clock."""

import csv
from dataclasses import replace
from datetime import datetime, timedelta
from io import StringIO
from random import Random

import pytest

from config import FLAT_IDS, MAX_HISTORY_BATCHES
from modules import storage, timing
from modules.model import AnomalyResult
from modules.simulator import AUTO_SEQUENCE, Scenario, SensorBatch, generate_batch
from modules.storage import SimulationSession
from modules.timing import IST, SessionClock, TimingMode

START = datetime(2026, 12, 18, 7, 15, 14, 152003, tzinfo=IST)


@pytest.fixture
def wall(monkeypatch):
    def set_time(seconds, origin=START):
        current = origin + timedelta(seconds=seconds)
        monkeypatch.setattr(timing, "ist_now", lambda: current)
        return current

    set_time(0)
    return set_time


@pytest.fixture
def constant_meter(monkeypatch):
    """Six litres per minute is exactly 0.1 litres per second."""
    def generate(scenario, timestamp, rng, minutes):
        flows = dict.fromkeys(FLAT_IDS, 0.0)
        flows["A103"] = 6.0
        return SensorBatch(timestamp, minutes, 6.0, flows, 3.0)

    monkeypatch.setattr(storage, "generate_batch", generate)


@pytest.mark.parametrize("mode", list(TimingMode))
def test_live_sessions_have_independent_fresh_random_streams(mode, wall):
    first, second = SimulationSession(), SimulationSession()
    assert first._rng.getstate() != second._rng.getstate()
    for run in (first, second):
        wall(0)
        run.timer.select(mode)
        run.start(0)
        for i in range(1, 5):
            wall(i * 2)
            assert run.tick(i * 2, Scenario.LEAKAGE)
    assert first.clock == second.clock
    assert [s.batch.reading for s in first.readings] != [s.batch.reading for s in second.readings]


def test_many_two_second_intervals_do_not_trigger_overuse_at_exactly_500_l(wall, monkeypatch):
    """A103 at 20 L/min for 25 active minutes reaches, but does not exceed, 500 L."""
    def meter(scenario, timestamp, rng, minutes):
        flows = dict.fromkeys(FLAT_IDS, 0.0)
        flows["A103"] = 20.0
        return SensorBatch(timestamp, minutes, 20.0, flows, 3.0)

    monkeypatch.setattr(storage, "generate_batch", meter)
    monkeypatch.setattr(storage, "score_batches", lambda *_: [AnomalyResult(0.1, 1)])
    session = SimulationSession()
    session.start(0)
    for seconds in range(2, 1501, 2):
        wall(seconds)
        assert session.tick(seconds, Scenario.OVERUSE)
    batch = session.readings[-1].batch
    assert batch.today.flat_l["A103"] == batch.cumulative.supply_l == 500.0
    assert not session.alerts
    wall(1502)
    assert session.tick(1502, Scenario.OVERUSE)
    assert session.readings[-1].batch.today.flat_l["A103"] == 500.666666667
    assert [alert.kind for alert in session.alerts] == ["Overuse"]


@pytest.mark.parametrize("mode", list(TimingMode))
@pytest.mark.parametrize("mismatch", ["timestamp", "duration"])
def test_meter_must_use_the_interval_requested_by_the_clock(mode, mismatch, wall, monkeypatch):
    def wrong_interval(scenario, start, rng, minutes):
        reading = generate_batch(scenario, start, rng, minutes)
        if mismatch == "timestamp":
            return replace(reading, timestamp=start - timedelta(minutes=1))
        return replace(reading, elapsed_minutes=minutes * 2)

    monkeypatch.setattr(storage, "generate_batch", wrong_interval)
    session = SimulationSession(timer=SessionClock(mode), _rng=Random(42))
    initial_state = session._rng.getstate()
    session.start(0)
    wall(2)
    with pytest.raises(ValueError, match="interval"):
        session.tick(2)
    assert not session.running and session.timer.last_observed is None
    assert not session.readings and not session.alerts and session.detection is None
    assert session._rng.getstate() == initial_state and session.auto_index == 0


@pytest.mark.parametrize("mode", list(TimingMode))
@pytest.mark.parametrize("manual", [None, Scenario.LEAKAGE])
def test_four_mode_combinations_with_real_model(mode, manual, wall):
    session = SimulationSession(timer=SessionClock(mode), _rng=Random(42))
    session.start(0)
    assert not session.tick(0, manual)
    for i in range(1, 38):
        wall(i * 2)
        assert session.tick(i * 2, manual)
        assert not session.tick(i * 2, manual)
    samples = list(session.readings)
    assert all(s.anomaly.prediction in (-1, 1) for s in samples)
    assert tuple(s.scenario for s in samples) == ((manual,) * 37 if manual else AUTO_SEQUENCE)
    duration = timedelta(seconds=2 if mode == TimingMode.REAL_TIME else 120)
    assert [s.batch.end_time for s in samples] == [START + i * duration for i in range(1, 38)]
    kinds = [alert.kind for alert in session.alerts]
    assert "Suspected leakage" in kinds
    assert ("Suspicious water loss" in kinds) == (manual is None)
    assert ("Overuse" in kinds) == (manual is None and mode == TimingMode.DEMO)


@pytest.mark.parametrize("mode", list(TimingMode))
def test_volume_and_pause_do_not_count_idle_time(mode, wall, constant_meter):
    session = SimulationSession(timer=SessionClock(mode))
    session.start(0)
    wall(2)
    assert session.tick(2)
    real = mode == TimingMode.REAL_TIME
    assert session.readings[-1].batch.interval.recorded_l == (0.2 if real else 12)
    wall(5.25)
    assert session.tick(5.25)
    session.pause()
    old = session.readings_csv()
    resumed = wall(3600)
    assert not session.tick(3600) and session.readings_csv() == old
    session.start(3600)
    wall(3602)
    assert session.tick(3602)
    batch = session.readings[-1].batch
    assert batch.reading.timestamp == (resumed if real else START + timedelta(minutes=4))
    assert batch.cumulative.recorded_l == (0.725 if real else 36)
    assert batch.today == batch.cumulative


@pytest.mark.parametrize("mode", list(TimingMode))
def test_midnight_split_uses_selected_clock(mode, wall, constant_meter):
    midnight = datetime(2026, 12, 19, tzinfo=IST)
    wall(-1, midnight)
    session = SimulationSession(timer=SessionClock(mode))
    session.start(0)
    wall(1, midnight)
    assert session.tick(2)
    batch = session.readings[-1].batch
    assert batch.daily[START.date()].recorded_l == 0.1
    assert batch.today.recorded_l == (0.1 if mode == TimingMode.REAL_TIME else 11.9)
    assert batch.end_time.tzinfo == IST


def test_real_pause_crosses_midnight_without_carrying_daily_usage(wall, constant_meter):
    session = SimulationSession()
    session.start(0)
    wall(2)
    assert session.tick(2)
    session.pause()
    wall(86400)
    session.start(86400)
    wall(86402)
    assert session.tick(86402)
    batch = session.readings[-1].batch
    assert batch.cumulative.recorded_l == 0.4 and batch.today.recorded_l == 0.2
    assert batch.today.flat_l["A103"] == 0.2


def test_late_real_reading_records_only_one_interval_and_closing_event(wall, constant_meter):
    midnight = datetime(2026, 12, 19, tzinfo=IST)
    wall(-5001, midnight)
    session = SimulationSession()
    session.start(0)
    wall(1, midnight)
    assert session.tick(5002)
    assert len(session.readings) == 1 and not session.detection.active
    alert, = session.alerts
    assert alert.kind == "Overuse" and alert.usage_day == START.date()
    assert alert.timestamp == midnight and alert.timestamp.tzinfo == IST
    assert alert.evidence["daily_l"] == 500.1


def test_backward_time_on_resume_preserves_last_valid_sample(wall):
    session = SimulationSession()
    session.start(0)
    wall(2)
    assert session.tick(2)
    session.pause()
    before = session.readings_csv()
    wall(-10)
    session.start(12)
    wall(-8)
    with pytest.raises(ValueError):
        session.tick(14)
    assert not session.running and session.readings_csv() == before
    assert session.clock == START + timedelta(seconds=2)


@pytest.mark.parametrize("mode", list(TimingMode))
def test_csv_includes_mode_and_exact_ist_times_for_both_histories(mode, wall):
    session = SimulationSession(timer=SessionClock(mode))
    session.start(0)
    for step in range(1, 5):
        wall(step * 2)
        assert session.tick(step * 2, Scenario.LEAKAGE)
    for blob, expected in (
        (session.readings_csv(), [s.batch.end_time for s in session.readings]),
        (session.alerts_csv(), [event.timestamp for event in session.alerts]),
    ):
        rows = list(csv.DictReader(StringIO(blob.decode("utf-8"))))
        assert rows and all(row["timing_mode"] == mode.value for row in rows)
        assert all(row["time_zone"] == "Asia/Kolkata" for row in rows)
        assert all("Virtual" in row["data_source"] for row in rows)
        times = [row.get("observed", row["timestamp"]) for row in rows]
        assert all(s.endswith("+05:30") for s in times)
        assert [datetime.fromisoformat(s) for s in times] == expected == sorted(expected)


@pytest.mark.parametrize(("mode", "steps"), [(TimingMode.REAL_TIME, 900), (TimingMode.DEMO, 15)])
def test_peak_window_survives_export_eviction_then_expires(mode, steps, wall, monkeypatch):
    # Use an obvious first peak and a constant baseline to expose off-by-one errors.
    def meter(scenario, timestamp, rng, minutes):
        value = 4.5 if timestamp == START else 1.5
        return SensorBatch(timestamp, minutes, value * 5, dict.fromkeys(FLAT_IDS, value), 3)

    monkeypatch.setattr(storage, "generate_batch", meter)
    monkeypatch.setattr(storage, "score_batches", lambda *_: [AnomalyResult(0.1, 1)])
    session = SimulationSession(timer=SessionClock(mode))
    session.start(0)
    for step in range(1, steps + 1):
        wall(step * 2)
        assert session.tick(step * 2)
    assert len(session.readings) == min(steps, MAX_HISTORY_BATCHES)
    assert session.peaks == [4.5] * 5
    wall((steps + 1) * 2)
    assert session.tick((steps + 1) * 2)
    assert session.peaks == [1.5] * 5
    trend = session.trend()
    assert trend.observed.is_monotonic_increasing
    assert trend.A101_lpm.max() == 1.5


def test_long_pause_expires_real_peaks_and_trend_without_adding_litres(wall):
    session = SimulationSession()
    session.start(0)
    wall(2)
    assert session.tick(2, Scenario.OVERUSE)
    first = session.readings[-1].batch.interval.recorded_l
    assert session.peaks[2] >= 16
    session.pause()
    wall(2100)
    session.start(2100)
    wall(2102)
    assert session.tick(2102, Scenario.NORMAL)
    assert session.peaks[2] <= 4.5
    batch = session.readings[-1].batch
    assert batch.cumulative.recorded_l == pytest.approx(first + batch.interval.recorded_l)
    assert len(session.trend()) == 1 and len(session.readings) == 2


@pytest.mark.parametrize("mode", list(TimingMode))
def test_midnight_alert_order_in_history_and_csv(mode, wall, monkeypatch):
    """One interval closes an over-limit day before the third loss reading ends."""
    midnight = datetime(2026, 12, 19, tzinfo=IST)

    def meter(scenario, timestamp, rng, minutes):
        loss = scenario == Scenario.LEAKAGE
        flows = dict.fromkeys(FLAT_IDS, 0.0)
        flows["A103"] = 4.5 if loss else 20.0
        return SensorBatch(timestamp, minutes, 9.5 if loss else 20.0, flows, 1.6 if loss else 3.0)

    monkeypatch.setattr(storage, "generate_batch", meter)
    monkeypatch.setattr(storage, "score_batches", lambda *_: [AnomalyResult(0.1, 1)])
    start = midnight - timedelta(minutes=29)
    wall(0, start)
    run = SimulationSession(timer=SessionClock(mode))
    run.start(0)
    # Delayed real updates and accelerated ticks both cover two minutes here.
    for i in range(1, 16):
        elapsed = i * (120 if mode == TimingMode.REAL_TIME else 2)
        wall(elapsed, start)
        assert run.tick(elapsed, Scenario.OVERUSE if i <= 12 else Scenario.LEAKAGE)
    overuse, leak = run.alerts
    assert overuse.kind == "Overuse" and overuse.timestamp == midnight
    assert overuse.usage_day == start.date() and overuse.evidence["daily_l"] == 502.5
    assert leak.kind == "Suspected leakage" and leak.timestamp == midnight + timedelta(minutes=1)
    assert run.detection.active == (leak,)
    assert run.readings[-1].batch.today.flat_l["A103"] == 4.5
    rows = list(csv.DictReader(StringIO(run.alerts_csv().decode())))
    assert [datetime.fromisoformat(row["timestamp"]) for row in rows] == [midnight, leak.timestamp]
    assert [row["usage_day"] for row in rows] == [str(start.date()), ""]
