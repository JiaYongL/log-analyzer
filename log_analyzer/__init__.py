"""Log Analyzer - A tool for analyzing timing data from log files."""

__version__ = "0.1.0"

# Main API for Jupyter notebooks and programmatic use
from .api import (
    analyze_logs,
    analyze_logs_from_config,
    plot_durations,
    plot_timeline,
    summary_statistics,
)
from .analyzer import (
    build_dataframe,
    compare_files,
    filter_dataframe,
    generate_statistics,
    get_cross_file_events,
    get_incomplete_events,
)
from .config import load_config, validate_config
from .models import LogAnalyzerConfig, TimedEvent

__all__ = [
    # High-level API
    "analyze_logs",
    "analyze_logs_from_config",
    # Convenience functions
    "summary_statistics",
    "plot_timeline",
    "plot_durations",
    # DataFrame operations
    "build_dataframe",
    "generate_statistics",
    "filter_dataframe",
    "compare_files",
    "get_cross_file_events",
    "get_incomplete_events",
    # Configuration
    "load_config",
    "validate_config",
    # Types
    "LogAnalyzerConfig",
    "TimedEvent",
    "__version__",
]
