"""Tests for configuration parser."""

import json
import tempfile
from pathlib import Path

import pytest
import yaml

from log_analyzer.config import ConfigError, generate_default_config, load_config, validate_config
from log_analyzer.models import FileOrderingStrategy


def test_load_yaml_config():
    """Test loading YAML configuration."""
    config_data = {
        "global": {
            "timestamp_format": "%Y-%m-%d %H:%M:%S",
            "recursive": True,
            "file_patterns": ["*.log"],
            "encoding": "utf-8",
            "cross_file_matching": {
                "enabled": True,
                "file_ordering_strategy": "first_timestamp",
                "staleness_timeout_seconds": 3600,
                "max_pending_events": 1000,
            },
        },
        "features": [
            {
                "name": "test_event",
                "start_pattern": "START",
                "end_pattern": "END",
                "description": "Test event",
            }
        ],
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(config_data, f)
        temp_path = Path(f.name)

    try:
        config = load_config(temp_path)

        assert config.global_settings.timestamp_format == "%Y-%m-%d %H:%M:%S"
        assert config.global_settings.recursive is True
        assert config.global_settings.file_patterns == ["*.log"]
        assert len(config.features) == 1
        assert config.features[0].name == "test_event"
        assert config.global_settings.cross_file_matching.enabled is True
    finally:
        temp_path.unlink()


def test_load_json_config():
    """Test loading JSON configuration."""
    config_data = {
        "global": {
            "recursive": False,
        },
        "features": [
            {
                "name": "event1",
                "start_pattern": "\\[START\\]",
                "end_pattern": "\\[END\\]",
            }
        ],
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(config_data, f)
        temp_path = Path(f.name)

    try:
        config = load_config(temp_path)

        assert config.global_settings.recursive is False
        assert len(config.features) == 1
        assert config.features[0].name == "event1"
    finally:
        temp_path.unlink()


def test_load_nonexistent_file():
    """Test loading non-existent configuration file."""
    with pytest.raises(ConfigError, match="Configuration file not found"):
        load_config(Path("/nonexistent/config.yaml"))


def test_load_invalid_yaml():
    """Test loading invalid YAML."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write("invalid: yaml: content:\n  - broken")
        temp_path = Path(f.name)

    try:
        with pytest.raises(ConfigError, match="Invalid YAML syntax"):
            load_config(temp_path)
    finally:
        temp_path.unlink()


def test_load_empty_config():
    """Test loading empty configuration."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write("")
        temp_path = Path(f.name)

    try:
        with pytest.raises(ConfigError, match="Configuration file is empty"):
            load_config(temp_path)
    finally:
        temp_path.unlink()


def test_config_no_features():
    """Test configuration without features."""
    config_data = {
        "global": {
            "recursive": True,
        },
        "features": [],
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(config_data, f)
        temp_path = Path(f.name)

    try:
        with pytest.raises(ConfigError, match="No features defined"):
            load_config(temp_path)
    finally:
        temp_path.unlink()


def test_feature_missing_name():
    """Test feature configuration missing name."""
    config_data = {
        "features": [
            {
                "start_pattern": "START",
                "end_pattern": "END",
            }
        ],
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(config_data, f)
        temp_path = Path(f.name)

    try:
        with pytest.raises(ConfigError, match="missing required field: name"):
            load_config(temp_path)
    finally:
        temp_path.unlink()


def test_feature_missing_start_pattern():
    """Test feature configuration missing start pattern."""
    config_data = {
        "features": [
            {
                "name": "test",
                "end_pattern": "END",
            }
        ],
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(config_data, f)
        temp_path = Path(f.name)

    try:
        with pytest.raises(ConfigError, match="missing required field: start_pattern"):
            load_config(temp_path)
    finally:
        temp_path.unlink()


def test_duplicate_feature_names():
    """Test duplicate feature names."""
    config_data = {
        "features": [
            {"name": "test", "start_pattern": "START1", "end_pattern": "END1"},
            {"name": "test", "start_pattern": "START2", "end_pattern": "END2"},
        ],
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(config_data, f)
        temp_path = Path(f.name)

    try:
        with pytest.raises(ConfigError, match="Duplicate feature name"):
            load_config(temp_path)
    finally:
        temp_path.unlink()


def test_invalid_file_ordering_strategy():
    """Test invalid file ordering strategy."""
    config_data = {
        "global": {
            "cross_file_matching": {
                "file_ordering_strategy": "invalid_strategy",
            },
        },
        "features": [
            {"name": "test", "start_pattern": "START", "end_pattern": "END"},
        ],
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(config_data, f)
        temp_path = Path(f.name)

    try:
        with pytest.raises(ConfigError, match="Invalid file_ordering_strategy"):
            load_config(temp_path)
    finally:
        temp_path.unlink()


def test_validate_config_valid():
    """Test validation of valid configuration."""
    config_data = {
        "global": {
            "timestamp_format": "%Y-%m-%d %H:%M:%S",
            "cross_file_matching": {
                "enabled": True,
                "staleness_timeout_seconds": 3600,
                "max_pending_events": 1000,
                "file_ordering_strategy": "first_timestamp",
            },
        },
        "features": [
            {"name": "test", "start_pattern": "START", "end_pattern": "END"},
        ],
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(config_data, f)
        temp_path = Path(f.name)

    try:
        config = load_config(temp_path)
        warnings = validate_config(config)

        assert len(warnings) == 0
    finally:
        temp_path.unlink()


def test_validate_config_negative_timeout():
    """Test validation with negative timeout."""
    config_data = {
        "global": {
            "cross_file_matching": {
                "staleness_timeout_seconds": -100,
            },
        },
        "features": [
            {"name": "test", "start_pattern": "START", "end_pattern": "END"},
        ],
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(config_data, f)
        temp_path = Path(f.name)

    try:
        config = load_config(temp_path)
        warnings = validate_config(config)

        assert len(warnings) > 0
        assert any("staleness_timeout_seconds must be positive" in w for w in warnings)
    finally:
        temp_path.unlink()


def test_validate_config_custom_order_without_list():
    """Test validation with custom strategy but no order list."""
    config_data = {
        "global": {
            "cross_file_matching": {
                "file_ordering_strategy": "custom",
                "custom_file_order": [],
            },
        },
        "features": [
            {"name": "test", "start_pattern": "START", "end_pattern": "END"},
        ],
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(config_data, f)
        temp_path = Path(f.name)

    try:
        config = load_config(temp_path)
        warnings = validate_config(config)

        assert len(warnings) > 0
        assert any("custom_file_order provided" in w for w in warnings)
    finally:
        temp_path.unlink()


def test_generate_default_config():
    """Test generating default configuration."""
    with tempfile.TemporaryDirectory() as temp_dir:
        output_path = Path(temp_dir) / "config.yaml"

        generate_default_config(output_path)

        assert output_path.exists()

        # Load and verify it's valid
        config = load_config(output_path)

        assert len(config.features) > 0
        assert config.global_settings.recursive is True
        assert config.global_settings.cross_file_matching.enabled is True


def test_get_feature_by_name():
    """Test getting feature by name."""
    config_data = {
        "features": [
            {"name": "event1", "start_pattern": "S1", "end_pattern": "E1"},
            {"name": "event2", "start_pattern": "S2", "end_pattern": "E2"},
        ],
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(config_data, f)
        temp_path = Path(f.name)

    try:
        config = load_config(temp_path)

        feature = config.get_feature_by_name("event1")
        assert feature is not None
        assert feature.name == "event1"

        feature = config.get_feature_by_name("nonexistent")
        assert feature is None
    finally:
        temp_path.unlink()
