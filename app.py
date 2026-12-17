"""Local Streamlit entry point for Water Guard's live synthetic simulation."""

from time import monotonic

import streamlit as st
from streamlit.delta_generator import DeltaGenerator

from config import REFRESH_SECONDS
from modules import dashboard
from modules.simulator import Scenario
from modules.storage import SimulationSession

st.set_page_config(page_title="Water Guard", page_icon="💧", layout="wide")

SCENARIOS = {
    "Normal usage": Scenario.NORMAL,
    "Leakage": Scenario.LEAKAGE,
    "Suspected theft": Scenario.SUSPECTED_THEFT,
    "Overuse": Scenario.OVERUSE,
}


def reset() -> None:
    """Clear just this run. Keep navigation and the user's selected controls."""
    st.session_state.simulation = SimulationSession()
    st.session_state.update_failed = False


def start() -> None:
    st.session_state.update_failed = False
    st.session_state.simulation.start(monotonic())


def controls(session: SimulationSession) -> tuple[Scenario | None, DeltaGenerator]:
    """Keep the controls outside the timer fragment so inputs stay interactive."""
    manual = None
    with st.container(key="controls", horizontal=True, vertical_alignment="center"):
        mode = st.selectbox(
            "Simulation mode", ["Manual", "Automatic"], key="mode",
            width=143, label_visibility="collapsed",
        )
        st.html('<div class="wg-label">Simulation Scenario</div>')
        if mode == "Manual":
            label = st.selectbox(
                "Simulation scenario", list(SCENARIOS), key="scenario",
                width=222, label_visibility="collapsed",
            )
            manual = SCENARIOS[label]
        else:
            st.selectbox(
                "Simulation scenario", ["All scenarios"], key="all_scenarios",
                width=222, label_visibility="collapsed", disabled=True,
            )
        st.button("Start", icon=":material/play_arrow:", key="start", on_click=start,
                  disabled=session.running)
        st.button("Pause", icon=":material/pause:", key="pause", on_click=session.pause,
                  disabled=not session.running)
        st.button("Reset", icon=":material/restart_alt:", key="reset", on_click=reset,
                  help="Clear readings and alerts and restart the simulated clock.")
        clock = st.empty()
    return manual, clock


def main() -> None:
    """One independent simulation per session, refreshed only while running."""
    state = st.session_state
    if "simulation" not in state:
        reset()
    session = state.simulation
    dashboard.header()
    page = dashboard.navigation()
    dashboard.page_title(page, session)
    manual, clock = controls(session)

    @st.fragment(run_every=REFRESH_SECONDS if session.running else None)
    def render_live() -> None:
        try:
            session.tick(monotonic(), manual)
        except (ValueError, OverflowError, RuntimeError):
            state.update_failed = True
            st.rerun()  # Rebuild the controls with the timer stopped.

        if state.update_failed:
            st.error("Simulation paused. The next reading could not be processed. "
                     "Your previous data are safe. Press Start to retry or Reset to clear.")
        caption = "Simulated time"
        if session.readings and manual is None:
            current = session.readings[-1].scenario
            caption = next(label for label, scenario in SCENARIOS.items() if scenario == current)
        clock.html(f'<div class="wg-clock">{caption} <b>{session.clock:%H:%M}</b></div>')
        dashboard.render(page, session)

    render_live()


if __name__ == "__main__":
    main()
