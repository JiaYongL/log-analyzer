"""Tests for custom timestamp pattern extraction."""

from datetime import datetime

from log_analyzer.scanner import _try_extract_timestamp


def test_timestamp_pattern_time_equals():
    """Test extracting timestamp from 'time=YYYY-MM-DD HH:MM:SS.mmm' format."""
    line = "time=2024-01-15 09:00:00.123 INFO START: User login"
    patterns = [r"time=(?P<ts>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}[^\s]*)"]

    result = _try_extract_timestamp(line, timestamp_patterns=patterns)

    assert result is not None
    assert result == datetime(2024, 1, 15, 9, 0, 0, 123000)


def test_timestamp_pattern_bracketed():
    """Test extracting timestamp from bracketed format."""
    line = "[2024-01-15 09:00:05.500] Query started"
    patterns = [r"\[(?P<ts>\d{4}-\d{2}-\d{2}[^\]]*)\]"]

    result = _try_extract_timestamp(line, timestamp_patterns=patterns)

    assert result is not None
    assert result == datetime(2024, 1, 15, 9, 0, 5, 500000)


def test_timestamp_pattern_ts_colon():
    """Test extracting timestamp from 'ts: YYYY-MM-DD HH:MM:SS.mmm' format."""
    line = "ts: 2024-01-15 09:00:10.999 API_REQ_START"
    patterns = [r"ts:\s*(?P<ts>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}[^\s]*)"]

    result = _try_extract_timestamp(line, timestamp_patterns=patterns)

    assert result is not None
    assert result == datetime(2024, 1, 15, 9, 0, 10, 999000)


def test_timestamp_pattern_timestamp_equals():
    """Test extracting timestamp from 'Timestamp=YYYY-MM-DD HH:MM:SS.mmm' format."""
    line = "Timestamp=2024-01-15 09:00:15.456 START: User login"
    patterns = [r"[Tt]imestamp=(?P<ts>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}[^\s]*)"]

    result = _try_extract_timestamp(line, timestamp_patterns=patterns)

    assert result is not None
    assert result == datetime(2024, 1, 15, 9, 0, 15, 456000)


def test_timestamp_pattern_iso_format():
    """Test extracting ISO format timestamp."""
    line = "2024-01-15T09:00:20.000Z START: User login"
    patterns = [r"(?P<ts>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[^\s]*)"]

    result = _try_extract_timestamp(line, timestamp_patterns=patterns)

    assert result is not None
    assert result == datetime(2024, 1, 15, 9, 0, 20, 0)


def test_timestamp_pattern_multiple_patterns():
    """Test that multiple patterns are tried in order."""
    patterns = [
        r"time=(?P<ts>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}[^\s]*)",
        r"\[(?P<ts>\d{4}-\d{2}-\d{2}[^\]]*)\]",
        r"ts:\s*(?P<ts>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}[^\s]*)",
    ]

    # Test line that matches the second pattern
    line = "[2024-03-20 14:30:00] Processing started"
    result = _try_extract_timestamp(line, timestamp_patterns=patterns)

    assert result is not None
    assert result == datetime(2024, 3, 20, 14, 30, 0)


def test_timestamp_pattern_fallback_to_auto_detection():
    """Test that if patterns don't match, auto-detection still works."""
    patterns = [
        r"willnotmatch:(?P<ts>.*)",
    ]

    line = "2024-01-15 09:00:00 Some log message"
    result = _try_extract_timestamp(line, timestamp_patterns=patterns)

    assert result is not None
    assert result == datetime(2024, 1, 15, 9, 0, 0)


def test_timestamp_pattern_with_timestamp_format():
    """Test timestamp pattern combined with specific format."""
    line = "time=15/01/2024 09:30:00 START"

    patterns = [r"time=(?P<ts>\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2})"]
    result = _try_extract_timestamp(
        line,
        timestamp_format="%d/%m/%Y %H:%M:%S",
        timestamp_patterns=patterns
    )

    assert result is not None
    assert result == datetime(2024, 1, 15, 9, 30, 0)


def test_timestamp_pattern_invalid_regex_skipped():
    """Test that invalid regex patterns are skipped gracefully."""
    patterns = [
        r"[invalid(regex",  # Invalid regex
        r"time=(?P<ts>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})",  # Valid regex
    ]

    line = "time=2024-01-15 09:00:00 START"
    result = _try_extract_timestamp(line, timestamp_patterns=patterns)

    assert result is not None


def test_timestamp_pattern_no_ts_group_skipped():
    """Test that patterns without 'ts' group are skipped."""
    patterns = [
        r"(?P<wrong_group>\d{4}-\d{2}-\d{2})",  # Wrong group name
        r"time=(?P<ts>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})",  # Correct
    ]

    line = "time=2024-01-15 09:00:00 START"
    result = _try_extract_timestamp(line, timestamp_patterns=patterns)

    assert result is not None
