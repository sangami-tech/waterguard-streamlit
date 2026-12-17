"""In-memory state for one Water Guard simulation. No browser or file I/O."""

import json
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from random import Random

import pandas as pd

from config import (
    MAX_HISTORY_ALERTS,
    MAX_HISTORY_BATCHES,
    REFRESH_SECONDS,
    SIMULATION_SEED,
    SIMULATION_START,
)
from modules.detector import Alert, Detection, detect
from modules.model import AnomalyResult, get_model, score_batches
from modules.processing import ProcessedBatch, process_batch
from modules.simulator import AUTO_SEQUENCE, Scenario, generate_batch


@dataclass(frozen=True)
class Sample:
    """A validated interval with the model output and resulting status."""

    batch: ProcessedBatch
    anomaly: AnomalyResult
    status: str
    active_count: int
    scenario: Scenario

    def record(self) -> dict:
        """Use the same measurements for charts, tables and CSV downloads."""
        batch = self.batch
        reading = batch.reading
        return {
            "timestamp": reading.timestamp,
            "observed": batch.end_time,
            "elapsed_minutes": reading.elapsed_minutes,
            "main_lpm": reading.main_lpm,
            "recorded_lpm": batch.recorded_lpm,
            "imbalance_lpm": batch.imbalance_lpm,
            "pressure_bar": reading.pressure_bar,
            **{f"{flat}_lpm": flow for flat, flow in reading.flat_lpm.items()},
            **{f"{flat}_daily_l": total for flat, total in batch.today.flat_l.items()},
            **{f"{flat}_cumulative_l": total for flat, total in batch.cumulative.flat_l.items()},
            "interval_recorded_l": batch.interval.recorded_l,
            "cumulative_supply_l": batch.cumulative.supply_l,
            "cumulative_recorded_l": batch.cumulative.recorded_l,
            "cumulative_imbalance_l": batch.cumulative.imbalance_l,
            "decision_score": self.anomaly.score,
            "prediction": self.anomaly.prediction,
            "status": self.status,
            "active_count": self.active_count,
            "simulated_scenario": self.scenario.value,
        }


@dataclass
class SimulationSession:
    """Keep all mutable state in the browser session, including the random stream."""

    readings: deque[Sample] = field(default_factory=lambda: deque(maxlen=MAX_HISTORY_BATCHES))
    alerts: deque[Alert] = field(default_factory=lambda: deque(maxlen=MAX_HISTORY_ALERTS))
    detection: Detection | None = None
    auto_index: int = 0
    _rng: Random = field(default_factory=lambda: Random(SIMULATION_SEED))
    _due: float | None = None

    @property
    def running(self) -> bool:
        return self._due is not None

    @property
    def clock(self) -> datetime:
        return self.readings[-1].batch.end_time if self.readings else SIMULATION_START

    def start(self, now: float) -> None:
        """Start immediately on an empty session. Resume without counting paused time."""
        if not self.running:
            self._due = now + REFRESH_SECONDS if self.readings else now

    def pause(self) -> None:
        self._due = None

    def tick(self, now: float, manual: Scenario | None = None) -> bool:
        """Accept one due interval. A missing manual choice selects automatic mode."""
        if self._due is None or now < self._due:
            return False

        scenario = AUTO_SEQUENCE[self.auto_index] if manual is None else manual
        previous = self.readings[-1].batch if self.readings else None
        random_state = self._rng.getstate()
        try:
            reading = generate_batch(scenario, self.clock, self._rng)
            batch = process_batch(reading, previous)
            anomaly, = score_batches(get_model(), [batch])
            detection = detect(batch, self.detection, anomaly)
        except Exception:
            # A rejected interval can be retried from exactly the same inputs.
            self._rng.setstate(random_state)
            self.pause()
            raise

        self.readings.append(Sample(
            batch, anomaly, detection.status, len(detection.active), scenario
        ))
        self.detection = detection
        self.alerts.extend(detection.new_alerts)
        if manual is None:
            self.auto_index = (self.auto_index + 1) % len(AUTO_SEQUENCE)

        # Stay aligned with the timer under small delays. Skip missed refreshes
        # after a long stall instead of producing a burst of synthetic readings.
        self._due += REFRESH_SECONDS
        if self._due <= now:
            self._due = now + REFRESH_SECONDS
        return True

    def frame(self, limit: int | None = None) -> pd.DataFrame:
        """Only build the visible window on pages that do not need every reading."""
        samples = self.readings if limit is None else list(self.readings)[-limit:]
        return pd.DataFrame.from_records(sample.record() for sample in samples)

    def readings_csv(self) -> bytes:
        """Export retained intervals in chronological order."""
        return self.frame().to_csv(index=False).encode("utf-8") if self.readings else b""

    def alerts_csv(self) -> bytes:
        """Keep the original event evidence, including the day for overuse."""
        if not self.alerts:
            return b""
        rows = pd.DataFrame.from_records({
            "timestamp": alert.timestamp,
            "kind": alert.kind,
            "severity": alert.severity,
            "flat_id": alert.flat_id,
            "usage_day": alert.usage_day,
            "evidence": json.dumps(alert.evidence, sort_keys=True),
            "explanation": alert.explanation,
        } for alert in self.alerts)
        return rows.to_csv(index=False).encode("utf-8")
