"""High-level API for Jupyter notebooks and programmatic use.

This module provides simple functions for analyzing logs and returning
pandas DataFrames that can be easily explored in Jupyter notebooks.
"""

from pathlib import Path
from typing import Optional, Tuple, Union

import pandas as pd

from .analyzer import build_dataframe, generate_statistics
from .config import load_config
from .models import FileMetadata, ParsingStats
from .parser import parse_log_files_with_state
from .scanner import collect_log_files


def analyze_logs_from_config(
    log_paths: Union[str, Path, list[str], list[Path]],
    config_path: Union[str, Path],
    show_progress: bool = False,
) -> Tuple[pd.DataFrame, dict, ParsingStats]:
    """Analyze logs using a configuration file.

    This is the easiest way to analyze logs - just provide your log paths
    and a config file, and get back a DataFrame with all timing data.

    Args:
        log_paths: Path(s) to log files or directories
        config_path: Path to YAML/JSON configuration file
        show_progress: Show progress while parsing (for notebooks)

    Returns:
        Tuple of:
        - DataFrame with timing data (main result for exploration)
        - Dictionary with statistics
        - ParsingStats object with parsing metadata

    Example in Jupyter:
        >>> import log_analyzer as la
        >>> df, stats, parsing_info = la.analyze_logs_from_config(
        ...     '/path/to/logs',
        ...     'config.yaml'
        ... )
        >>> df.head()
        >>> df.describe()
        >>> df.groupby('event_name')['duration_ms'].mean()

    [JUPYTOR]
    """
    # Load configuration
    config = load_config(Path(config_path))

    # Collect log files
    if isinstance(log_paths, (str, Path)):
        log_paths = [Path(log_paths)]
    else:
        log_paths = [Path(p) for p in log_paths]

    files_metadata = collect_log_files(log_paths, config)

    # Parse files
    def progress_callback(current, total, filename):
        if show_progress:
            print(f"[{current}/{total}] Processing {filename}...")

    events, stats = parse_log_files_with_state(
        files_metadata,
        config,
        progress_callback=progress_callback if show_progress else None,
    )

    # Build DataFrame
    df = build_dataframe(events)

    # Generate statistics
    statistics = generate_statistics(df)

    return df, statistics, stats


def analyze_logs(
    log_paths: Union[str, Path, list[str], list[Path]],
    start_patterns: dict[str, str],
    end_patterns: dict[str, str],
    timestamp_format: Optional[str] = None,
    timestamp_patterns: Optional[list[str]] = None,
    recursive: bool = True,
    file_patterns: Optional[list[str]] = None,
    cross_file_enabled: bool = True,
    show_progress: bool = False,
) -> pd.DataFrame:
    """Analyze logs with inline configuration (no config file needed).

    This is a convenience function for quick analysis without creating
    a configuration file.

    Args:
        log_paths: Path(s) to log files or directories
        start_patterns: Dict mapping event names to start regex patterns
            Example: {"login": r"\\[START: LOGIN\\]", "query": r"QUERY START"}
        end_patterns: Dict mapping event names to end regex patterns
            Example: {"login": r"\\[END: LOGIN\\]", "query": r"QUERY END"}
        timestamp_format: Optional strptime format (auto-detected if None)
        timestamp_patterns: Optional list of regex patterns with named 'ts' group
            Example: ['time=(?P<ts>[^\\s]+)', '\\[(?P<ts>[^\\]]+)\\]']
        recursive: Scan subdirectories recursively
        file_patterns: List of glob patterns (default: ["*.log", "*.txt"])
        cross_file_enabled: Enable cross-file event matching
        show_progress: Show progress while parsing

    Returns:
        DataFrame with timing data

    Example in Jupyter:
        >>> import log_analyzer as la
        >>>
        >>> df = la.analyze_logs(
        ...     '/path/to/logs',
        ...     start_patterns={
        ...         'login': r'\\[START: LOGIN\\]',
        ...         'query': r'=== QUERY START ==='
        ...     },
        ...     end_patterns={
        ...         'login': r'\\[END: LOGIN\\]',
        ...         'query': r'=== QUERY END ==='
        ...     },
        ...     timestamp_patterns=[
        ...         'time=(?P<ts>[^\\s]+)',  # Extract from "time=2024-01-15 09:00:00"
        ...     ]
        ... )
        >>> df
        >>> df[df['event_name'] == 'login'].hist('duration_ms')

    [JUPYTOR]
    """
    from .models import CrossFileConfig, FeatureConfig, FileOrderingStrategy, GlobalConfig, LogAnalyzerConfig

    # Validate input
    if not start_patterns or not end_patterns:
        raise ValueError("Both start_patterns and end_patterns must be provided")
    if set(start_patterns.keys()) != set(end_patterns.keys()):
        raise ValueError("start_patterns and end_patterns must have the same keys")

    # Build config from parameters
    features = [
        FeatureConfig(
            name=name,
            start_pattern=pattern,
            end_pattern=end_patterns[name],
        )
        for name, pattern in start_patterns.items()
    ]

    config = LogAnalyzerConfig(
        global_settings=GlobalConfig(
            timestamp_format=timestamp_format,
            timestamp_patterns=timestamp_patterns,
            recursive=recursive,
            file_patterns=file_patterns or ["*.log", "*.txt"],
            cross_file_matching=CrossFileConfig(
                enabled=cross_file_enabled,
                file_ordering_strategy=FileOrderingStrategy.FIRST_TIMESTAMP,
            ),
        ),
        features=features,
    )

    # Collect log files
    if isinstance(log_paths, (str, Path)):
        log_paths = [Path(log_paths)]
    else:
        log_paths = [Path(p) for p in log_paths]

    files_metadata = collect_log_files(log_paths, config)

    # Parse files
    def progress_callback(current, total, filename):
        if show_progress:
            print(f"[{current}/{total}] Processing {filename}...")

    events, _ = parse_log_files_with_state(
        files_metadata,
        config,
        progress_callback=progress_callback if show_progress else None,
    )

    # Build and return DataFrame
    return build_dataframe(events)


def summary_statistics(df: pd.DataFrame) -> pd.DataFrame:
    """Generate a summary statistics DataFrame for all events.

    This is a convenience function that creates a nice summary table
    for Jupyter notebook display.

    Args:
        df: DataFrame from analyze_logs() or analyze_logs_from_config()

    Returns:
        DataFrame with summary statistics

    Example:
        >>> import log_analyzer as la
        >>> df, _, _ = la.analyze_logs_from_config('/logs', 'config.yaml')
        >>> la.summary_statistics(df)
    """
    if df.empty:
        return pd.DataFrame()

    stats_list = []

    for event_name in df["event_name"].unique():
        event_df = df[df["event_name"] == event_name]
        complete_df = event_df[event_df["is_complete"] == True]

        stats = {
            "Event": event_name,
            "Count": len(event_df),
            "Complete": len(complete_df),
            "Incomplete": len(event_df) - len(complete_df),
            "Cross-File": len(event_df[event_df["is_cross_file"] == True]),
        }

        if len(complete_df) > 0:
            stats.update({
                "Mean (ms)": complete_df["duration_ms"].mean(),
                "Median (ms)": complete_df["duration_ms"].median(),
                "Min (ms)": complete_df["duration_ms"].min(),
                "Max (ms)": complete_df["duration_ms"].max(),
                "Std (ms)": complete_df["duration_ms"].std(),
            })
        else:
            stats.update({
                "Mean (ms)": None,
                "Median (ms)": None,
                "Min (ms)": None,
                "Max (ms)": None,
                "Std (ms)": None,
            })

        stats_list.append(stats)

    return pd.DataFrame(stats_list).set_index("Event")


def plot_timeline(
    df: pd.DataFrame,
    event_name: Optional[str] = None,
    figsize: tuple[int, int] = (12, 6),
) -> None:
    """Plot a timeline of events (requires matplotlib).

    Args:
        df: DataFrame from analyze_logs() or analyze_logs_from_config()
        event_name: Filter by specific event name (None = all events)
        figsize: Figure size (width, height)

    Example:
        >>> import log_analyzer as la
        >>> df, _, _ = la.analyze_logs_from_config('/logs', 'config.yaml')
        >>> la.plot_timeline(df, event_name='login')
    """
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("This function requires matplotlib. Install with: pip install matplotlib")
        return

    # Filter by event if specified
    if event_name:
        df = df[df["event_name"] == event_name]

    if df.empty:
        print("No data to plot")
        return

    # Create figure
    fig, ax = plt.subplots(figsize=figsize)

    # Plot each event as a horizontal bar
    for idx, row in df.iterrows():
        start = row["start_time"]
        duration = row["duration_ms"] / 1000 if row["duration_ms"] else 0
        color = "red" if not row["is_complete"] else "green"

        ax.barh(
            row["event_name"],
            duration,
            left=start,
            height=0.5,
            color=color,
            alpha=0.7,
        )

        ax.text(
            start,
            row["event_name"],
            f" {row['start_file_name']}",
            va="center",
            fontsize=8,
        )

    ax.set_xlabel("Time")
    ax.set_title("Event Timeline")
    plt.tight_layout()
    plt.show()


def plot_durations(
    df: pd.DataFrame,
    event_name: Optional[str] = None,
    kind: str = "box",
    figsize: tuple[int, int] = (10, 6),
) -> None:
    """Plot duration distributions.

    Args:
        df: DataFrame from analyze_logs() or analyze_logs_from_config()
        event_name: Filter by specific event name (None = all events)
        kind: Plot type - 'box', 'hist', 'violin', or 'bar'
        figsize: Figure size (width, height)

    Example:
        >>> import log_analyzer as la
        >>> df, _, _ = la.analyze_logs_from_config('/logs', 'config.yaml')
        >>> la.plot_durations(df, kind='box')
    """
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("This function requires matplotlib. Install with: pip install matplotlib")
        return

    # Filter complete events only
    df = df[df["is_complete"] == True]

    if df.empty:
        print("No complete events to plot")
        return

    # Filter by event if specified
    if event_name:
        df = df[df["event_name"] == event_name]

    fig, ax = plt.subplots(figsize=figsize)

    if kind == "box":
        df.boxplot(column="duration_ms", by="event_name", ax=ax)
        ax.set_xlabel("Event")
        ax.set_ylabel("Duration (ms)")
        ax.set_title("Duration Distribution by Event")

    elif kind == "hist":
        for event in df["event_name"].unique():
            event_df = df[df["event_name"] == event]
            ax.hist(
                event_df["duration_ms"],
                bins=20,
                alpha=0.5,
                label=event,
            )
        ax.set_xlabel("Duration (ms)")
        ax.set_ylabel("Count")
        ax.set_title("Duration Histogram")
        ax.legend()

    elif kind == "violin":
        df.groupby("event_name")["duration_ms"].apply(
            lambda x: x.plot(kind="density", ax=ax, label=x.name)
        )
        ax.set_xlabel("Duration (ms)")
        ax.set_title("Duration Density Plot")

    elif kind == "bar":
        summary = df.groupby("event_name")["duration_ms"].agg(["mean", "median"])
        summary.plot(kind="bar", ax=ax)
        ax.set_xlabel("Event")
        ax.set_ylabel("Duration (ms)")
        ax.set_title("Average Duration by Event")
        ax.legend()

    plt.tight_layout()
    plt.show()
