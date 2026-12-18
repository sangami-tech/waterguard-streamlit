"""Display one session of live simulated Water Guard measurements."""

from collections.abc import Iterable
from html import escape
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config import (
    DAILY_LIMIT_L,
    FLAT_IDS,
    IMBALANCE_TOLERANCE_LPM,
    MAX_HISTORY_ALERTS,
    MAX_HISTORY_BATCHES,
    PEAK_WINDOW_MINUTES,
    PERSISTENCE_READINGS,
    REFRESH_SECONDS,
    SIMULATED_MINUTES,
)
from modules.detector import Alert
from modules.simulator import Scenario
from modules.storage import SimulationSession
from modules.timing import TimingMode

SCENARIOS = {
    "Normal usage": Scenario.NORMAL,
    "Leakage": Scenario.LEAKAGE,
    "Suspected theft": Scenario.SUSPECTED_THEFT,
    "Overuse": Scenario.OVERUSE,
}
SCENARIO_LABELS = {scenario: label for label, scenario in SCENARIOS.items()}

PAGES = {
    "Overview": ("Water Overview", "grid_view", "drop"),
    "Flat Monitoring": ("Flat Monitoring", "apartment", "building"),
    "Alerts": ("Alerts", "warning_amber", "warning"),
    "History": ("History", "history", "clock"),
}
ICONS = {
    "drop": '<path d="M12 2C9 6 4 11 4 15a8 8 0 0 0 16 0c0-4-5-9-8-13Z"/>',
    "building": '<path d="M2 22h20M5 22V3h10v19m0-13h5v13M8 7h1m2 0h1M8 11h1m2 0h1M8 15h1m2 0h1M9 22v-3h2v3"/>',
    "house": '<path d="m2 12 10-10 10 10m-17-3v12h5v-7h4v7h5V9m-3-3V3h3v6"/>',
    "warning": '<path d="M10.5 4Q12 1 13.5 4l9 15Q24 22 21 22H3q-3 0-1.5-3Z M12 9v5m0 4v.1"/>',
    "bell": '<path d="M3 18h18l-2-3v-5a7 7 0 0 0-14 0v5Zm6 3q3 4 6 0M12 1v2"/>',
    "trend": '<path d="m2 18 7-7 4 4 9-10m-6 0h6v6"/>',
    "bars": '<path d="M3 20v-5h4v5ZM10 20V9h4v11ZM17 20V3h4v17Z"/>',
    "gauge": '<path d="M3 19a10 10 0 1 1 18 0M12 15l5-7M5 13h1m6-7v1m-5 1 1 1m10 4h1"/><circle cx="12" cy="15" r="1"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
    "check": '<path d="m4 12 5 5L20 6" stroke-width="3"/>',
}


def icon(name: str, *, filled: bool = False) -> str:
    """Use a CSS mask because Streamlit filters inline SVG from HTML."""
    fill = "black" if filled else "none"
    shape = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="{fill}" '
        f'stroke="black" stroke-width="1.9" stroke-linecap="round" '
        f'stroke-linejoin="round">{ICONS[name]}</svg>'
    )
    return (f'<span class="wg-icon" aria-hidden="true" '
            f'style="mask-image:url(data:image/svg+xml,{quote(shape)})"></span>')


def header() -> None:
    """Load the dashboard theme and draw the brand above the navigation."""
    st.html(Path(__file__).with_name("dashboard.css"))
    st.html(f"""
        <div class="wg-brand">
          <div class="wg-logo">{icon("drop", filled=True)}{icon("check")}</div>
          <div><strong>WATER GUARD</strong>
            <div>AI-Powered Intelligent Water Theft, Leakage<br> and Overuse Detection System</div>
          </div>
        </div>""")


def navigation() -> str:
    """Use native Streamlit buttons for keyboard-accessible navigation."""
    state = st.session_state
    state.setdefault("page", "Overview")
    with st.container(key="navigation", horizontal=True, vertical_alignment="center"):
        for label, (_, symbol, _) in PAGES.items():
            st.button(
                label, icon=f":material/{symbol}:", key=f"nav_{symbol}",
                type="primary" if state.page == label else "secondary",
                on_click=state.update, kwargs={"page": label},
            )
        st.html('<span class="wg-sim">Simulated data</span>')
    return state.page


def page_title(page: str, session: SimulationSession) -> None:
    """Keep simulation status separate from active water alerts."""
    title, _, symbol = PAGES[page]
    status = "Simulation running" if session.running else (
        "Simulation paused" if session.readings else "System ready"
    )
    st.html(f"""
        <div class="wg-title">
          {icon(symbol, filled=symbol == "drop")}
          <div><h1>{title}</h1>
            <div>{icon("building")} Residential Building 01 · 5 Virtual Flats</div>
          </div>
          <strong class="wg-state">{status}</strong>
        </div>""")


def time_label(session: SimulationSession) -> str:
    """Describe the clock even when a table is scrolled away from the controls."""
    return "Simulated IST" if session.timer.mode == TimingMode.DEMO else "IST"


def clock_line(session: SimulationSession, scenario: Scenario | None) -> None:
    """Keep the timestamp and its meaning visible on all four pages."""
    demo = session.timer.mode == TimingMode.DEMO
    label = "Simulated time" if demo else "Real time"
    if not session.running and session.readings:
        label += " at last reading"
    action = "Save CSVs before Reset. Reset unlocks Timing Mode." if session.timer.locked else (
        "Start uses the current date and time in India."
    )
    scenario_label = "Current scenario" if session.running else "Last scenario"
    if not session.readings:
        scenario_label = "Scenario"
    caption = SCENARIO_LABELS[scenario] if scenario is not None else "Automatic selection"
    st.html(f"""
        <div class="wg-clock">
          <span>{label} · <b>{session.clock:%d %b %Y, %H:%M:%S} IST</b></span>
          <span>Virtual IoT · {scenario_label} · <b>{escape(caption)}</b></span>
          <span>{action}</span>
        </div>""")


def summary(row: pd.Series | None) -> None:
    """A dash means the session has no readings. Zero means the flow was idle."""
    def flow(field: str) -> str:
        return f"{row[field]:.2f}" if row is not None else "—"

    count = int(row.active_count) if row is not None else 0
    values = (
        ("blue", "drop", "Total Water Supply", flow("main_lpm"), "Litres / min"),
        ("teal", "house", "Recorded Consumption", flow("recorded_lpm"), "Litres / min"),
        ("orange", "warning", "Unaccounted Water Flow", flow("imbalance_lpm"), "Litres / min"),
        ("purple", "bell", "Active System Alerts", str(count),
         "Review alerts" if count else "No active alerts"),
    )
    cards = "".join(
        f'<section class="wg-card {color}">{icon(symbol)}'
        f'<div><span>{label}</span><strong>{value}</strong>{unit}</div></section>'
        for color, symbol, label, value, unit in values
    )
    st.html(f'<div class="wg-cards">{cards}</div>')


def chart_layout(figure: go.Figure) -> None:
    """Consistent units, accessible legends and hover labels on both charts."""
    figure.update_layout(
        height=222, margin=dict(l=12, r=17, t=12, b=0), template="none",
        paper_bgcolor="white", plot_bgcolor="white", hovermode="x unified",
        font=dict(family="Arial, sans-serif", size=13, color="#0a2a50"),
        legend=dict(orientation="h", x=0.5, xanchor="center", y=-0.18,
                    yanchor="top", font_size=13),
        xaxis=dict(showgrid=False, linecolor="#7997b5", fixedrange=True, automargin=True),
        yaxis=dict(title="Flow rate (L/min)", title_font_size=13, title_standoff=10,
                   gridcolor="#ccdeef",
                   rangemode="tozero", fixedrange=True, automargin=True, nticks=6),
    )


def trend_figure(recent: pd.DataFrame, clock_label: str) -> go.Figure:
    """Compare the two meters at the same end-of-interval timestamps."""
    figure = go.Figure()
    # Plot the IST wall times without browser conversion to a different local zone.
    starts = recent.timestamp.dt.tz_localize(None).tolist()
    observed = recent.observed.dt.tz_localize(None).tolist()
    times, supply, recorded = [], [], []
    for i, (start, end, main, used) in enumerate(zip(
        starts, observed, recent.main_lpm, recent.recorded_lpm, strict=True
    )):
        if i and start > observed[i - 1]:
            # Leave a visible gap across a pause without adding a history row.
            times.append(start)
            supply.append(None)
            recorded.append(None)
        times.append(end)
        supply.append(main)
        recorded.append(used)
    show_markers = len(observed) <= 60
    for label, values, color, dash in (
        ("Water supply", supply, "#0758ce", "solid"),
        ("Consumption", recorded, "#008268", "dash"),
    ):
        figure.add_scatter(
            x=times, y=values, name=label, connectgaps=False,
            mode="lines+markers" if show_markers else "lines",
            line=dict(color=color, width=3, dash=dash),
            marker=dict(color="white", line=dict(color=color, width=2), size=7),
            fill="tozeroy" if values is supply and len(times) == len(observed) else "none",
            fillcolor="#dcefff",
            hovertemplate="%{y:.2f} L/min<extra></extra>",
        )
    chart_layout(figure)
    figure.update_xaxes(tickformat="%H:%M:%S", hoverformat=f"%d %b %Y, %H:%M:%S {clock_label}",
                        nticks=5)
    # Plotly otherwise invents several sub-minute ticks around a single point.
    if len(recent) <= 6:
        figure.update_xaxes(tickmode="array", tickvals=observed)
    if recent[["main_lpm", "recorded_lpm"]].max().max() == 0:
        figure.update_yaxes(range=[0, 1])
    return figure


def flat_figure(recent: pd.DataFrame, peaks: list[float]) -> go.Figure:
    """Keep idle flats visible by comparing current flow with the recent peak."""
    fields = [f"{flat}_lpm" for flat in FLAT_IDS]
    current = recent.iloc[-1][fields].tolist()
    figure = go.Figure()
    for label, flows, color in (
        (f"{PEAK_WINDOW_MINUTES}-min peak", peaks, "#bcdcff"),
        ("Current flow", current, "#0676d9"),
    ):
        figure.add_bar(
            x=FLAT_IDS, y=flows, name=label, marker_color=color,
            hovertemplate="%{y:.2f} L/min<extra></extra>",
        )
    for flat, flow in zip(FLAT_IDS, current, strict=True):
        figure.add_annotation(
            x=flat, y=flow, text=f"<b>{flow:.2f}</b>", showarrow=False, yshift=12,
        )
    chart_layout(figure)
    figure.update_layout(barmode="overlay", bargap=0.42, barcornerradius=6)
    figure.update_yaxes(range=[0, max(1, max(peaks) * 1.28)])
    return figure


def heading(symbol: str, title: str, subtitle: str) -> None:
    st.html(f'<div class="wg-heading">{icon(symbol)}<div><h2>{title}</h2>{subtitle}</div></div>')


def charts(history: pd.DataFrame, session: SimulationSession) -> None:
    left, right = st.columns(2, gap="small")
    clock_type = time_label(session)
    for column, key, symbol, title, note in (
        (left, "trend", "trend", "Water Flow Trend",
         f"Supply vs. recorded consumption · {clock_type}"),
        (right, "flats", "bars", "Flat Consumption",
         f"Current flow and {PEAK_WINDOW_MINUTES}-minute peak · L/min"),
    ):
        with column, st.container(key=f"panel_{key}", gap=None):
            heading(symbol, title, note)
            if history.empty:
                message = ("Waiting for supply and meter readings" if key == "trend"
                           else "Waiting for the five flat meters")
                st.html(f'<div class="wg-empty">{icon(symbol)}{message}</div>')
            else:
                if key == "trend":
                    figure = trend_figure(history, clock_type)
                else:
                    figure = flat_figure(history, session.peaks)
                st.plotly_chart(figure, theme=None, key=key,
                                config={"displayModeBar": False})


def health(row: pd.Series | None, active: tuple[Alert, ...], session: SimulationSession) -> None:
    """Show the actual active evidence, including simultaneous events."""
    if row is None:
        ready = "Waiting for the first reading" if session.running else "Ready to simulate"
        timing = (f"Each update represents {SIMULATED_MINUTES} simulated minutes."
                  if session.timer.mode == TimingMode.DEMO else
                  "Consumption uses actual elapsed time.")
        st.html(f"""
            <section class="wg-health ready">
              <div class="wg-sign">{icon("clock")}</div>
              <div><h2>{ready}</h2>
                <div>Readings update about every {REFRESH_SECONDS} seconds. {timing}</div>
              </div>
            </section>""")
        return

    status = row.status
    normal = status == "Normal usage"
    if active:
        level = "high" if any(a.severity == "High" for a in active) else "warn"
        explanation = "".join(f"<div>{escape(a.explanation)}</div>" for a in active)
    elif normal:
        level = "good"
        explanation = f"<div>The gap is within the {IMBALANCE_TOLERANCE_LPM:g} L/min tolerance.</div>"
    else:
        level = "warn"
        explanation = (f"<div>Watching for {PERSISTENCE_READINGS} consecutive readings "
                       f"above {IMBALANCE_TOLERANCE_LPM:g} L/min.</div>")
    label = "Water usage is normal" if normal else escape(status)
    prediction = "Unusual" if row.prediction == -1 else "Typical"
    st.html(f"""
        <section class="wg-health {level}">
          <div class="wg-sign">{icon("check" if normal else "warning")}</div>
          <div><h2>System Health &amp; Alerts</h2><strong>{label}</strong>
            {explanation}
            <div class="wg-model">Isolation Forest · {prediction} pattern · Score {row.decision_score:.4f}</div>
          </div>
          <div class="wg-pressure">{icon("gauge")} Virtual pressure <b>{row.pressure_bar:.2f} bar</b></div>
        </section>""")


def flat_monitoring(row: pd.Series | None, clock_label: str) -> None:
    """Render all five flats with a common limit and explicit status text."""
    rows = []
    for flat in FLAT_IDS:
        used = row[f"{flat}_daily_l"] if row is not None else 0.0
        flow = format(row[f"{flat}_lpm"], ".2f") if row is not None else "—"
        over = used > DAILY_LIMIT_L
        percent = 100 * used / DAILY_LIMIT_L
        status = "Over limit" if over else "Within limit"
        if row is None:
            status = "Waiting"
        rows.append(f"""
            <tr><th>{flat}</th><td>{flow}</td><td>{used:.2f}</td>
            <td>{DAILY_LIMIT_L:g}</td><td><div class="wg-progress">
            <progress aria-hidden="true" value="{min(percent, 100):.1f}" max="100"></progress>{percent:.1f}%</div></td>
            <td><strong class="wg-pill {'warn' if over else 'good'}">
            {status}</strong></td></tr>""")
    with st.container(key="panel_usage"):
        day = f"{row.observed:%d %b %Y} · " if row is not None else ""
        heading("building", "Daily consumption", f"{day}{clock_label} · Daily litres reset at midnight")
        st.html(f"""
            <div class="wg-scroll"><table class="wg-table">
            <thead><tr><th>Flat</th><th>Flow (L/min)</th><th>Used (L)</th>
            <th>Limit (L)</th><th>Daily usage</th><th>Status</th></tr></thead>
            <tbody>{''.join(rows)}</tbody></table></div>""")


def events(alerts: Iterable[Alert], empty_message: str, clock_label: str) -> None:
    """Render structured alerts. The event time and the latest evidence may differ."""
    articles = []
    for alert in alerts:
        tone = {"High": "high", "Warning": "warn"}.get(alert.severity, "advisory")
        title = alert.kind + (f" · {alert.flat_id}" if alert.flat_id else "")
        articles.append(f"""
            <article class="wg-event">
              <strong class="wg-pill {tone}">{escape(alert.severity)}</strong>
              <div><strong>{escape(title)}</strong><div>{escape(alert.explanation)}</div></div>
              <time>{alert.timestamp:%d %b %Y, %H:%M:%S} {clock_label}</time>
            </article>""")
    if articles:
        st.html(f'<div class="wg-scroll" tabindex="0">{"".join(articles)}</div>')
    else:
        st.info(empty_message)


def history_table(session: SimulationSession) -> None:
    """Download a snapshot of each retained history without triggering a rerun."""
    clock_label = time_label(session)
    with st.container(key="panel_history"):
        heading("clock", "Session history",
                f"Up to {MAX_HISTORY_BATCHES} readings and {MAX_HISTORY_ALERTS} events · "
                "Pause before downloading both CSVs for the same snapshot.")
        with st.container(horizontal=True):
            st.download_button(
                "Download readings CSV", session.readings_csv(), "waterguard-readings.csv",
                mime="text/csv", disabled=not session.readings, on_click="ignore",
                icon=":material/download:", key="readings_csv", type="primary",
            )
            st.download_button(
                "Download alerts CSV", session.alerts_csv(), "waterguard-alerts.csv",
                mime="text/csv", disabled=not session.alerts, on_click="ignore",
                icon=":material/download:", key="alerts_csv",
            )
        heading("bars", "Sensor readings",
                f"{len(session.readings)} retained · Latest first · Flows in L/min · Pressure in bar")
        if session.readings:
            fields = {
                "observed": "Time", "simulation_mode": "Mode", "simulated_scenario": "Scenario",
                "main_lpm": "Supply", "recorded_lpm": "Recorded",
                "imbalance_lpm": "Gap", "pressure_bar": "Pressure",
                **{f"{flat}_lpm": flat for flat in FLAT_IDS}, "status": "Status",
            }
            rows = session.frame()[list(fields)].iloc[::-1].rename(columns=fields)
            rows["Time"] = rows.Time.dt.strftime(f"%d %b %Y, %H:%M:%S {clock_label}")
            rows["Scenario"] = rows.Scenario.map(SCENARIO_LABELS)
            table = rows.to_html(index=False, border=0, classes="wg-table",
                                 float_format="{:.2f}".format)
            st.html(f'<div class="wg-scroll" tabindex="0">{table}</div>')
        else:
            st.info("No readings yet. Press Start to begin the simulation.")
    with st.container(key="panel_log"):
        heading("bell", "Alert history", f"{len(session.alerts)} retained · One entry per new event")
        events(reversed(session.alerts), "No alerts have been recorded yet.", clock_label)


def render(page: str, session: SimulationSession) -> None:
    """Render a consistent view of the latest accepted interval."""
    active = session.detection.active if session.detection else ()
    if page in ("Overview", "Flat Monitoring"):
        history = session.trend() if page == "Overview" else session.frame(limit=1)
        row = None if history.empty else history.iloc[-1]
        if page == "Overview":
            summary(row)
            charts(history, session)
        else:
            flat_monitoring(row, time_label(session))
        health(row, active, session)
    elif page == "Alerts":
        with st.container(key="panel_alerts"):
            heading("warning", "Active alerts", "Current evidence from the latest reading")
            events(active, "No active alerts." if session.readings else "Press Start to check readings.",
                   time_label(session))
        with st.container(key="panel_log"):
            heading("bell", "Recent alerts", "Evidence when each event first appeared")
            events(reversed(session.alerts), "No alerts have been recorded yet.", time_label(session))
    else:
        history_table(session)

    st.html(f"""
        <div class="wg-footer"><strong>WATER GUARD</strong> &nbsp; | &nbsp; Smart Water Management
        <div>Virtual IoT simulation · {session.timer.mode.value} · {session.clock:%d %b %Y, %H:%M:%S} IST</div></div>
        """)
