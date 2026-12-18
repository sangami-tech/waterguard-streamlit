"""Simulate the scheduler and wall clock independently without sleeping."""

from datetime import datetime, timedelta

import pytest

from modules import timing
from modules.timing import IST, SessionClock, TimingMode


@pytest.fixture
def wall(monkeypatch):
    origin = datetime(2026, 12, 18, 23, 59, 59, 250000, tzinfo=IST)

    def set_time(seconds):
        monkeypatch.setattr(timing, "ist_now", lambda: origin + timedelta(seconds=seconds))
        return timing.ist_now()

    set_time(0)
    return set_time


def test_live_timezone():
    current = timing.ist_now()
    assert current.tzinfo.key == "Asia/Kolkata"
    assert current.utcoffset() == timedelta(hours=5, minutes=30)


@pytest.mark.parametrize("mode", list(TimingMode))
def test_clock_start_late_tick_pause_and_resume(mode, wall):
    clock = SessionClock()
    assert clock.mode == TimingMode.REAL_TIME
    clock.select(mode)
    start = wall(12)
    clock.start(10)
    wall(13)
    clock.start(11)
    assert clock.timestamp == start and clock.interval(11.999) is None
    wall(15.25)
    minutes = 3.25 / 60 if mode == TimingMode.REAL_TIME else 2
    assert clock.interval(13.25) == (start, minutes)
    end = start + timedelta(minutes=minutes)
    clock.accept(13.25, end)
    assert clock.interval(13.25) is None
    clock.pause()
    resumed = wall(101)
    assert clock.timestamp == end and clock.interval(99) is None
    clock.start(99)
    wall(103)
    expected = (resumed, 2 / 60) if mode == TimingMode.REAL_TIME else (end, 2)
    assert clock.interval(101) == expected


def test_timing_change_requires_empty_stopped_session(wall):
    clock = SessionClock()
    clock.start(0)
    with pytest.raises(ValueError, match="Reset"):
        clock.select(TimingMode.DEMO)
    clock.pause()
    clock.select(TimingMode.DEMO)
    start = wall(30)
    clock.start(30)
    clock.accept(32, start + timedelta(minutes=2))
    clock.pause()
    with pytest.raises(ValueError, match="Reset"):
        clock.select(TimingMode.REAL_TIME)


def test_nonadvancing_wall_clock_cannot_create_a_reading(wall):
    clock = SessionClock()
    clock.start(10)
    wall(-1)
    with pytest.raises(ValueError, match="advance"):
        clock.interval(12)
    assert clock.last_observed is None
