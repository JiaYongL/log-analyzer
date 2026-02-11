"""Cross-file state management for log analyzer."""

from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from .models import EventMarker, StateStats, TimedEvent


@dataclass
class PendingStart:
    """Represents an unmatched start marker waiting for its end marker."""

    event_name: str
    marker: EventMarker
    file_path: str
    line_number: int
    timestamp: datetime
    discovered_at: datetime = field(default_factory=datetime.now)

    def age_seconds(self, now: Optional[datetime] = None) -> float:
        """Get age of this pending start in seconds.

        Args:
            now: Current time (defaults to now)

        Returns:
            Age in seconds
        """
        if now is None:
            now = datetime.now()
        delta = now - self.discovered_at
        return delta.total_seconds()


class PendingStartQueue:
    """Manages collection of pending start markers.

    Uses FIFO (first-in-first-out) matching strategy by default.
    """

    def __init__(self):
        self._starts_by_event: defaultdict[str, deque[PendingStart]] = defaultdict(deque)
        self._total_count = 0

    def add_start(self, start: PendingStart) -> None:
        """Add a pending start marker.

        Args:
            start: PendingStart to add
        """
        self._starts_by_event[start.event_name].append(start)
        self._total_count += 1

    def find_matching_start(self, event_name: str) -> Optional[PendingStart]:
        """Find and remove the oldest pending start for an event (FIFO).

        Args:
            event_name: Name of event to match

        Returns:
            PendingStart if found, None otherwise
        """
        queue = self._starts_by_event[event_name]
        if not queue:
            return None

        self._total_count -= 1
        return queue.popleft()

    def peek_oldest(self, event_name: str) -> Optional[PendingStart]:
        """Look at the oldest pending start without removing it.

        Args:
            event_name: Name of event

        Returns:
            PendingStart if found, None otherwise
        """
        queue = self._starts_by_event[event_name]
        if not queue:
            return None
        return queue[0]

    def remove_start(self, event_name: str, start: PendingStart) -> bool:
        """Remove a specific pending start.

        Args:
            event_name: Name of event
            start: PendingStart to remove

        Returns:
            True if removed, False if not found
        """
        queue = self._starts_by_event[event_name]

        try:
            queue.remove(start)
            self._total_count -= 1
            return True
        except ValueError:
            return False

    def get_stale_starts(self, timeout_seconds: int, now: Optional[datetime] = None) -> list[PendingStart]:
        """Get all pending starts that have exceeded the timeout.

        Args:
            timeout_seconds: Timeout threshold in seconds
            now: Current time (defaults to now)

        Returns:
            List of stale PendingStart objects (not removed from queue)
        """
        stale = []

        for event_name, queue in self._starts_by_event.items():
            for start in queue:
                if start.age_seconds(now) > timeout_seconds:
                    stale.append(start)

        return stale

    def clear_stale(self, timeout_seconds: int, now: Optional[datetime] = None) -> list[PendingStart]:
        """Remove and return all stale pending starts.

        Args:
            timeout_seconds: Timeout threshold in seconds
            now: Current time (defaults to now)

        Returns:
            List of removed stale PendingStart objects
        """
        stale = self.get_stale_starts(timeout_seconds, now)

        for start in stale:
            self.remove_start(start.event_name, start)

        return stale

    def get_count(self, event_name: Optional[str] = None) -> int:
        """Get count of pending starts.

        Args:
            event_name: Specific event name, or None for total count

        Returns:
            Count of pending starts
        """
        if event_name:
            return len(self._starts_by_event[event_name])
        return self._total_count

    def get_all_starts(self) -> list[PendingStart]:
        """Get all pending starts (for flushing).

        Returns:
            List of all PendingStart objects
        """
        all_starts = []

        for queue in self._starts_by_event.values():
            all_starts.extend(queue)

        return all_starts

    def clear(self) -> None:
        """Clear all pending starts."""
        self._starts_by_event.clear()
        self._total_count = 0


class CrossFileStateManager:
    """Manages pending start markers across multiple files.

    This class handles:
    - Tracking unmatched start markers between files
    - Matching end markers with pending starts
    - Detecting and handling stale events
    - Enforcing pending event limits
    """

    def __init__(self, max_pending: int = 1000):
        """Initialize state manager.

        Args:
            max_pending: Maximum pending events before forcing flush
        """
        self._queue = PendingStartQueue()
        self._max_pending = max_pending
        self._stats = StateStats()

    def add_pending_start(self, start: PendingStart) -> None:
        """Add an unmatched start marker.

        Args:
            start: PendingStart to add
        """
        self._queue.add_start(start)

    def try_match_end(
        self,
        event_name: str,
        end_marker: EventMarker,
    ) -> Optional[TimedEvent]:
        """Try to match an end marker with a pending start.

        Args:
            event_name: Name of event
            end_marker: End marker to match

        Returns:
            TimedEvent if matched, None if no pending start found
        """
        start = self._queue.find_matching_start(event_name)

        if start is None:
            return None

        # Create TimedEvent
        event = TimedEvent(
            event_name=event_name,
            start_time=start.timestamp,
            end_time=end_marker.timestamp,
            start_file_path=start.file_path,
            end_file_path=end_marker.file_path,
            start_line_number=start.line_number,
            end_line_number=end_marker.line_number,
            is_complete=True,
        )

        self._stats.total_matched += 1
        return event

    def get_stale_events(self, timeout_seconds: int) -> list[PendingStart]:
        """Get events that have exceeded timeout.

        Args:
            timeout_seconds: Timeout threshold

        Returns:
            List of stale PendingStart objects
        """
        return self._queue.get_stale_starts(timeout_seconds)

    def clear_stale_events(self, timeout_seconds: int) -> list[TimedEvent]:
        """Remove stale events and convert to incomplete TimedEvents.

        Args:
            timeout_seconds: Timeout threshold

        Returns:
            List of incomplete TimedEvent objects
        """
        stale_starts = self._queue.clear_stale(timeout_seconds)

        incomplete_events = []
        for start in stale_starts:
            event = TimedEvent(
                event_name=start.event_name,
                start_time=start.timestamp,
                end_time=None,
                start_file_path=start.file_path,
                end_file_path=start.file_path,
                start_line_number=start.line_number,
                end_line_number=None,
                is_complete=False,
            )
            incomplete_events.append(event)
            self._stats.total_stale += 1

        return incomplete_events

    def flush_pending(self) -> list[TimedEvent]:
        """Force flush all pending events as incomplete.

        Returns:
            List of incomplete TimedEvent objects
        """
        all_starts = self._queue.get_all_starts()

        incomplete_events = []
        for start in all_starts:
            event = TimedEvent(
                event_name=start.event_name,
                start_time=start.timestamp,
                end_time=None,
                start_file_path=start.file_path,
                end_file_path=start.file_path,
                start_line_number=start.line_number,
                end_line_number=None,
                is_complete=False,
            )
            incomplete_events.append(event)

        self._queue.clear()
        self._stats.total_flushed += len(incomplete_events)

        return incomplete_events

    def get_pending_count(self) -> int:
        """Get current count of pending events.

        Returns:
            Count of pending start markers
        """
        return self._queue.get_count()

    def get_stats(self) -> StateStats:
        """Get statistics about state management.

        Returns:
            StateStats object
        """
        self._stats.pending_starts_count = self._queue.get_count()
        return self._stats

    def should_flush(self) -> bool:
        """Check if pending count exceeds maximum.

        Returns:
            True if flush is needed
        """
        return self._queue.get_count() >= self._max_pending

    def reset_stats(self) -> None:
        """Reset statistics counters."""
        self._stats = StateStats()
        self._stats.pending_starts_count = self._queue.get_count()
