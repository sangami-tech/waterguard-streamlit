"""One refresh schedule and two clocks for a live virtual meter session."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from zoneinfo import ZoneInfo

from config import REFRESH_SECONDS, SIMULATED_MINUTES

IST = ZoneInfo("Asia/Kolkata")


class TimingMode(StrEnum):
    REAL_TIME = "Real-Time Mode"
    DEMO = "Accelerated Demo Mode"


def ist_now() -> datetime:
    """Read the wall clock in IST, independent of the server's local zone."""
    return datetime.now(IST)


@dataclass
class SessionClock:
    """Use monotonic seconds for scheduling and IST for meter intervals."""

    _mode: TimingMode = TimingMode.REAL_TIME
    _due: float | None = field(default=None, init=False)
    _anchor: datetime | None = field(default=None, init=False)
    last_observed: datetime | None = field(default=None, init=False)

    @property
    def mode(self) -> TimingMode:
        return self._mode

    @property
    def running(self) -> bool:
        return self._due is not None

    @property
    def locked(self) -> bool:
        return self.running or self.last_observed is not None

    @property
    def timestamp(self) -> datetime:
        """Display the active clock, or keep the last observation while paused."""
        return self._anchor or self.last_observed or ist_now()

    def select(self, mode: TimingMode) -> None:
        """Prevent mixing clocks in a single history, even while paused."""
        mode = TimingMode(mode)
        if mode != self.mode and self.locked:
            raise ValueError("Reset the session before changing Timing Mode.")
        self._mode = mode

    def start(self, now: float) -> None:
        """Wait one refresh from Start. Exclude the pause from the next interval."""
        if self.running:
            return
        if self.mode == TimingMode.DEMO and self.last_observed is not None:
            self._anchor = self.last_observed
        else:
            self._anchor = ist_now()
        self._due = now + REFRESH_SECONDS

    def pause(self) -> None:
        self._due = None
        self._anchor = None

    def interval(self, now: float) -> tuple[datetime, float] | None:
        """Propose one interval. A failed reading must not advance the clock."""
        if self._due is None or now < self._due or self._anchor is None:
            return None
        if self.mode == TimingMode.DEMO:
            return self._anchor, SIMULATED_MINUTES
        seconds = (ist_now() - self._anchor).total_seconds()
        if seconds <= 0:
            raise ValueError("The IST clock did not advance.")
        return self._anchor, seconds / 60

    def accept(self, now: float, observed: datetime) -> None:
        """Commit only a validated interval. Never replay missed timer ticks."""
        if self._due is None:
            raise RuntimeError("Cannot accept a reading while stopped.")
        self.last_observed = self._anchor = observed
        self._due += REFRESH_SECONDS
        if self._due <= now:
            self._due = now + REFRESH_SECONDS
