"""Tests for cross-file state management."""

import time
from datetime import datetime, timedelta

import pytest

from log_analyzer.models import EventMarker, TimedEvent
from log_analyzer.state import CrossFileStateManager, PendingStart, PendingStartQueue


def test_pending_start_creation():
    """Test creating a PendingStart."""
    marker = EventMarker(
        event_name="test_event",
        marker_type="start",
        timestamp=datetime.now(),
        line_number=10,
        file_path="/test/log.txt",
        matched_pattern="START",
    )

    pending = PendingStart(
        event_name=marker.event_name,
        marker=marker,
        file_path=marker.file_path,
        line_number=marker.line_number,
        timestamp=marker.timestamp,
    )

    assert pending.event_name == "test_event"
    assert pending.file_path == "/test/log.txt"
    assert pending.line_number == 10


def test_pending_start_age():
    """Test calculating age of pending start."""
    now = datetime.now()
    pending = PendingStart(
        event_name="test",
        marker=EventMarker(
            event_name="test",
            marker_type="start",
            timestamp=now,
            line_number=1,
            file_path="/test",
            matched_pattern="START",
        ),
        file_path="/test",
        line_number=1,
        timestamp=now,
        discovered_at=now - timedelta(seconds=100),
    )

    assert pending.age_seconds() >= 99  # Allow small timing differences
    assert pending.age_seconds() <= 101


def test_pending_start_queue_add():
    """Test adding pending starts to queue."""
    queue = PendingStartQueue()

    pending1 = PendingStart(
        event_name="event1",
        marker=EventMarker(
            event_name="event1", marker_type="start", timestamp=datetime.now(),
            line_number=1, file_path="/test", matched_pattern="START"
        ),
        file_path="/test",
        line_number=1,
        timestamp=datetime.now(),
    )

    queue.add_start(pending1)

    assert queue.get_count() == 1
    assert queue.get_count("event1") == 1
    assert queue.get_count("event2") == 0


def test_pending_start_queue_fifo():
    """Test FIFO matching in queue."""
    queue = PendingStartQueue()

    now = datetime.now()
    pending1 = PendingStart(
        event_name="event1",
        marker=EventMarker(
            event_name="event1", marker_type="start", timestamp=now,
            line_number=1, file_path="/test", matched_pattern="START"
        ),
        file_path="/test",
        line_number=1,
        timestamp=now,
    )

    pending2 = PendingStart(
        event_name="event1",
        marker=EventMarker(
            event_name="event1", marker_type="start", timestamp=now + timedelta(seconds=1),
            line_number=2, file_path="/test", matched_pattern="START"
        ),
        file_path="/test",
        line_number=2,
        timestamp=now + timedelta(seconds=1),
    )

    queue.add_start(pending1)
    queue.add_start(pending2)

    # Should get first one (FIFO)
    matched = queue.find_matching_start("event1")
    assert matched is pending1
    assert queue.get_count() == 1


def test_pending_start_queue_peek():
    """Test peeking at oldest pending start."""
    queue = PendingStartQueue()

    now = datetime.now()
    pending1 = PendingStart(
        event_name="event1",
        marker=EventMarker(
            event_name="event1", marker_type="start", timestamp=now,
            line_number=1, file_path="/test", matched_pattern="START"
        ),
        file_path="/test",
        line_number=1,
        timestamp=now,
    )

    queue.add_start(pending1)

    # Peek should not remove
    peeked = queue.peek_oldest("event1")
    assert peeked is pending1
    assert queue.get_count() == 1


def test_pending_start_queue_get_stale():
    """Test getting stale pending starts."""
    queue = PendingStartQueue()

    now = datetime.now()
    old_pending = PendingStart(
        event_name="event1",
        marker=EventMarker(
            event_name="event1", marker_type="start", timestamp=now,
            line_number=1, file_path="/test", matched_pattern="START"
        ),
        file_path="/test",
        line_number=1,
        timestamp=now,
        discovered_at=now - timedelta(seconds=100),
    )

    new_pending = PendingStart(
        event_name="event2",
        marker=EventMarker(
            event_name="event2", marker_type="start", timestamp=now,
            line_number=2, file_path="/test", matched_pattern="START"
        ),
        file_path="/test",
        line_number=2,
        timestamp=now,
        discovered_at=now,
    )

    queue.add_start(old_pending)
    queue.add_start(new_pending)

    # Get stale with 50 second timeout
    stale = queue.get_stale_starts(50)
    assert len(stale) == 1
    assert stale[0] is old_pending

    # Queue should still have both (get_stale doesn't remove)
    assert queue.get_count() == 2


def test_pending_start_queue_clear_stale():
    """Test clearing stale pending starts."""
    queue = PendingStartQueue()

    now = datetime.now()
    old_pending = PendingStart(
        event_name="event1",
        marker=EventMarker(
            event_name="event1", marker_type="start", timestamp=now,
            line_number=1, file_path="/test", matched_pattern="START"
        ),
        file_path="/test",
        line_number=1,
        timestamp=now,
        discovered_at=now - timedelta(seconds=100),
    )

    queue.add_start(old_pending)

    # Clear stale with 50 second timeout
    stale = queue.clear_stale(50)

    assert len(stale) == 1
    assert queue.get_count() == 0  # Should be removed


def test_pending_start_queue_clear():
    """Test clearing queue."""
    queue = PendingStartQueue()

    pending = PendingStart(
        event_name="event1",
        marker=EventMarker(
            event_name="event1", marker_type="start", timestamp=datetime.now(),
            line_number=1, file_path="/test", matched_pattern="START"
        ),
        file_path="/test",
        line_number=1,
        timestamp=datetime.now(),
    )

    queue.add_start(pending)
    assert queue.get_count() == 1

    queue.clear()
    assert queue.get_count() == 0


def test_state_manager_initialization():
    """Test state manager initialization."""
    manager = CrossFileStateManager(max_pending=500)

    assert manager.get_pending_count() == 0
    assert manager.should_flush() is False


def test_state_manager_add_pending():
    """Test adding pending start to state manager."""
    manager = CrossFileStateManager()

    pending = PendingStart(
        event_name="test_event",
        marker=EventMarker(
            event_name="test_event", marker_type="start", timestamp=datetime.now(),
            line_number=1, file_path="/test", matched_pattern="START"
        ),
        file_path="/test",
        line_number=1,
        timestamp=datetime.now(),
    )

    manager.add_pending_start(pending)

    assert manager.get_pending_count() == 1


def test_state_manager_try_match_end_success():
    """Test successful end marker matching."""
    manager = CrossFileStateManager()

    now = datetime.now()
    start_pending = PendingStart(
        event_name="test_event",
        marker=EventMarker(
            event_name="test_event", marker_type="start", timestamp=now,
            line_number=1, file_path="/file1.log", matched_pattern="START"
        ),
        file_path="/file1.log",
        line_number=1,
        timestamp=now,
    )

    end_marker = EventMarker(
        event_name="test_event",
        marker_type="end",
        timestamp=now + timedelta(seconds=5),
        line_number=10,
        file_path="/file2.log",
        matched_pattern="END",
    )

    manager.add_pending_start(start_pending)

    event = manager.try_match_end("test_event", end_marker)

    assert event is not None
    assert isinstance(event, TimedEvent)
    assert event.event_name == "test_event"
    assert event.is_complete is True
    assert event.start_file_path == "/file1.log"
    assert event.end_file_path == "/file2.log"
    assert event.is_cross_file is True
    assert event.duration_ms == 5000.0

    # Pending should be removed
    assert manager.get_pending_count() == 0


def test_state_manager_try_match_end_no_pending():
    """Test end marker with no pending start."""
    manager = CrossFileStateManager()

    end_marker = EventMarker(
        event_name="test_event",
        marker_type="end",
        timestamp=datetime.now(),
        line_number=10,
        file_path="/file.log",
        matched_pattern="END",
    )

    event = manager.try_match_end("test_event", end_marker)

    assert event is None


def test_state_manager_flush_pending():
    """Test flushing pending events."""
    manager = CrossFileStateManager()

    now = datetime.now()
    pending1 = PendingStart(
        event_name="event1",
        marker=EventMarker(
            event_name="event1", marker_type="start", timestamp=now,
            line_number=1, file_path="/test", matched_pattern="START"
        ),
        file_path="/test",
        line_number=1,
        timestamp=now,
    )

    pending2 = PendingStart(
        event_name="event2",
        marker=EventMarker(
            event_name="event2", marker_type="start", timestamp=now,
            line_number=2, file_path="/test", matched_pattern="START"
        ),
        file_path="/test",
        line_number=2,
        timestamp=now,
    )

    manager.add_pending_start(pending1)
    manager.add_pending_start(pending2)

    assert manager.get_pending_count() == 2

    flushed = manager.flush_pending()

    assert len(flushed) == 2
    assert all(isinstance(e, TimedEvent) for e in flushed)
    assert all(e.is_complete is False for e in flushed)
    assert manager.get_pending_count() == 0


def test_state_manager_should_flush():
    """Test flush threshold."""
    manager = CrossFileStateManager(max_pending=3)

    for i in range(3):
        pending = PendingStart(
            event_name=f"event{i}",
            marker=EventMarker(
                event_name=f"event{i}", marker_type="start", timestamp=datetime.now(),
                line_number=1, file_path="/test", matched_pattern="START"
            ),
            file_path="/test",
            line_number=1,
            timestamp=datetime.now(),
        )
        manager.add_pending_start(pending)

    assert manager.should_flush() is True


def test_state_manager_get_stats():
    """Test getting statistics."""
    manager = CrossFileStateManager()

    stats = manager.get_stats()

    assert stats.pending_starts_count == 0
    assert stats.total_matched == 0
    assert stats.total_stale == 0
    assert stats.total_flushed == 0


def test_state_manager_clear_stale_events():
    """Test clearing stale events."""
    manager = CrossFileStateManager()

    now = datetime.now()
    old_pending = PendingStart(
        event_name="event1",
        marker=EventMarker(
            event_name="event1", marker_type="start", timestamp=now,
            line_number=1, file_path="/test", matched_pattern="START"
        ),
        file_path="/test",
        line_number=1,
        timestamp=now,
        discovered_at=now - timedelta(seconds=100),
    )

    manager.add_pending_start(old_pending)

    stale_events = manager.clear_stale_events(50)

    assert len(stale_events) == 1
    assert all(e.is_complete is False for e in stale_events)
    assert manager.get_pending_count() == 0
