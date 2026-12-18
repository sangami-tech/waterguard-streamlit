"""Explain persistent supply gaps, daily overuse and unusual model scores."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from config import (
    DAILY_LIMIT_L,
    IMBALANCE_TOLERANCE_LPM,
    LOW_PRESSURE_BAR,
    PERSISTENCE_READINGS,
)
from modules.model import AnomalyResult
from modules.processing import ProcessedBatch, check_continuity


@dataclass(frozen=True)
class Alert:
    """Evidence observed at the end of an interval or the close of a day."""

    timestamp: datetime
    kind: str
    severity: str
    evidence: dict[str, float]
    explanation: str
    flat_id: str | None = None
    usage_day: date | None = None

    @property
    def key(self) -> tuple[str, str | None, date | None]:
        """A continuing event keeps its identity while the numbers change."""
        return self.kind, self.flat_id, self.usage_day


@dataclass(frozen=True)
class Detection:
    """Pass the last result to the next step. Keep only new alerts in history."""

    end_time: datetime
    gap_streak: int
    active: tuple[Alert, ...]
    new_alerts: tuple[Alert, ...]

    @property
    def status(self) -> str:
        if self.active:
            return ", ".join(dict.fromkeys(alert.kind for alert in self.active))
        if self.gap_streak:
            return "Monitoring imbalance"
        return "Normal usage"


def _loss_alert(batch: ProcessedBatch, streak: int) -> Alert:
    """Pressure distinguishes two explanations once the gap has persisted."""
    pressure = batch.reading.pressure_bar
    low = pressure < LOW_PRESSURE_BAR
    explanation = (
        f"Supply exceeds recorded flow by {batch.imbalance_lpm:.2f} L/min. "
        f"The gap has exceeded {IMBALANCE_TOLERANCE_LPM:g} L/min for {streak} readings. "
    )
    if low:
        explanation += (
            f"Pressure is {pressure:.2f} bar, below {LOW_PRESSURE_BAR:g} bar. "
            "Check for a possible leak."
        )
    else:
        explanation += (
            f"Pressure is {pressure:.2f} bar. Investigate the unexplained loss. "
            "The cause is unknown."
        )
    return Alert(
        timestamp=batch.end_time,
        kind="Suspected leakage" if low else "Suspicious water loss",
        severity="High" if low else "Warning",
        evidence={
            "imbalance_lpm": batch.imbalance_lpm,
            "tolerance_lpm": IMBALANCE_TOLERANCE_LPM,
            "consecutive_readings": streak,
            "pressure_bar": pressure,
            "low_pressure_bar": LOW_PRESSURE_BAR,
        },
        explanation=explanation,
    )


def _overuse_alerts(batch: ProcessedBatch) -> list[Alert]:
    """Check closing totals too, in case the final minutes crossed the limit."""
    alerts = []
    for day, totals in batch.daily.items():
        observed = batch.end_time
        if day < batch.end_time.date():
            observed = datetime.combine(day + timedelta(days=1), time.min, batch.end_time.tzinfo)
        for flat, litres in totals.flat_l.items():
            if litres > DAILY_LIMIT_L:
                alerts.append(Alert(
                    timestamp=observed,
                    kind="Overuse",
                    severity="Warning",
                    evidence={"daily_l": litres, "limit_l": DAILY_LIMIT_L},
                    explanation=(
                        f"{flat} used {litres:.2f} L on {day}, exceeding its "
                        f"{DAILY_LIMIT_L:g} L daily limit by {litres - DAILY_LIMIT_L:.2f} L."
                    ),
                    flat_id=flat,
                    usage_day=day,
                ))
    return alerts


def detect(
    batch: ProcessedBatch,
    previous: Detection | None = None,
    anomaly: AnomalyResult | None = None,
    *,
    resumed: bool = False,
) -> Detection:
    """Apply independent rules first. Omit anomaly for a rules-only evaluation."""
    if previous is not None:
        check_continuity(batch.reading.timestamp, previous.end_time, resumed)

    streak = 0
    if batch.imbalance_lpm > IMBALANCE_TOLERANCE_LPM:
        streak = (previous.gap_streak if previous else 0) + 1

    alerts = []
    if streak >= PERSISTENCE_READINGS:
        alerts.append(_loss_alert(batch, streak))
    alerts.extend(_overuse_alerts(batch))

    if not alerts and anomaly is not None and anomaly.is_anomaly:
        alerts.append(Alert(
            timestamp=batch.end_time,
            kind="General anomaly",
            severity="Advisory",
            evidence={
                "decision_score": anomaly.score,
                "imbalance_lpm": batch.imbalance_lpm,
                "pressure_bar": batch.reading.pressure_bar,
            },
            explanation=(
                f"Isolation Forest flagged an unusual pattern (score {anomaly.score:.4f}, "
                f"below zero). Gap {batch.imbalance_lpm:.2f} L/min, pressure "
                f"{batch.reading.pressure_bar:.2f} bar. The cause is unclear."
            ),
        ))

    # A closing-day event may occur before a loss observed at the interval end.
    # Stable ordering keeps the existing priority for equal timestamps.
    alerts.sort(key=lambda alert: alert.timestamp)
    previous_keys = {alert.key for alert in previous.active} if previous else set()
    new_alerts = tuple(alert for alert in alerts if alert.key not in previous_keys)
    # A closing-day event belongs in history but must not stay active after midnight.
    active = tuple(
        alert for alert in alerts
        if alert.usage_day is None or alert.usage_day == batch.end_time.date()
    )
    return Detection(batch.end_time, streak, active, new_alerts)
