"""Connect real Streamlit controls to a new simulation in every test."""

import csv
import json
from datetime import timedelta
from io import StringIO
from pathlib import Path
from time import monotonic

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from config import FLAT_IDS, REFRESH_SECONDS, SIMULATION_SEED, SIMULATION_START
from modules import storage, timing
from modules.preview import BOOKMARKS, RECORDING, load_recording, preview_range
from modules.simulator import Scenario
from modules.timing import IST, TimingMode

APP = Path(__file__).resolve().parents[1] / "app.py"


@pytest.fixture
def live_app():
    page = AppTest.from_file(str(APP), default_timeout=20).run()
    assert not page.exception
    return page


@pytest.fixture
def app(live_app, monkeypatch):
    """Run the original dashboard examples with explicit offline test inputs."""
    monkeypatch.setattr(timing, "ist_now", lambda: SIMULATION_START.replace(tzinfo=IST))
    live_app.selectbox(key="timing").select(TimingMode.DEMO.value).run()
    live_app.session_state.simulation._rng.seed(SIMULATION_SEED)
    return live_app


def markup(app):
    """Read rendered HTML, excluding the stylesheet."""
    assert not app.exception
    return " ".join(block.value for block in app.get("html") if "<style>" not in block.value)


def make_due(app):
    """Advance the fragment's deadline for a rerun without a wall-clock wait."""
    session = app.session_state.simulation
    assert session.running
    session.timer._due = monotonic() - REFRESH_SECONDS
    app.run()
    assert not app.exception


@pytest.mark.parametrize(("label", "scenario", "steps", "status"), [
    ("Normal usage", Scenario.NORMAL, 1, "Water usage is normal"),
    ("Leakage", Scenario.LEAKAGE, 3, "Suspected leakage"),
    ("Suspected theft", Scenario.SUSPECTED_THEFT, 3, "Suspicious water loss"),
    ("Overuse", Scenario.OVERUSE, 16, "Overuse"),
])
def test_summary_and_charts_use_the_same_live_interval(app, label, scenario, steps, status):
    app.selectbox(key="scenario").select(label).run()
    assert not app.session_state.simulation.readings
    app.button(key="start").click().run()
    for _ in range(steps):
        make_due(app)
    session = app.session_state.simulation
    assert len(session.readings) == steps
    assert all(sample.scenario == scenario for sample in session.readings)
    window = session.frame().tail(15)
    row = window.iloc[-1]
    html = markup(app)
    for field in ("main_lpm", "recorded_lpm", "imbalance_lpm"):
        assert f"<strong>{row[field]:.2f}</strong>" in html
    assert f"{row.pressure_bar:.2f} bar" in html
    assert f"<strong>{len(session.detection.active)}</strong>" in html
    assert f"Score {row.decision_score:.4f}" in html and status in html

    charts = [json.loads(chart.proto.spec) for chart in app.get("plotly_chart")]
    trend, bars = [chart["data"] for chart in charts]
    if steps == 1:
        assert charts[0]["layout"]["xaxis"]["tickvals"] == trend[0]["x"]
    assert trend[0]["y"] == window.main_lpm.tolist()
    assert trend[1]["y"] == window.recorded_lpm.tolist()
    assert bars[1]["x"] == list(FLAT_IDS)
    assert bars[1]["y"] == [row[f"{flat}_lpm"] for flat in FLAT_IDS]
    assert bars[0]["y"] == [window[f"{flat}_lpm"].max() for flat in FLAT_IDS]


def test_navigate_and_download_without_changing_the_paused_run(app):
    app.selectbox(key="scenario").select("Overuse").run()
    app.button(key="start").click().run()
    session = app.session_state.simulation
    for step in range(1, 16):
        assert session.tick(monotonic() + REFRESH_SECONDS * step, Scenario.OVERUSE)
    app.button(key="pause").click().run()
    for key, heading in [
        ("nav_apartment", "Daily consumption"),
        ("nav_warning_amber", "Recent alerts"),
        ("nav_history", "Sensor readings"),
        ("nav_grid_view", "Water Overview"),
    ]:
        app.button(key=key).click().run()
        html = markup(app)
        assert heading in html and "Simulated data" in html and "Simulation paused" in html
        assert "07:30" in html and "07:32" not in html
        assert app.selectbox(key="scenario").value == "Overuse"
        if key == "nav_apartment":
            assert all(flat in html for flat in FLAT_IDS)
            assert html.count("Over limit") == 1
        if key == "nav_warning_amber":
            assert "Overuse · A103" in html and "501.34 L" in html and "Warning" in html
            assert session.detection.active[0].explanation in html
        if key == "nav_history":
            assert html.count("501.34 L") == 1
            assert [b.disabled for b in app.get("download_button")] == [False, False]
            assert all(b.proto.url for b in app.get("download_button"))
    assert len(session.readings) == 15 and len(session.alerts) == 2


def test_automatic_pause_resume_reset_and_seeded_restart(app):
    app.selectbox(key="mode").select("Automatic").run()
    assert app.selectbox(key="all_scenarios").disabled
    assert app.button(key="pause").disabled
    app.button(key="start").click().run()
    assert app.button(key="start").disabled
    session = app.session_state.simulation
    make_due(app)
    first = session.readings[0]
    for _ in range(7):
        make_due(app)
    assert session.detection.status == "Suspected leakage" and session.alerts
    app.button(key="pause").click().run()
    assert "Simulation paused" in markup(app) and not session.running
    app.run()
    assert session.auto_index == len(session.readings) == 8
    app.button(key="start").click().run()
    make_due(app)
    assert len(session.readings) == 9 and session.detection.gap_streak == 4
    app.button(key="reset").click().run()
    fresh = app.session_state.simulation
    assert fresh.clock == SIMULATION_START.replace(tzinfo=IST) and fresh.auto_index == 0
    assert fresh.timer.mode == TimingMode.DEMO and not app.selectbox(key="timing").disabled
    assert not fresh.running and not fresh.alerts and not fresh.readings and fresh.detection is None
    assert "System ready" in markup(app) and not app.get("plotly_chart")
    assert app.selectbox(key="mode").value == "Automatic"
    app.button(key="nav_history").click().run()
    assert [b.disabled for b in app.get("download_button")] == [True, True]
    fresh._rng.seed(SIMULATION_SEED)
    app.button(key="start").click().run()
    make_due(app)
    assert list(fresh.readings) == [first]


def test_selector_changes_and_reruns_do_not_create_readings(app):
    app.button(key="start").click().run()
    make_due(app)
    session = app.session_state.simulation
    app.selectbox(key="scenario").select("Leakage").run()
    app.button(key="nav_history").click().run()
    assert len(session.readings) == 1
    assert [b.disabled for b in app.get("download_button")] == [False, True]
    make_due(app)
    assert session.readings[-1].scenario == Scenario.LEAKAGE
    assert len(session.readings) == 2
    app.button(key="pause").click().run()
    app.selectbox(key="mode").select("Automatic").run()
    assert len(session.readings) == 2 and not session.running


def test_invalid_update_stops_the_timer_and_allows_retry(app, monkeypatch):
    def fail(*args):
        raise ValueError("Invalid batch")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "generate_batch", fail)
        app.button(key="start").click().run()
        make_due(app)
    assert not app.exception and "paused" in app.error[0].value
    assert not app.button(key="start").disabled and app.button(key="pause").disabled
    assert not app.session_state.simulation.readings
    app.button(key="start").click().run()
    make_due(app)
    assert not app.error and len(app.session_state.simulation.readings) == 1


@pytest.mark.parametrize("mode", list(TimingMode))
@pytest.mark.parametrize("automatic", [True, False])
def test_clock_controls_pages_and_new_run(live_app, monkeypatch, mode, automatic):
    app = live_app
    assert app.selectbox(key="timing").value == TimingMode.REAL_TIME.value
    origin = SIMULATION_START.replace(tzinfo=IST, month=12, day=18, second=37)
    current = origin
    monkeypatch.setattr(timing, "ist_now", lambda: current)
    app.selectbox(key="timing").select(mode.value).run()
    if automatic:
        app.selectbox(key="mode").select("Automatic").run()
        assert app.selectbox(key="all_scenarios").disabled
    else:
        app.selectbox(key="scenario").select("Leakage").run()
    current += timedelta(seconds=10)
    start = current
    app.button(key="start").click().run()
    session = app.session_state.simulation
    assert not session.readings and session.clock == start
    assert app.selectbox(key="timing").disabled and "before Reset" in markup(app)
    steps = 8 if automatic else 3
    for _ in range(steps):
        current += timedelta(seconds=2)
        make_due(app)
    real = mode == TimingMode.REAL_TIME
    observed = current if real else start + timedelta(minutes=2 * steps)
    assert session.clock == observed
    assert session.detection.status == "Suspected leakage"
    assert "Leakage" in markup(app)
    trend = json.loads(app.get("plotly_chart")[0].proto.spec)["data"][0]
    assert trend["x"] == sorted(trend["x"])
    assert trend["x"][-1] == observed.replace(tzinfo=None).isoformat()
    app.button(key="pause").click().run()
    assert app.selectbox(key="timing").disabled
    for key in ["nav_apartment", "nav_warning_amber", "nav_history", "nav_grid_view"]:
        app.button(key=key).click().run()
        html = markup(app)
        assert mode.value in html and f"{observed:%d %b %Y, %H:%M:%S} IST" in html
        assert ("Real time" if real else "Simulated time") in html
        assert "Simulation paused" in html and "Virtual IoT" in html
        clock_label = "IST" if real else "Simulated IST"
        if key == "nav_apartment":
            assert f"{observed:%d %b %Y} · {clock_label}" in html
        if key in ("nav_warning_amber", "nav_history"):
            assert f"{observed:%d %b %Y, %H:%M:%S} {clock_label}" in html
        if key == "nav_grid_view":
            assert f"Supply vs. recorded consumption · {clock_label}" in html
    current += timedelta(hours=1)
    app.button(key="reset").click().run()
    fresh = app.session_state.simulation
    assert not app.selectbox(key="timing").disabled
    assert not fresh.readings and not fresh.alerts and fresh.peaks == [0] * 5
    other = TimingMode.DEMO if real else TimingMode.REAL_TIME
    app.selectbox(key="timing").select(other.value).run()
    app.button(key="start").click().run()
    assert fresh.timer.mode == other and fresh.clock == current
    assert fresh._rng.getstate() != session._rng.getstate()


@pytest.mark.parametrize("mode", list(TimingMode))
def test_history_and_downloads_preserve_each_reading_and_first_alert(live_app, monkeypatch, mode):
    """Compare rendered history with both files supplied to Streamlit at Pause."""
    app = live_app
    current = SIMULATION_START.replace(tzinfo=IST, second=37, microsecond=123456)
    monkeypatch.setattr(timing, "ist_now", lambda: current)
    payloads = {}
    download = st.download_button

    def capture(label, data, *args, **kwargs):
        payloads[kwargs["key"]] = data
        return download(label, data, *args, **kwargs)

    monkeypatch.setattr(st, "download_button", capture)
    app.selectbox(key="timing").select(mode.value).run()
    app.selectbox(key="mode").select("Automatic").run()
    session = app.session_state.simulation
    session._rng.seed(SIMULATION_SEED)
    app.button(key="start").click().run()
    current += timedelta(seconds=2)
    make_due(app)
    app.button(key="pause").click().run()
    app.selectbox(key="mode").select("Manual").run()
    app.selectbox(key="scenario").select("Suspected theft").run()
    assert "Last scenario · <b>Normal usage</b>" in markup(app)
    app.button(key="start").click().run()
    for _ in range(4):
        current += timedelta(seconds=2)
        make_due(app)
    app.button(key="pause").click().run()
    app.button(key="nav_warning_amber").click().run()
    html = markup(app)
    assert "Suspicious water loss" in html and "The cause is unknown." in html
    assert "for 4 readings" in html and "for 3 readings" in html
    app.button(key="nav_history").click().run()
    table = markup(app).split("<table", 1)[1].split("</table>", 1)[0]
    assert table.index("Suspected theft") < table.index("Normal usage")
    assert table.count("Manual") == 4 and table.count("Automatic") == 1
    assert payloads == {"readings_csv": session.readings_csv(), "alerts_csv": session.alerts_csv()}
    readings = list(csv.DictReader(StringIO(payloads["readings_csv"].decode())))
    events = list(csv.DictReader(StringIO(payloads["alerts_csv"].decode())))
    assert [r["simulation_mode"] for r in readings] == ["Automatic"] + ["Manual"] * 4
    assert [r["simulated_scenario"] for r in readings] == ["normal"] + ["suspected_theft"] * 4
    assert [r["observed"] for r in readings] == [
        sample.batch.end_time.isoformat(sep=" ") for sample in session.readings
    ]
    for row in readings + events:
        assert row["timing_mode"] == mode.value and row["time_zone"] == "Asia/Kolkata"
        assert row["timestamp"].endswith(".123456+05:30")
        assert row["data_source"] == "Virtual IoT simulation"
    event, = [e for e in events if e["kind"] == "Suspicious water loss"]
    assert event["severity"] == "Warning" and event["timestamp"] == readings[3]["observed"]
    assert json.loads(event["evidence"])["consecutive_readings"] == 3
    app.button(key="reset").click().run()
    assert not app.exception
    assert payloads == {"readings_csv": b"", "alerts_csv": b""}
    assert [b.disabled for b in app.get("download_button")] == [True, True]


@pytest.mark.parametrize("mode", list(TimingMode))
def test_m3_start_pause_resume_and_reset(live_app, monkeypatch, mode):
    """Check the simulation controls against A103's measured flow and a paused minute."""
    app = live_app
    current = SIMULATION_START.replace(tzinfo=IST)
    monkeypatch.setattr(timing, "ist_now", lambda: current)
    app.selectbox(key="timing").select(mode.value).run()
    app.selectbox(key="scenario").select("Overuse").run()
    app.button(key="start").click().run()
    session = app.session_state.simulation
    for _ in range(3):
        current += timedelta(seconds=2)
        make_due(app)
    app.button(key="pause").click().run()
    before = session.readings[-1].batch
    previous_rng = session._rng.getstate()
    current += timedelta(minutes=1)
    app.run()
    assert len(session.readings) == 3 and session.readings[-1].batch is before
    assert session._rng.getstate() == previous_rng
    app.button(key="start").click().run()
    assert len(session.readings) == 3
    current += timedelta(seconds=2)
    make_due(app)
    after = session.readings[-1].batch
    minutes = 2 / 60 if mode == TimingMode.REAL_TIME else 2
    assert after.reading.elapsed_minutes == minutes
    expected = before.today.flat_l["A103"] + after.reading.flat_lpm["A103"] * minutes
    assert after.today.flat_l["A103"] == pytest.approx(expected, abs=1e-8)
    app.button(key="reset").click().run()
    empty = app.session_state.simulation
    assert not empty.running and not empty.timer.locked
    assert not empty.readings and not empty.alerts and empty.detection is None
    assert empty.auto_index == 0 and empty._rng.getstate() != session._rng.getstate()
    current += timedelta(minutes=2)
    app.button(key="start").click().run()
    assert empty.clock == current and not empty.readings
    current += timedelta(seconds=2)
    make_due(app)
    fresh = empty.readings[-1].batch
    assert fresh.today == fresh.cumulative == fresh.interval


def test_real_trend_leaves_a_break_for_a_pause(live_app, monkeypatch):
    current = SIMULATION_START.replace(tzinfo=IST)
    monkeypatch.setattr(timing, "ist_now", lambda: current)
    live_app.button(key="start").click().run()
    current += timedelta(seconds=2)
    make_due(live_app)
    live_app.button(key="pause").click().run()
    current += timedelta(minutes=4)
    live_app.button(key="start").click().run()
    current += timedelta(seconds=2)
    make_due(live_app)
    trend = json.loads(live_app.get("plotly_chart")[0].proto.spec)["data"]
    for trace in trend:
        assert trace["y"][1] is None
        assert len(trace["x"]) == len(trace["y"]) == 3
        assert trace["x"] == sorted(trace["x"])
    assert len(live_app.session_state.simulation.readings) == 2


# Keep the original M3 fixture checks separate from the live app path.
def test_automatic_preview_includes_every_scenario():
    run = load_recording()
    start, end = preview_range(run, "Automatic", "Leakage")
    assert set(run.loc[start:end, "scenario"]) == set(BOOKMARKS)
    assert end == len(run) - 1


def test_preview_rejects_invalid_measurements(tmp_path):
    data = pd.read_csv(RECORDING)
    data.loc[data.run == 6, "pressure_bar"] = -1.0
    invalid = tmp_path / "invalid.csv"
    data.to_csv(invalid, index=False)
    with pytest.raises(ValueError, match="measurements"):
        load_recording(invalid)
