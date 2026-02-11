"""Data models for log analyzer."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional


class FileOrderingStrategy(Enum):
    """Strategy for ordering log files chronologically."""

    FIRST_TIMESTAMP = "first_timestamp"
    MODIFICATION_TIME = "modification_time"
    FILENAME = "filename"
    CUSTOM = "custom"


@dataclass
class LogEntry:
    """Represents a single log line with timestamp and content."""

    timestamp: Optional[datetime]
    content: str
    line_number: int
    file_path: str

    def __post_init__(self):
        if self.timestamp is None:
            raise ValueError("timestamp cannot be None for LogEntry")


@dataclass
class EventMarker:
    """Represents a start/end marker found in logs."""

    event_name: str
    marker_type: str  # "start" or "end"
    timestamp: datetime
    line_number: int
    file_path: str
    matched_pattern: str


@dataclass
class TimedEvent:
    """Represents a completed event with timing information."""

    event_name: str
    start_time: datetime
    end_time: Optional[datetime]
    start_file_path: str
    end_file_path: str
    start_line_number: int
    end_line_number: Optional[int]
    is_complete: bool

    @property
    def duration_ms(self) -> Optional[float]:
        """Calculate duration in milliseconds."""
        if not self.is_complete or self.end_time is None:
            return None
        delta = self.end_time - self.start_time
        return delta.total_seconds() * 1000

    @property
    def is_cross_file(self) -> bool:
        """Check if event spans multiple files."""
        return self.start_file_path != self.end_file_path

    @property
    def start_file_name(self) -> str:
        """Get base name of start file."""
        return Path(self.start_file_path).name

    @property
    def end_file_name(self) -> str:
        """Get base name of end file."""
        return Path(self.end_file_path).name


@dataclass
class FeatureConfig:
    """Configuration for a single feature/event."""

    name: str
    start_pattern: str
    end_pattern: str
    description: Optional[str] = None


@dataclass
class CrossFileConfig:
    """Configuration for cross-file event matching."""

    enabled: bool = True
    file_ordering_strategy: FileOrderingStrategy = FileOrderingStrategy.FIRST_TIMESTAMP
    custom_file_order: list[str] = field(default_factory=list)
    staleness_timeout_seconds: Optional[int] = None
    max_pending_events: int = 1000


@dataclass
class GlobalConfig:
    """Global configuration settings."""

    timestamp_format: Optional[str] = None
    timestamp_patterns: Optional[list[str]] = None  # NEW: Regex patterns to extract timestamps
    recursive: bool = True
    file_patterns: list[str] = field(default_factory=lambda: ["*.log", "*.txt"])
    encoding: str = "utf-8"
    cross_file_matching: CrossFileConfig = field(default_factory=CrossFileConfig)


@dataclass
class LogAnalyzerConfig:
    """Root configuration for log analyzer."""

    global_settings: GlobalConfig
    features: list[FeatureConfig]

    def get_feature_by_name(self, name: str) -> Optional[FeatureConfig]:
        """Get feature configuration by name."""
        for feature in self.features:
            if feature.name == name:
                return feature
        return None


@dataclass
class FileMetadata:
    """Metadata about a log file."""

    file_path: Path
    first_timestamp: Optional[datetime] = None
    modification_time: Optional[float] = None
    size_bytes: int = 0


@dataclass
class ParsingStats:
    """Statistics from parsing operations."""

    files_processed: int = 0
    files_with_errors: int = 0
    total_lines: int = 0
    markers_found: int = 0
    events_completed: int = 0
    events_incomplete: int = 0
    cross_file_events: int = 0
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


@dataclass
class StateStats:
    """Statistics about cross-file state management."""

    pending_starts_count: int = 0
    total_matched: int = 0
    total_stale: int = 0
    total_flushed: int = 0
