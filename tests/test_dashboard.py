"""Connect real Streamlit controls to a new simulation in every test."""

import json
from pathlib import Path
from time import monotonic

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from config import FLAT_IDS, REFRESH_SECONDS, SIMULATION_START
from modules import storage
from modules.preview import BOOKMARKS, RECORDING, load_recording, preview_range
from modules.simulator import Scenario

APP = Path(__file__).resolve().parents[1] / "app.py"


@pytest.fixture
def app():
    page = AppTest.from_file(str(APP), default_timeout=20).run()
    assert not page.exception
    return page


def markup(app):
    """Read rendered HTML, excluding the stylesheet."""
    assert not app.exception
    return " ".join(block.value for block in app.get("html") if "<style>" not in block.value)


def make_due(app):
    """Advance the fragment's deadline for a rerun without a wall-clock wait."""
    session = app.session_state.simulation
    assert session.running
    session._due = monotonic() - REFRESH_SECONDS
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
    for _ in range(steps - 1):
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
    for step in range(1, 15):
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
    assert fresh.clock == SIMULATION_START and fresh.auto_index == 0
    assert not fresh.running and not fresh.alerts and not fresh.readings and fresh.detection is None
    assert "System ready" in markup(app) and not app.get("plotly_chart")
    assert app.selectbox(key="mode").value == "Automatic"
    app.button(key="nav_history").click().run()
    assert [b.disabled for b in app.get("download_button")] == [True, True]
    app.button(key="start").click().run()
    assert list(fresh.readings) == [first]


def test_selector_changes_and_reruns_do_not_create_readings(app):
    app.button(key="start").click().run()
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
    assert not app.exception and "paused" in app.error[0].value
    assert not app.button(key="start").disabled and app.button(key="pause").disabled
    assert not app.session_state.simulation.readings
    app.button(key="start").click().run()
    assert not app.error and len(app.session_state.simulation.readings) == 1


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
