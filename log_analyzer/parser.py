"""Log parser for extracting timing data from log files."""

import re
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from .models import EventMarker, FileMetadata, LogAnalyzerConfig, ParsingStats
from .scanner import _try_extract_timestamp
from .state import CrossFileStateManager, PendingStart


def parse_log_line(
    line: str,
    line_number: int,
    file_path: str,
    timestamp_format: Optional[str] = None,
    timestamp_patterns: Optional[list[str]] = None,
) -> Optional[datetime]:
    """Extract timestamp from a log line.

    Args:
        line: Log line content
        line_number: Line number in file
        file_path: Path to file
        timestamp_format: Optional specific format
        timestamp_patterns: Optional list of regex patterns with 'ts' group

    Returns:
        datetime if found, None otherwise
    """
    return _try_extract_timestamp(line, timestamp_format, timestamp_patterns)


def detect_marker(
    line: str,
    timestamp: datetime,
    line_number: int,
    file_path: str,
    config: LogAnalyzerConfig,
) -> Optional[EventMarker]:
    """Detect start/end markers in a log line.

    Args:
        line: Log line content
        timestamp: Timestamp of the log line
        line_number: Line number in file
        file_path: Path to file
        config: Log analyzer configuration

    Returns:
        EventMarker if found, None otherwise
    """
    for feature in config.features:
        # Check for start pattern
        if re.search(feature.start_pattern, line):
            return EventMarker(
                event_name=feature.name,
                marker_type="start",
                timestamp=timestamp,
                line_number=line_number,
                file_path=file_path,
                matched_pattern=feature.start_pattern,
            )

        # Check for end pattern
        if re.search(feature.end_pattern, line):
            return EventMarker(
                event_name=feature.name,
                marker_type="end",
                timestamp=timestamp,
                line_number=line_number,
                file_path=file_path,
                matched_pattern=feature.end_pattern,
            )

    return None


def parse_log_files_with_state(
    files_with_metadata: list[FileMetadata],
    config: LogAnalyzerConfig,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
) -> tuple[list[PendingStart], ParsingStats]:
    """Parse multiple log files with cross-file state management.

    Args:
        files_with_metadata: List of file metadata to parse
        config: Log analyzer configuration
        progress_callback: Optional callback for progress updates
                            Args: (current, total, current_file_name)

    Returns:
        Tuple of (list of TimedEvent, ParsingStats)
    """
    stats = ParsingStats()
    events: list[PendingStart] = []

    # Initialize state manager
    state_manager = CrossFileStateManager(
        max_pending=config.global_settings.cross_file_matching.max_pending_events,
    )

    cross_file_enabled = config.global_settings.cross_file_matching.enabled

    total_files = len(files_with_metadata)

    for idx, file_metadata in enumerate(files_with_metadata, 1):
        file_path = file_metadata.file_path
        file_str = str(file_path)

        if progress_callback:
            progress_callback(idx, total_files, file_path.name)

        try:
            # Parse single file
            file_events, file_stats = _parse_single_file(
                file_path,
                config,
                state_manager if cross_file_enabled else None,
            )

            events.extend(file_events)

            # Update stats
            stats.files_processed += 1
            stats.total_lines += file_stats.total_lines
            stats.markers_found += file_stats.markers_found
            stats.events_completed += file_stats.events_completed
            stats.events_incomplete += file_stats.events_incomplete
            stats.warnings.extend(file_stats.warnings)
            stats.errors.extend(file_stats.errors)

            if file_stats.errors:
                stats.files_with_errors += 1

            # Check for stale events
            if cross_file_enabled:
                timeout = config.global_settings.cross_file_matching.staleness_timeout_seconds
                if timeout:
                    stale_events = state_manager.clear_stale_events(timeout)
                    events.extend(stale_events)

            # Check if we need to flush pending events
            if cross_file_enabled and state_manager.should_flush():
                pending_events = state_manager.flush_pending()
                events.extend(pending_events)
                stats.warnings.append(
                    f"Flushed {len(pending_events)} pending events due to limit"
                )

        except Exception as e:
            stats.errors.append(f"Error processing {file_str}: {e}")
            stats.files_with_errors += 1

    # Flush any remaining pending events as incomplete
    if cross_file_enabled:
        remaining_pending = state_manager.flush_pending()
        events.extend(remaining_pending)

    # Update final stats
    state_stats = state_manager.get_stats()
    stats.events_completed += state_stats.total_matched
    stats.events_incomplete += state_stats.total_stale + state_stats.total_flushed
    stats.cross_file_events = sum(1 for e in events if hasattr(e, 'start_file_path') and hasattr(e, 'end_file_path') and e.start_file_path != e.end_file_path)

    return events, stats


def _parse_single_file(
    file_path: Path,
    config: LogAnalyzerConfig,
    state_manager: Optional[CrossFileStateManager] = None,
) -> tuple[list[PendingStart], ParsingStats]:
    """Parse a single log file.

    Args:
        file_path: Path to log file
        config: Log analyzer configuration
        state_manager: Optional state manager for cross-file matching

    Returns:
        Tuple of (list of TimedEvent, ParsingStats)
    """
    stats = ParsingStats()
    events: list[PendingStart] = []
    file_str = str(file_path)

    try:
        with open(file_path, "r", encoding=config.global_settings.encoding, errors="ignore") as f:
            for line_number, line in enumerate(f, 1):
                line = line.strip()

                if not line:
                    continue

                stats.total_lines += 1

                # Extract timestamp
                timestamp = parse_log_line(
                    line,
                    line_number,
                    file_str,
                    config.global_settings.timestamp_format,
                    config.global_settings.timestamp_patterns,
                )

                if timestamp is None:
                    continue

                # Check for markers
                marker = detect_marker(
                    line,
                    timestamp,
                    line_number,
                    file_str,
                    config,
                )

                if marker is None:
                    continue

                stats.markers_found += 1

                # Handle marker
                if marker.marker_type == "start":
                    # Create pending start
                    pending = PendingStart(
                        event_name=marker.event_name,
                        marker=marker,
                        file_path=marker.file_path,
                        line_number=marker.line_number,
                        timestamp=marker.timestamp,
                    )

                    if state_manager:
                        state_manager.add_pending_start(pending)
                    else:
                        # Without state manager, track within file only
                        events.append(pending)

                elif marker.marker_type == "end":
                    if state_manager:
                        # Try to match with pending start
                        event = state_manager.try_match_end(
                            marker.event_name,
                            marker,
                        )

                        if event:
                            events.append(event)
                        else:
                            stats.warnings.append(
                                f"End marker without start at {file_str}:{line_number} for event '{marker.event_name}'"
                            )
                    else:
                        # Match within file only
                        # Find matching start in events list
                        matched = False
                        for pending in reversed(events):
                            if (isinstance(pending, PendingStart) and
                                pending.event_name == marker.event_name):
                                # Create event and remove pending
                                from .models import TimedEvent
                                event = TimedEvent(
                                    event_name=marker.event_name,
                                    start_time=pending.timestamp,
                                    end_time=marker.timestamp,
                                    start_file_path=pending.file_path,
                                    end_file_path=marker.file_path,
                                    start_line_number=pending.line_number,
                                    end_line_number=marker.line_number,
                                    is_complete=True,
                                )
                                events[events.index(pending)] = event
                                matched = True
                                stats.events_completed += 1
                                break

                        if not matched:
                            stats.warnings.append(
                                f"End marker without start at {file_str}:{line_number} for event '{marker.event_name}'"
                            )

    except Exception as e:
        stats.errors.append(f"Error reading {file_str}: {e}")

    # Convert any remaining PendingStart to incomplete events within this file
    if not state_manager:
        incomplete: list[PendingStart] = []
        complete: list = []
        for item in events:
            if isinstance(item, PendingStart):
                from .models import TimedEvent
                incomplete_event = TimedEvent(
                    event_name=item.event_name,
                    start_time=item.timestamp,
                    end_time=None,
                    start_file_path=item.file_path,
                    end_file_path=item.file_path,
                    start_line_number=item.line_number,
                    end_line_number=None,
                    is_complete=False,
                )
                incomplete.append(incomplete_event)
                stats.events_incomplete += 1
            else:
                complete.append(item)
        events = complete + incomplete

    return events, stats
