"""Timing analyzer for log data."""

from typing import Optional

from pandas import DataFrame

from .models import TimedEvent


def build_dataframe(events: list[TimedEvent]) -> DataFrame:
    """Build pandas DataFrame from list of TimedEvent objects.

    Args:
        events: List of TimedEvent objects

    Returns:
        pandas DataFrame with timing data
    """
    if not events:
        return DataFrame()

    data = []

    occurrence_indices: dict[str, int] = {}
    global_index = 0

    for event in events:
        event_name = event.event_name

        # Track occurrence indices
        if event_name not in occurrence_indices:
            occurrence_indices[event_name] = 1

        occurrence_idx = occurrence_indices[event_name]
        occurrence_indices[event_name] += 1
        global_index += 1

        row = {
            "event_name": event_name,
            "start_file_path": event.start_file_path,
            "end_file_path": event.end_file_path,
            "start_file_name": event.start_file_name,
            "end_file_name": event.end_file_name,
            "start_time": event.start_time,
            "end_time": event.end_time,
            "duration_ms": event.duration_ms,
            "is_cross_file": event.is_cross_file,
            "is_complete": event.is_complete,
            "occurrence_index": occurrence_idx,
            "global_index": global_index,
            "start_line": event.start_line_number,
            "end_line": event.end_line_number,
        }

        data.append(row)

    df = DataFrame(data)

    # Reorder columns for readability
    column_order = [
        "event_name",
        "start_file_name",
        "end_file_name",
        "start_time",
        "end_time",
        "duration_ms",
        "is_cross_file",
        "is_complete",
        "occurrence_index",
        "global_index",
        "start_line",
        "end_line",
        "start_file_path",
        "end_file_path",
    ]

    # Only include columns that exist
    existing_columns = [col for col in column_order if col in df.columns]
    df = df[existing_columns]

    return df


def generate_statistics(df: DataFrame, by_file: bool = False) -> dict:
    """Generate summary statistics from timing DataFrame.

    Args:
        df: DataFrame from build_dataframe()
        by_file: If True, include per-file statistics

    Returns:
        Dictionary containing statistics
    """
    if df.empty:
        return {
            "total_events": 0,
            "complete_events": 0,
            "incomplete_events": 0,
            "cross_file_events": 0,
            "by_event_type": {},
        }

    stats = {
        "total_events": len(df),
        "complete_events": len(df[df["is_complete"] == True]),
        "incomplete_events": len(df[df["is_complete"] == False]),
        "cross_file_events": len(df[df["is_cross_file"] == True]),
        "by_event_type": {},
    }

    # Statistics per event type
    for event_name in df["event_name"].unique():
        event_df = df[df["event_name"] == event_name]
        event_complete = event_df[event_df["is_complete"] == True]

        event_stats = {
            "count": len(event_df),
            "complete_count": len(event_complete),
            "incomplete_count": len(event_df) - len(event_complete),
            "cross_file_count": len(event_df[event_df["is_cross_file"] == True]),
        }

        if len(event_complete) > 0:
            durations = event_complete["duration_ms"]
            event_stats.update({
                "mean_duration_ms": durations.mean(),
                "median_duration_ms": durations.median(),
                "min_duration_ms": durations.min(),
                "max_duration_ms": durations.max(),
                "std_duration_ms": durations.std(),
                "p50_duration_ms": durations.quantile(0.5),
                "p90_duration_ms": durations.quantile(0.9),
                "p95_duration_ms": durations.quantile(0.95),
                "p99_duration_ms": durations.quantile(0.99),
            })
        else:
            event_stats.update({
                "mean_duration_ms": None,
                "median_duration_ms": None,
                "min_duration_ms": None,
                "max_duration_ms": None,
                "std_duration_ms": None,
                "p50_duration_ms": None,
                "p90_duration_ms": None,
                "p95_duration_ms": None,
                "p99_duration_ms": None,
            })

        stats["by_event_type"][event_name] = event_stats

    # Per-file statistics if requested
    if by_file:
        stats["by_file"] = {}

        for file_name in df["start_file_name"].unique():
            file_df = df[df["start_file_name"] == file_name]
            file_complete = file_df[file_df["is_complete"] == True]

            file_stats = {
                "total_events": len(file_df),
                "complete_events": len(file_complete),
                "incomplete_events": len(file_df) - len(file_complete),
                "cross_file_events": len(file_df[file_df["is_cross_file"] == True]),
            }

            if len(file_complete) > 0:
                durations = file_complete["duration_ms"]
                file_stats.update({
                    "mean_duration_ms": durations.mean(),
                    "median_duration_ms": durations.median(),
                    "min_duration_ms": durations.min(),
                    "max_duration_ms": durations.max(),
                })
            else:
                file_stats.update({
                    "mean_duration_ms": None,
                    "median_duration_ms": None,
                    "min_duration_ms": None,
                    "max_duration_ms": None,
                })

            stats["by_file"][file_name] = file_stats

    return stats


def compare_files(df: DataFrame) -> dict:
    """Compare timing patterns across files.

    Args:
        df: DataFrame from build_dataframe()

    Returns:
        Dictionary with comparison data
    """
    if df.empty:
        return {
            "transition_matrix": {},
            "file_comparison": {},
        }

    # Build transition matrix (start file -> end file)
    transition_df = df[df["is_complete"] == True][
        ["start_file_name", "end_file_name", "event_name"]
    ]

    transition_matrix: dict = {}

    for start_file in transition_df["start_file_name"].unique():
        start_df = transition_df[transition_df["start_file_name"] == start_file]
        end_files = start_df["end_file_name"].value_counts().to_dict()

        transition_matrix[start_file] = end_files

    # File-by-file event comparison
    file_comparison = {}

    for event_name in df["event_name"].unique():
        event_df = df[df["event_name"] == event_name]
        event_df = event_df[event_df["is_complete"] == True]

        if event_df.empty:
            continue

        # Group by start file and calculate stats
        by_start_file = event_df.groupby("start_file_name")["duration_ms"].agg([
            "count", "mean", "median", "min", "max"
        ]).to_dict("index")

        file_comparison[event_name] = by_start_file

    return {
        "transition_matrix": transition_matrix,
        "file_comparison": file_comparison,
    }


def filter_dataframe(
    df: DataFrame,
    event_name: Optional[str] = None,
    is_complete: Optional[bool] = None,
    is_cross_file: Optional[bool] = None,
) -> DataFrame:
    """Filter DataFrame based on criteria.

    Args:
        df: DataFrame to filter
        event_name: Filter by event name
        is_complete: Filter by completion status
        is_cross_file: Filter by cross-file status

    Returns:
        Filtered DataFrame
    """
    if df.empty:
        return df

    filtered = df.copy()

    if event_name is not None:
        filtered = filtered[filtered["event_name"] == event_name]

    if is_complete is not None:
        filtered = filtered[filtered["is_complete"] == is_complete]

    if is_cross_file is not None:
        filtered = filtered[filtered["is_cross_file"] == is_cross_file]

    return filtered


def get_incomplete_events(df: DataFrame) -> DataFrame:
    """Get all incomplete events from DataFrame.

    Args:
        df: DataFrame from build_dataframe()

    Returns:
        DataFrame with only incomplete events
    """
    return df[df["is_complete"] == False].copy()


def get_cross_file_events(df: DataFrame) -> DataFrame:
    """Get all cross-file events from DataFrame.

    Args:
        df: DataFrame from build_dataframe()

    Returns:
        DataFrame with only cross-file events
    """
    return df[df["is_cross_file"] == True].copy()
