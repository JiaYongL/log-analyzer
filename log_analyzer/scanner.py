"""Directory and file scanner for log analyzer."""

import fnmatch
from datetime import datetime
from pathlib import Path
from typing import Optional

from .config import ConfigError
from .models import FileMetadata, FileOrderingStrategy, LogAnalyzerConfig


def matches_file_pattern(file_path: Path, patterns: list[str]) -> bool:
    """Check if file matches any of the given patterns.

    Args:
        file_path: Path to check
        patterns: List of glob patterns (e.g., ["*.log", "*.txt"])

    Returns:
        True if file matches any pattern
    """
    return any(fnmatch.fnmatch(file_path.name, pattern) for pattern in patterns)


def extract_file_metadata(
    file_path: Path,
    timestamp_format: Optional[str] = None,
    timestamp_patterns: Optional[list[str]] = None,
) -> FileMetadata:
    """Extract metadata from a log file.

    Args:
        file_path: Path to log file
        timestamp_format: Optional timestamp format string
        timestamp_patterns: Optional list of regex patterns with 'ts' group

    Returns:
        FileMetadata object
    """
    stat = file_path.stat()
    metadata = FileMetadata(
        file_path=file_path,
        modification_time=stat.st_mtime,
        size_bytes=stat.st_size,
    )

    # Try to extract first timestamp from file
    if file_path.stat().st_size > 0:
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue

                    timestamp = _try_extract_timestamp(line, timestamp_format, timestamp_patterns)
                    if timestamp:
                        metadata.first_timestamp = timestamp
                        break
        except Exception:
            # File might be unreadable, leave first_timestamp as None
            pass

    return metadata


def _try_extract_timestamp(
    line: str,
    timestamp_format: Optional[str] = None,
    timestamp_patterns: Optional[list[str]] = None,
) -> Optional[datetime]:
    """Try to extract timestamp from a log line.

    Args:
        line: Log line content
        timestamp_format: Optional specific strptime format to use
        timestamp_patterns: Optional list of regex patterns with named 'ts' group

    Returns:
        datetime object if found, None otherwise
    """
    import re
    from dateutil import parser as date_parser

    # Method 1: Try custom regex patterns with named 'ts' group
    if timestamp_patterns:
        for pattern in timestamp_patterns:
            try:
                match = re.search(pattern, line)
                if match and 'ts' in match.groupdict():
                    timestamp_str = match.group('ts')
                    # If timestamp_format is provided, use it
                    if timestamp_format:
                        try:
                            return datetime.strptime(timestamp_str, timestamp_format)
                        except ValueError:
                            continue
                    # Otherwise, try auto-detection
                    result = _try_common_formats(timestamp_str)
                    if result:
                        return result
            except re.error:
                # Skip invalid regex patterns
                continue

    # Method 2: Strip leading brackets if present
    stripped_line = line
    if stripped_line.startswith('['):
        # Find closing bracket
        end_bracket = stripped_line.find(']')
        if end_bracket > 0:
            # Extract timestamp from within brackets
            timestamp_candidate = stripped_line[1:end_bracket]

            # Try parsing the bracketed content
            if timestamp_format:
                try:
                    return datetime.strptime(timestamp_candidate, timestamp_format)
                except ValueError:
                    pass

            # Try common formats on bracketed content
            result = _try_common_formats(timestamp_candidate)
            if result:
                return result

    # Method 3: Try specific format on original line
    if timestamp_format:
        try:
            first_token = line.split()[0]
            return datetime.strptime(first_token, timestamp_format)
        except (ValueError, IndexError):
            pass

    # Method 4: Try common timestamp formats at start of line
    result = _try_common_formats(line)
    if result:
        return result

    # Method 5: Try dateutil parser as fallback
    try:
        # Split line and try parsing first token
        parts = line.split()
        if parts:
            return date_parser.parse(parts[0], fuzzy=False)
    except Exception:
        pass

    return None


def _try_common_formats(line: str) -> Optional[datetime]:
    """Try common timestamp formats on a line.

    Args:
        line: Log line content (may be stripped of brackets)

    Returns:
        datetime object if found, None otherwise
    """
    # First, try to detect and parse timestamps with microseconds
    # These need special handling because the length can vary
    if len(line) >= 21:
        # Check for pattern like "2024-01-01 10:00:00." or "2024-01-01T10:00:00."
        if line[4] == '-':
            if line[13] == ':' and line[16] == ':':
                # Format: YYYY-MM-DD HH:MM:SS[.fffffff]
                try:
                    # If there's a dot at position 19, parse with microseconds
                    if len(line) > 19 and line[19] == '.':
                        timestamp_end = len(line)
                        if ' ' in line[19:]:
                            timestamp_end = line.index(' ', 19)
                        timestamp_str = line[:timestamp_end]
                        return datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S.%f")
                except ValueError:
                    pass

            elif line[13] == 'T':
                # Format: YYYY-MM-DDTHH:MM:SS[.fffffff][Z]
                try:
                    if len(line) > 19:
                        timestamp_end = len(line)
                        for c in [' ', 'Z']:
                            if c in line[19:]:
                                idx = line.index(c, 19)
                                timestamp_end = min(timestamp_end, idx)
                                break
                        timestamp_str = line[:timestamp_end]
                        if 'Z' in timestamp_str:
                            return datetime.strptime(timestamp_str, "%Y-%m-%dT%H:%M:%S.%fZ")
                        else:
                            return datetime.strptime(timestamp_str, "%Y-%m-%dT%H:%M:%S.%f")
                except ValueError:
                    pass

    # Try formats with exact length matching (no microseconds)
    # Map pattern to its length
    pattern_lengths = [
        ("%Y-%m-%d %H:%M:%S", 19),      # 2024-01-01 10:00:00
        ("%Y-%m-%dT%H:%M:%S", 19),      # 2024-01-01T10:00:00
        ("%Y-%m-%dT%H:%M:%SZ", 20),     # 2024-01-01T10:00:00Z
        ("%d/%m/%Y %H:%M:%S", 19),      # 01/01/2024 10:00:00
        ("%m/%d/%Y %H:%M:%S", 19),      # 01/01/2024 10:00:00
        ("%Y/%m/%d %H:%M:%S", 19),      # 2024/01/01 10:00:00
    ]

    for pattern, length in pattern_lengths:
        if len(line) >= length:
            try:
                timestamp_str = line[:length]
                return datetime.strptime(timestamp_str, pattern)
            except ValueError:
                continue

    return None


def sort_files_chronologically(
    files: list[FileMetadata],
    config: LogAnalyzerConfig,
) -> list[FileMetadata]:
    """Sort files chronologically based on configured strategy.

    Args:
        files: List of file metadata objects
        config: Log analyzer configuration

    Returns:
        Sorted list of file metadata
    """
    strategy = config.global_settings.cross_file_matching.file_ordering_strategy
    custom_order = config.global_settings.cross_file_matching.custom_file_order

    if strategy == FileOrderingStrategy.FIRST_TIMESTAMP:
        return _sort_by_first_timestamp(files)
    elif strategy == FileOrderingStrategy.MODIFICATION_TIME:
        return _sort_by_modification_time(files)
    elif strategy == FileOrderingStrategy.FILENAME:
        return _sort_by_filename(files)
    elif strategy == FileOrderingStrategy.CUSTOM:
        return _sort_by_custom_order(files, custom_order)
    else:
        return files


def _sort_by_first_timestamp(files: list[FileMetadata]) -> list[FileMetadata]:
    """Sort by first timestamp in file.

    Files without timestamps are placed at the end.
    """
    def sort_key(metadata: FileMetadata):
        if metadata.first_timestamp is None:
            return (1, "")  # Files without timestamps go last
        return (0, metadata.first_timestamp)

    return sorted(files, key=sort_key)


def _sort_by_modification_time(files: list[FileMetadata]) -> list[FileMetadata]:
    """Sort by file modification time.

    Files without mtime are placed at the end.
    """
    def sort_key(metadata: FileMetadata):
        if metadata.modification_time is None:
            return (1, "")
        return (0, metadata.modification_time)

    return sorted(files, key=sort_key)


def _sort_by_filename(files: list[FileMetadata]) -> list[FileMetadata]:
    """Sort by filename lexicographically."""
    return sorted(files, key=lambda m: m.file_path.name)


def _sort_by_custom_order(files: list[FileMetadata], custom_order: list[str]) -> list[FileMetadata]:
    """Sort by custom order specified in config.

    Files not in custom order are placed at the end in filename order.
    """
    file_map = {str(m.file_path): m for m in files}

    ordered = []
    remaining = []

    for path_str in custom_order:
        if path_str in file_map:
            ordered.append(file_map[path_str])
        else:
            # Warn about missing file
            remaining.append(file_map.get(path_str))

    # Add remaining files in filename order
    for metadata in files:
        if str(metadata.file_path) not in custom_order:
            remaining.append(metadata)

    # Sort remaining by filename
    remaining.sort(key=lambda m: m.file_path.name)

    return ordered + remaining


def scan_directory(
    root_path: Path,
    recursive: bool = True,
    patterns: Optional[list[str]] = None,
) -> list[Path]:
    """Scan directory for log files.

    Args:
        root_path: Root directory to scan
        recursive: Whether to scan subdirectories
        patterns: File patterns to match (default: ["*.log", "*.txt"])

    Returns:
        List of file paths found

    Raises:
        ConfigError: If root_path doesn't exist
    """
    if not root_path.exists():
        raise ConfigError(f"Path does not exist: {root_path}")

    if patterns is None:
        patterns = ["*.log", "*.txt"]

    files = []

    if root_path.is_file():
        # Single file
        files.append(root_path)
    elif root_path.is_dir():
        # Directory scan
        if recursive:
            for item in root_path.rglob("*"):
                if item.is_file() and matches_file_pattern(item, patterns):
                    files.append(item)
        else:
            for item in root_path.iterdir():
                if item.is_file() and matches_file_pattern(item, patterns):
                    files.append(item)
    else:
        raise ConfigError(f"Path is neither file nor directory: {root_path}")

    return files


def collect_log_files(
    paths: list[Path],
    config: LogAnalyzerConfig,
) -> list[FileMetadata]:
    """Collect and prepare log files for processing.

    Args:
        paths: List of file/directory paths
        config: Log analyzer configuration

    Returns:
        List of file metadata sorted chronologically
    """
    all_files = []

    for path in paths:
        files = scan_directory(
            path,
            recursive=config.global_settings.recursive,
            patterns=config.global_settings.file_patterns,
        )
        all_files.extend(files)

    # Extract metadata
    metadata_list = []
    for file_path in all_files:
        metadata = extract_file_metadata(
            file_path,
            config.global_settings.timestamp_format,
            config.global_settings.timestamp_patterns,
        )
        metadata_list.append(metadata)

    # Sort chronologically
    sorted_metadata = sort_files_chronologically(metadata_list, config)

    return sorted_metadata
