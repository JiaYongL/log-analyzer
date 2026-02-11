"""Tests for timing analyzer."""

from datetime import datetime, timedelta

import pytest
from pandas import DataFrame

from log_analyzer.analyzer import (
    build_dataframe,
    compare_files,
    filter_dataframe,
    generate_statistics,
    get_cross_file_events,
    get_incomplete_events,
)
from log_analyzer.models import TimedEvent


def test_build_dataframe_empty():
    """Test building DataFrame from empty event list."""
    df = build_dataframe([])

    assert df.empty
    assert isinstance(df, DataFrame)


def test_build_dataframe_single_event():
    """Test building DataFrame from single event."""
    now = datetime.now()
    event = TimedEvent(
        event_name="test_event",
        start_time=now,
        end_time=now + timedelta(seconds=5),
        start_file_path="/test/file1.log",
        end_file_path="/test/file1.log",
        start_line_number=10,
        end_line_number=20,
        is_complete=True,
    )

    df = build_dataframe([event])

    assert len(df) == 1
    assert df.iloc[0]["event_name"] == "test_event"
    assert df.iloc[0]["duration_ms"] == 5000.0
    assert df.iloc[0]["is_complete"] == True
    assert df.iloc[0]["is_cross_file"] == False
    assert df.iloc[0]["occurrence_index"] == 1
    assert df.iloc[0]["global_index"] == 1


def test_build_dataframe_cross_file_event():
    """Test building DataFrame with cross-file event."""
    now = datetime.now()
    event = TimedEvent(
        event_name="cross_file_event",
        start_time=now,
        end_time=now + timedelta(seconds=10),
        start_file_path="/test/file1.log",
        end_file_path="/test/file2.log",
        start_line_number=5,
        end_line_number=15,
        is_complete=True,
    )

    df = build_dataframe([event])

    assert len(df) == 1
    assert df.iloc[0]["is_cross_file"] == True
    assert df.iloc[0]["start_file_name"] == "file1.log"
    assert df.iloc[0]["end_file_name"] == "file2.log"


def test_build_dataframe_multiple_occurrences():
    """Test building DataFrame with multiple occurrences of same event."""
    now = datetime.now()

    events = [
        TimedEvent(
            event_name="test_event",
            start_time=now + timedelta(seconds=i * 10),
            end_time=now + timedelta(seconds=i * 10 + 5),
            start_file_path="/test/file.log",
            end_file_path="/test/file.log",
            start_line_number=i * 10,
            end_line_number=i * 10 + 5,
            is_complete=True,
        )
        for i in range(3)
    ]

    df = build_dataframe(events)

    assert len(df) == 3

    # Check occurrence indices
    occurrence_indices = df["occurrence_index"].tolist()
    assert occurrence_indices == [1, 2, 3]

    global_indices = df["global_index"].tolist()
    assert global_indices == [1, 2, 3]


def test_build_dataframe_incomplete_event():
    """Test building DataFrame with incomplete event."""
    now = datetime.now()
    event = TimedEvent(
        event_name="incomplete_event",
        start_time=now,
        end_time=None,
        start_file_path="/test/file.log",
        end_file_path="/test/file.log",
        start_line_number=10,
        end_line_number=None,
        is_complete=False,
    )

    df = build_dataframe([event])

    assert len(df) == 1
    assert df.iloc[0]["is_complete"] == False
    assert df.iloc[0]["duration_ms"] is None


def test_generate_statistics_empty():
    """Test generating statistics from empty DataFrame."""
    df = DataFrame()

    stats = generate_statistics(df)

    assert stats["total_events"] == 0
    assert stats["complete_events"] == 0
    assert stats["incomplete_events"] == 0
    assert len(stats["by_event_type"]) == 0


def test_generate_statistics_complete_events():
    """Test generating statistics from complete events."""
    now = datetime.now()

    events = [
        TimedEvent(
            event_name="event_a",
            start_time=now,
            end_time=now + timedelta(milliseconds=100),
            start_file_path="/test/file.log",
            end_file_path="/test/file.log",
            start_line_number=1,
            end_line_number=2,
            is_complete=True,
        ),
        TimedEvent(
            event_name="event_a",
            start_time=now,
            end_time=now + timedelta(milliseconds=200),
            start_file_path="/test/file.log",
            end_file_path="/test/file.log",
            start_line_number=3,
            end_line_number=4,
            is_complete=True,
        ),
    ]

    df = build_dataframe(events)
    stats = generate_statistics(df)

    assert stats["total_events"] == 2
    assert stats["complete_events"] == 2
    assert stats["incomplete_events"] == 0

    assert "event_a" in stats["by_event_type"]
    event_a_stats = stats["by_event_type"]["event_a"]
    assert event_a_stats["count"] == 2
    assert event_a_stats["mean_duration_ms"] == 150.0
    assert event_a_stats["median_duration_ms"] == 150.0
    assert event_a_stats["min_duration_ms"] == 100.0
    assert event_a_stats["max_duration_ms"] == 200.0


def test_generate_statistics_mixed():
    """Test generating statistics with mixed complete/incomplete events."""
    now = datetime.now()

    events = [
        TimedEvent(
            event_name="event_a",
            start_time=now,
            end_time=now + timedelta(milliseconds=100),
            start_file_path="/test/file.log",
            end_file_path="/test/file.log",
            start_line_number=1,
            end_line_number=2,
            is_complete=True,
        ),
        TimedEvent(
            event_name="event_a",
            start_time=now,
            end_time=None,
            start_file_path="/test/file.log",
            end_file_path="/test/file.log",
            start_line_number=3,
            end_line_number=None,
            is_complete=False,
        ),
    ]

    df = build_dataframe(events)
    stats = generate_statistics(df)

    assert stats["total_events"] == 2
    assert stats["complete_events"] == 1
    assert stats["incomplete_events"] == 1

    event_a_stats = stats["by_event_type"]["event_a"]
    assert event_a_stats["complete_count"] == 1
    assert event_a_stats["incomplete_count"] == 1


def test_filter_dataframe_by_event_name():
    """Test filtering DataFrame by event name."""
    now = datetime.now()

    events = [
        TimedEvent(
            event_name="event_a",
            start_time=now,
            end_time=now + timedelta(seconds=1),
            start_file_path="/test/file.log",
            end_file_path="/test/file.log",
            start_line_number=1,
            end_line_number=2,
            is_complete=True,
        ),
        TimedEvent(
            event_name="event_b",
            start_time=now,
            end_time=now + timedelta(seconds=1),
            start_file_path="/test/file.log",
            end_file_path="/test/file.log",
            start_line_number=3,
            end_line_number=4,
            is_complete=True,
        ),
    ]

    df = build_dataframe(events)
    filtered = filter_dataframe(df, event_name="event_a")

    assert len(filtered) == 1
    assert filtered.iloc[0]["event_name"] == "event_a"


def test_filter_dataframe_by_complete():
    """Test filtering DataFrame by completion status."""
    now = datetime.now()

    events = [
        TimedEvent(
            event_name="event_a",
            start_time=now,
            end_time=now + timedelta(seconds=1),
            start_file_path="/test/file.log",
            end_file_path="/test/file.log",
            start_line_number=1,
            end_line_number=2,
            is_complete=True,
        ),
        TimedEvent(
            event_name="event_b",
            start_time=now,
            end_time=None,
            start_file_path="/test/file.log",
            end_file_path="/test/file.log",
            start_line_number=3,
            end_line_number=None,
            is_complete=False,
        ),
    ]

    df = build_dataframe(events)
    filtered = filter_dataframe(df, is_complete=True)

    assert len(filtered) == 1
    assert filtered.iloc[0]["is_complete"] == True


def test_filter_dataframe_by_cross_file():
    """Test filtering DataFrame by cross-file status."""
    now = datetime.now()

    events = [
        TimedEvent(
            event_name="event_a",
            start_time=now,
            end_time=now + timedelta(seconds=1),
            start_file_path="/test/file1.log",
            end_file_path="/test/file1.log",
            start_line_number=1,
            end_line_number=2,
            is_complete=True,
        ),
        TimedEvent(
            event_name="event_b",
            start_time=now,
            end_time=now + timedelta(seconds=1),
            start_file_path="/test/file1.log",
            end_file_path="/test/file2.log",
            start_line_number=3,
            end_line_number=4,
            is_complete=True,
        ),
    ]

    df = build_dataframe(events)
    filtered = filter_dataframe(df, is_cross_file=True)

    assert len(filtered) == 1
    assert filtered.iloc[0]["is_cross_file"] == True


def test_get_incomplete_events():
    """Test getting incomplete events."""
    now = datetime.now()

    events = [
        TimedEvent(
            event_name="complete",
            start_time=now,
            end_time=now + timedelta(seconds=1),
            start_file_path="/test/file.log",
            end_file_path="/test/file.log",
            start_line_number=1,
            end_line_number=2,
            is_complete=True,
        ),
        TimedEvent(
            event_name="incomplete",
            start_time=now,
            end_time=None,
            start_file_path="/test/file.log",
            end_file_path="/test/file.log",
            start_line_number=3,
            end_line_number=None,
            is_complete=False,
        ),
    ]

    df = build_dataframe(events)
    incomplete = get_incomplete_events(df)

    assert len(incomplete) == 1
    assert incomplete.iloc[0]["event_name"] == "incomplete"


def test_get_cross_file_events():
    """Test getting cross-file events."""
    now = datetime.now()

    events = [
        TimedEvent(
            event_name="single_file",
            start_time=now,
            end_time=now + timedelta(seconds=1),
            start_file_path="/test/file.log",
            end_file_path="/test/file.log",
            start_line_number=1,
            end_line_number=2,
            is_complete=True,
        ),
        TimedEvent(
            event_name="cross_file",
            start_time=now,
            end_time=now + timedelta(seconds=1),
            start_file_path="/test/file1.log",
            end_file_path="/test/file2.log",
            start_line_number=3,
            end_line_number=4,
            is_complete=True,
        ),
    ]

    df = build_dataframe(events)
    cross_file = get_cross_file_events(df)

    assert len(cross_file) == 1
    assert cross_file.iloc[0]["event_name"] == "cross_file"


def test_compare_files():
    """Test comparing files."""
    now = datetime.now()

    events = [
        TimedEvent(
            event_name="test_event",
            start_time=now,
            end_time=now + timedelta(milliseconds=100),
            start_file_path="/test/file1.log",
            end_file_path="/test/file1.log",
            start_line_number=1,
            end_line_number=2,
            is_complete=True,
        ),
        TimedEvent(
            event_name="test_event",
            start_time=now,
            end_time=now + timedelta(milliseconds=200),
            start_file_path="/test/file2.log",
            end_file_path="/test/file2.log",
            start_line_number=3,
            end_line_number=4,
            is_complete=True,
        ),
    ]

    df = build_dataframe(events)
    comparison = compare_files(df)

    assert "transition_matrix" in comparison
    assert "file_comparison" in comparison

    # Check file comparison
    assert "test_event" in comparison["file_comparison"]
    event_comparison = comparison["file_comparison"]["test_event"]
    assert "file1.log" in event_comparison
    assert "file2.log" in event_comparison


def test_generate_statistics_by_file():
    """Test generating per-file statistics."""
    now = datetime.now()

    events = [
        TimedEvent(
            event_name="event_a",
            start_time=now,
            end_time=now + timedelta(milliseconds=100),
            start_file_path="/test/file1.log",
            end_file_path="/test/file1.log",
            start_line_number=1,
            end_line_number=2,
            is_complete=True,
        ),
        TimedEvent(
            event_name="event_b",
            start_time=now,
            end_time=now + timedelta(milliseconds=200),
            start_file_path="/test/file2.log",
            end_file_path="/test/file2.log",
            start_line_number=3,
            end_line_number=4,
            is_complete=True,
        ),
    ]

    df = build_dataframe(events)
    stats = generate_statistics(df, by_file=True)

    assert "by_file" in stats
    assert "file1.log" in stats["by_file"]
    assert "file2.log" in stats["by_file"]

    file1_stats = stats["by_file"]["file1.log"]
    assert file1_stats["complete_events"] == 1
    assert file1_stats["mean_duration_ms"] == 100.0
