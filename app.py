"""Local Streamlit entry point for Water Guard's live synthetic simulation."""

from time import monotonic

import streamlit as st

from config import REFRESH_SECONDS
from modules import dashboard
from modules.simulator import Scenario
from modules.storage import SimulationSession
from modules.timing import TimingMode

st.set_page_config(page_title="Water Guard", page_icon="💧", layout="wide")


def reset() -> None:
    """Clear just this run. Keep navigation and the user's selected controls."""
    st.session_state.simulation = SimulationSession()
    st.session_state.update_failed = False


def start() -> None:
    st.session_state.update_failed = False
    st.session_state.simulation.start(monotonic())


def controls(session: SimulationSession) -> Scenario | None:
    """Keep the controls outside the timer fragment so inputs stay interactive."""
    manual = None
    with st.container(key="controls", horizontal=True, vertical_alignment="bottom"):
        timing = st.selectbox(
            "Timing Mode", [mode.value for mode in TimingMode], key="timing",
            width=241, disabled=session.timer.locked,
            help="Reset to switch clocks. Save your CSV files first.",
        )
        session.timer.select(TimingMode(timing))
        mode = st.selectbox(
            "Simulation Mode", ["Manual", "Automatic"], key="mode", width=155,
        )
        if mode == "Manual":
            label = st.selectbox(
                "Simulation Scenario", list(dashboard.SCENARIOS), key="scenario", width=195,
            )
            manual = dashboard.SCENARIOS[label]
        else:
            st.selectbox(
                "Simulation Scenario", ["All scenarios"], key="all_scenarios",
                width=195, disabled=True,
            )
        st.button("Start", icon=":material/play_arrow:", key="start", on_click=start,
                  disabled=session.running)
        st.button("Pause", icon=":material/pause:", key="pause", on_click=session.pause,
                  disabled=not session.running)
        st.button("Reset", icon=":material/restart_alt:", key="reset", on_click=reset,
                  help="Download your CSVs first. Reset clears all readings, totals and alerts.")
    return manual


def main() -> None:
    """One independent simulation per session, refreshed only while running."""
    state = st.session_state
    if "simulation" not in state:
        reset()
    session = state.simulation
    dashboard.header()
    page = dashboard.navigation()
    dashboard.page_title(page, session)
    manual = controls(session)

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
        current = session.readings[-1].scenario if session.readings else manual
        dashboard.clock_line(session, current)
        dashboard.render(page, session)

    render_live()


if __name__ == "__main__":
    main()
