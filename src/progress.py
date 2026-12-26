"""Shared, line-oriented progress reporting for long-running pipeline stages."""

import time
from collections.abc import Callable


def format_duration(seconds: float | None) -> str:
    if seconds is None:
        return "calculating"
    total_seconds = max(0, int(seconds + 0.5))
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours}h {minutes}m"
    if minutes:
        return f"{minutes}m {seconds}s"
    return f"{seconds}s"


class ProgressReporter:
    def __init__(self, label: str, total: int, unit: str = "photos",
                 interval_seconds: float = 2.0,
                 on_progress: Callable[[str], None] | None = None) -> None:
        if total < 0:
            raise ValueError("total must not be negative")
        self.label = label
        self.total = total
        self.unit = unit
        self.interval_seconds = interval_seconds
        self.on_progress = on_progress
        self.started_at = time.monotonic()
        self.last_reported = 0
        self.last_reported_at = self.started_at
        self._emit(0, self.started_at)

    def _emit(self, completed: int, now: float, detail: str | None = None) -> None:
        remaining = self.total - completed
        elapsed = max(0.0, now - self.started_at)
        eta = elapsed / completed * remaining if completed else (0 if not remaining else None)
        message = (
            f"PROGRESS | {self.label} | {completed}/{self.total} {self.unit} processed "
            f"| {remaining} left | elapsed {format_duration(elapsed)} "
            f"| ETA {format_duration(eta)}"
        )
        if detail:
            message += f" | {detail}"
        print(message, flush=True)
        if self.on_progress is not None:
            self.on_progress(message)
        self.last_reported = completed
        self.last_reported_at = now

    def update(self, completed: int, detail: str | None = None, force: bool = False) -> None:
        if completed < self.last_reported or completed > self.total:
            raise ValueError(f"completed must be between {self.last_reported} and {self.total}")
        now = time.monotonic()
        if completed == self.last_reported and completed != self.total:
            return
        should_report = (
            force
            or completed == 1
            or completed == self.total
            or now - self.last_reported_at >= self.interval_seconds
        )
        if should_report:
            self._emit(completed, now, detail)
