"""In-memory state for one Water Guard simulation. No browser or file I/O."""

import json
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from random import Random

import pandas as pd

from config import FLAT_IDS, MAX_HISTORY_ALERTS, MAX_HISTORY_BATCHES, PEAK_WINDOW_MINUTES
from modules.detector import Alert, Detection, detect
from modules.model import AnomalyResult, get_model, score_batches
from modules.processing import ProcessedBatch, process_batch
from modules.simulator import AUTO_SEQUENCE, Scenario, SensorBatch, generate_batch
from modules.timing import SessionClock, TimingMode

PEAK_WINDOW = timedelta(minutes=PEAK_WINDOW_MINUTES)


@dataclass(frozen=True)
class Sample:
    """A validated interval with the model output and resulting status."""

    batch: ProcessedBatch
    anomaly: AnomalyResult
    status: str
    active_count: int
    scenario: Scenario
    simulation_mode: str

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
            "simulation_mode": self.simulation_mode,
            "simulated_scenario": self.scenario.value,
        }


@dataclass
class SimulationSession:
    """Keep all mutable state in the browser session, including the random stream."""

    readings: deque[Sample] = field(default_factory=lambda: deque(maxlen=MAX_HISTORY_BATCHES))
    alerts: deque[Alert] = field(default_factory=lambda: deque(maxlen=MAX_HISTORY_ALERTS))
    detection: Detection | None = None
    auto_index: int = 0
    timer: SessionClock = field(default_factory=SessionClock)
    _rng: Random = field(default_factory=Random)
    _resuming: bool = field(default=False, init=False)
    _peaks: dict[str, deque[tuple[datetime, float]]] = field(
        default_factory=lambda: {flat: deque() for flat in FLAT_IDS}, init=False
    )

    @property
    def running(self) -> bool:
        return self.timer.running

    @property
    def clock(self) -> datetime:
        return self.timer.timestamp

    def start(self, now: float) -> None:
        """Start once, keeping earlier readings and totals when resuming."""
        if not self.running:
            self._resuming = bool(self.readings) and self.timer.mode == TimingMode.REAL_TIME
            self.timer.start(now)

    def pause(self) -> None:
        self.timer.pause()

    def tick(self, now: float, manual: Scenario | None = None) -> bool:
        """Accept one due interval. A missing manual choice selects automatic mode."""
        random_state = None
        try:
            interval = self.timer.interval(now)
            if interval is None:
                return False
            start, minutes = interval
            scenario = AUTO_SEQUENCE[self.auto_index] if manual is None else manual
            previous = self.readings[-1].batch if self.readings else None
            random_state = self._rng.getstate()
            reading = generate_batch(scenario, start, self._rng, minutes)
            if (not isinstance(reading, SensorBatch) or reading.timestamp != start
                    or reading.elapsed_minutes != minutes):
                raise ValueError("Meter data must match the requested clock interval")
            batch = process_batch(reading, previous, resumed=self._resuming)
            anomaly, = score_batches(get_model(), [batch])
            detection = detect(batch, self.detection, anomaly, resumed=self._resuming)
        except Exception:
            if random_state is not None:
                self._rng.setstate(random_state)
            self.pause()
            raise

        self.timer.accept(now, batch.end_time)
        self._resuming = False
        self.readings.append(Sample(
            batch, anomaly, detection.status, len(detection.active), scenario,
            simulation_mode="Automatic" if manual is None else "Manual",
        ))
        self.detection = detection
        self.alerts.extend(detection.new_alerts)
        self._update_peaks(batch)
        if manual is None:
            self.auto_index = (self.auto_index + 1) % len(AUTO_SEQUENCE)

        return True

    def _update_peaks(self, batch: ProcessedBatch) -> None:
        """Keep only peak candidates within 30 clock minutes, even beyond 500 rows."""
        cutoff = batch.end_time - PEAK_WINDOW
        for flat, flow in batch.reading.flat_lpm.items():
            candidates = self._peaks[flat]
            while candidates and candidates[0][0] <= cutoff:
                candidates.popleft()
            # A newer equal or higher reading will outlast these older values.
            while candidates and candidates[-1][1] <= flow:
                candidates.pop()
            candidates.append((batch.end_time, flow))

    @property
    def peaks(self) -> list[float]:
        """Return peak flow rates in dashboard flat order."""
        return [queue[0][1] if queue else 0.0 for queue in self._peaks.values()]

    def trend(self) -> pd.DataFrame:
        """Plot retained observations in the same time window as the peaks."""
        if not self.readings:
            return pd.DataFrame()
        cutoff = self.readings[-1].batch.end_time - PEAK_WINDOW
        recent = []
        for sample in reversed(self.readings):
            if sample.batch.end_time <= cutoff:
                break
            recent.append(sample.record())
        return pd.DataFrame.from_records(reversed(recent))

    def frame(self, limit: int | None = None) -> pd.DataFrame:
        """Only build the visible window on pages that do not need every reading."""
        samples = self.readings if limit is None else list(self.readings)[-limit:]
        return pd.DataFrame.from_records(sample.record() for sample in samples)

    def readings_csv(self) -> bytes:
        """Export retained intervals in chronological order."""
        return self._csv(self.frame()) if self.readings else b""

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
        return self._csv(rows)

    def _csv(self, rows: pd.DataFrame) -> bytes:
        """Preserve subsecond times and distinguish simulated clocks and sensor data."""
        rows["timing_mode"] = self.timer.mode.value
        rows["time_zone"] = "Asia/Kolkata"
        rows["data_source"] = "Virtual IoT simulation"
        for field_name in ("timestamp", "observed"):
            if field_name in rows:
                rows[field_name] = rows[field_name].map(lambda stamp: stamp.isoformat(sep=" "))
        return rows.to_csv(index=False).encode("utf-8")
