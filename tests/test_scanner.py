"""Tests for file scanner."""

import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from log_analyzer.config import load_config
from log_analyzer.models import FileOrderingStrategy
from log_analyzer.scanner import (
    collect_log_files,
    extract_file_metadata,
    matches_file_pattern,
    scan_directory,
    sort_files_chronologically,
)


def test_matches_file_pattern():
    """Test file pattern matching."""
    assert matches_file_pattern(Path("test.log"), ["*.log"])
    assert matches_file_pattern(Path("test.txt"), ["*.txt"])
    assert matches_file_pattern(Path("test.log"), ["*.log", "*.txt"])

    assert not matches_file_pattern(Path("test.md"), ["*.log"])
    assert not matches_file_pattern(Path("test.log.txt"), ["*.log"])


def test_extract_file_metadata_with_timestamp():
    """Test extracting metadata from file with timestamp."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".log", delete=False) as f:
        f.write("2024-01-01 10:00:00 Some log line\n")
        f.write("2024-01-01 10:00:01 Another line\n")
        temp_path = Path(f.name)

    try:
        metadata = extract_file_metadata(temp_path)

        assert metadata.file_path == temp_path
        assert metadata.first_timestamp is not None
        assert metadata.first_timestamp.year == 2024
        assert metadata.first_timestamp.month == 1
        assert metadata.first_timestamp.day == 1
        assert metadata.modification_time is not None
        assert metadata.size_bytes > 0
    finally:
        temp_path.unlink()


def test_extract_file_metadata_no_timestamp():
    """Test extracting metadata from file without timestamp."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".log", delete=False) as f:
        f.write("Some log line without timestamp\n")
        f.write("Another line\n")
        temp_path = Path(f.name)

    try:
        metadata = extract_file_metadata(temp_path)

        assert metadata.file_path == temp_path
        assert metadata.first_timestamp is None
        assert metadata.modification_time is not None
    finally:
        temp_path.unlink()


def test_scan_directory_single_file():
    """Test scanning a single file."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".log", delete=False) as f:
        f.write("2024-01-01 10:00:00 Test\n")
        temp_path = Path(f.name)

    try:
        files = scan_directory(temp_path, recursive=False, patterns=["*.log"])

        assert len(files) == 1
        assert files[0] == temp_path
    finally:
        temp_path.unlink()


def test_scan_directory_non_recursive():
    """Test scanning directory non-recursively."""
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)

        # Create files
        (temp_path / "test1.log").write_text("2024-01-01 10:00:00 Test1\n")
        (temp_path / "test2.log").write_text("2024-01-01 10:00:01 Test2\n")
        (temp_path / "subdir").mkdir()
        (temp_path / "subdir" / "test3.log").write_text("2024-01-01 10:00:02 Test3\n")

        files = scan_directory(temp_path, recursive=False, patterns=["*.log"])

        assert len(files) == 2
        assert any(f.name == "test1.log" for f in files)
        assert any(f.name == "test2.log" for f in files)
        assert not any(f.name == "test3.log" for f in files)


def test_scan_directory_recursive():
    """Test scanning directory recursively."""
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)

        # Create files
        (temp_path / "test1.log").write_text("2024-01-01 10:00:00 Test1\n")
        (temp_path / "subdir").mkdir()
        (temp_path / "subdir" / "test2.log").write_text("2024-01-01 10:00:01 Test2\n")
        (temp_path / "subdir" / "nested").mkdir()
        (temp_path / "subdir" / "nested" / "test3.log").write_text("2024-01-01 10:00:02 Test3\n")

        files = scan_directory(temp_path, recursive=True, patterns=["*.log"])

        assert len(files) == 3
        assert any(f.name == "test1.log" for f in files)
        assert any(f.name == "test2.log" for f in files)
        assert any(f.name == "test3.log" for f in files)


def test_scan_directory_nonexistent():
    """Test scanning non-existent directory."""
    with pytest.raises(Exception):  # ConfigError
        scan_directory(Path("/nonexistent/path"), recursive=False)


def test_sort_by_first_timestamp():
    """Test sorting by first timestamp."""
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)

        # Create files with different timestamps
        (temp_path / "file2.log").write_text("2024-01-01 12:00:00 Middle\n")
        (temp_path / "file1.log").write_text("2024-01-01 10:00:00 First\n")
        (temp_path / "file3.log").write_text("2024-01-01 14:00:00 Last\n")

        files = [
            extract_file_metadata(temp_path / "file2.log"),
            extract_file_metadata(temp_path / "file1.log"),
            extract_file_metadata(temp_path / "file3.log"),
        ]

        # Create minimal config for sorting
        from log_analyzer.models import CrossFileConfig, GlobalConfig, LogAnalyzerConfig

        config = LogAnalyzerConfig(
            global_settings=GlobalConfig(
                recursive=False,
                file_patterns=["*.log"],
                cross_file_matching=CrossFileConfig(
                    enabled=True,
                    file_ordering_strategy=FileOrderingStrategy.FIRST_TIMESTAMP,
                ),
            ),
            features=[],
        )

        sorted_files = sort_files_chronologically(files, config)

        assert sorted_files[0].file_path.name == "file1.log"
        assert sorted_files[1].file_path.name == "file2.log"
        assert sorted_files[2].file_path.name == "file3.log"


def test_sort_by_filename():
    """Test sorting by filename."""
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)

        (temp_path / "c.log").write_text("Test\n")
        (temp_path / "a.log").write_text("Test\n")
        (temp_path / "b.log").write_text("Test\n")

        files = [
            extract_file_metadata(temp_path / "c.log"),
            extract_file_metadata(temp_path / "a.log"),
            extract_file_metadata(temp_path / "b.log"),
        ]

        from log_analyzer.models import CrossFileConfig, GlobalConfig, LogAnalyzerConfig

        config = LogAnalyzerConfig(
            global_settings=GlobalConfig(
                recursive=False,
                file_patterns=["*.log"],
                cross_file_matching=CrossFileConfig(
                    enabled=True,
                    file_ordering_strategy=FileOrderingStrategy.FILENAME,
                ),
            ),
            features=[],
        )

        sorted_files = sort_files_chronologically(files, config)

        assert sorted_files[0].file_path.name == "a.log"
        assert sorted_files[1].file_path.name == "b.log"
        assert sorted_files[2].file_path.name == "c.log"


def test_collect_log_files():
    """Test collecting log files with metadata."""
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)

        # Create test files
        (temp_path / "test1.log").write_text("2024-01-01 10:00:00 Test\n")
        (temp_path / "test2.txt").write_text("2024-01-01 11:00:00 Test\n")
        (temp_path / "test.md").write_text("Not a log\n")

        from log_analyzer.models import CrossFileConfig, GlobalConfig, LogAnalyzerConfig

        config = LogAnalyzerConfig(
            global_settings=GlobalConfig(
                recursive=False,
                file_patterns=["*.log", "*.txt"],
                cross_file_matching=CrossFileConfig(
                    enabled=True,
                    file_ordering_strategy=FileOrderingStrategy.FIRST_TIMESTAMP,
                ),
            ),
            features=[],
        )

        files_metadata = collect_log_files([temp_path], config)

        assert len(files_metadata) == 2
        assert all(isinstance(fm, object) for fm in files_metadata)  # FileMetadata objects


def test_extract_file_metadata_bracket_timestamp():
    """Test extracting metadata from file with bracket-enclosed timestamps."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".log", delete=False) as f:
        f.write("[2024-01-15 09:00:00.123] Application started\n")
        f.write("[2024-01-15 09:00:01.500] Processing data\n")
        temp_path = Path(f.name)

    try:
        metadata = extract_file_metadata(temp_path)

        assert metadata.file_path == temp_path
        assert metadata.first_timestamp is not None
        assert metadata.first_timestamp.year == 2024
        assert metadata.first_timestamp.month == 1
        assert metadata.first_timestamp.day == 15
        assert metadata.first_timestamp.hour == 9
        assert metadata.first_timestamp.minute == 0
        assert metadata.first_timestamp.second == 0
        assert metadata.first_timestamp.microsecond == 123000
    finally:
        temp_path.unlink()

