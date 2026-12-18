"""Validate a complete reading before calculating balances or updating totals."""

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from math import isfinite
from sys import float_info

from config import FLAT_IDS
from modules.simulator import SensorBatch
from modules.timing import IST


def _check_value(name: str, value: float) -> None:
    """Reject invalid sensor inputs, including booleans masquerading as numbers."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    # Compare before converting to float so huge integers cannot overflow.
    if not 0 <= value <= float_info.max:
        raise ValueError(f"{name} must be finite and non-negative")


def validate_batch(batch: SensorBatch) -> datetime:
    """Check the shared simulation interval and all sensors. Return its end time."""
    if not isinstance(batch, SensorBatch):
        raise ValueError("A complete sensor batch is required")
    if not isinstance(batch.timestamp, datetime) or batch.timestamp.tzinfo not in (None, IST):
        raise ValueError("Use IST for live readings or a local offline example timestamp")
    _check_value("Elapsed minutes", batch.elapsed_minutes)
    try:
        end = batch.timestamp + timedelta(minutes=batch.elapsed_minutes)
    except OverflowError as error:
        raise ValueError("Interval exceeds the simulated clock range") from error
    if end <= batch.timestamp:
        raise ValueError("Elapsed minutes must advance the simulated clock")

    _check_value("Main flow", batch.main_lpm)
    _check_value("Pressure", batch.pressure_bar)
    if not isinstance(batch.flat_lpm, dict) or set(batch.flat_lpm) != set(FLAT_IDS):
        raise ValueError(f"Expected one flow for each of {', '.join(FLAT_IDS)}")
    for flat, flow in batch.flat_lpm.items():
        _check_value(flat, flow)
    return end


@dataclass(frozen=True)
class Volumes:
    """Litres for one interval, one simulated day or the entire run."""

    supply_l: float = 0.0
    flat_l: dict[str, float] = field(default_factory=lambda: dict.fromkeys(FLAT_IDS, 0.0))
    _carry_l: dict[str, float] = field(default_factory=dict, repr=False, compare=False)

    @property
    def recorded_l(self) -> float:
        return round(sum(self.flat_l.values()), 9)

    @property
    def imbalance_l(self) -> float:
        return round(self.supply_l - self.recorded_l, 9)

    def add(self, batch: SensorBatch, minutes: float) -> "Volumes":
        """Add flow times minutes, leaving the previous totals unchanged."""
        carry = {}

        def accumulate(meter: str, previous: float, flow: float) -> float:
            # Carry each meter's rounding remainder into its next interval.
            # Otherwise, 750 readings of 2/3 L incorrectly exceed 500 L.
            increment = flow * minutes + self._carry_l.get(meter, 0.0)
            total = round(previous + increment, 9)
            carry[meter] = increment - (total - previous)
            return total

        supply = accumulate("main", self.supply_l, batch.main_lpm)
        flats = {
            flat: accumulate(flat, self.flat_l[flat], batch.flat_lpm[flat])
            for flat in FLAT_IDS
        }
        if not isfinite(supply) or not isfinite(sum(flats.values())):
            raise ValueError("Calculated water volume is too large")
        return Volumes(supply, flats, carry)


@dataclass(frozen=True)
class ProcessedBatch:
    """Results for one step. Only dates touched by this step are retained."""

    reading: SensorBatch
    end_time: datetime
    recorded_lpm: float
    imbalance_lpm: float
    interval: Volumes
    cumulative: Volumes
    daily: dict[date, Volumes]

    @property
    def today(self) -> Volumes:
        """Totals for the simulated day at the end of this interval."""
        return self.daily[self.end_time.date()]


def check_continuity(start: datetime, last_end: datetime, resumed: bool) -> None:
    """Permit a forward gap only at an explicit real-time resume boundary."""
    if start.tzinfo == last_end.tzinfo:
        if start == last_end or (resumed and start.tzinfo == IST and start > last_end):
            return
    raise ValueError("Expected consecutive readings starting at the previous interval's end")


def process_batch(
    batch: SensorBatch, previous: ProcessedBatch | None = None, *, resumed: bool = False
) -> ProcessedBatch:
    """Reject duplicates, overlaps and unplanned gaps before changing totals."""
    end = validate_batch(batch)
    if previous is not None:
        check_continuity(batch.timestamp, previous.end_time, resumed)

    recorded = round(sum(batch.flat_lpm.values(), 0.0), 9)
    if not isfinite(recorded):
        raise ValueError("Total recorded flow is too large")
    # Use the same clock precision for interval, cumulative and daily volumes.
    elapsed = (end - batch.timestamp).total_seconds() / 60
    interval = Volumes().add(batch, elapsed)
    cumulative = previous.cumulative.add(batch, elapsed) if previous else interval

    # Allocate each part of a crossing interval to the correct calendar day.
    daily = {}
    start = batch.timestamp
    today = previous.today if previous and previous.end_time.date() == start.date() else Volumes()
    while start.date() < end.date():
        midnight = datetime.combine(start.date() + timedelta(days=1), time.min, start.tzinfo)
        minutes = (midnight - start).total_seconds() / 60
        daily[start.date()] = today.add(batch, minutes)
        start = midnight
        today = Volumes()
    daily[end.date()] = today.add(batch, (end - start).total_seconds() / 60)

    return ProcessedBatch(
        reading=batch,
        end_time=end,
        recorded_lpm=recorded,
        imbalance_lpm=round(batch.main_lpm - recorded, 9),
        interval=interval,
        cumulative=cumulative,
        daily=daily,
    )
