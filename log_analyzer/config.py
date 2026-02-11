"""Configuration file parser for log analyzer."""

import json
from pathlib import Path

import yaml

from .models import (
    CrossFileConfig,
    FeatureConfig,
    FileOrderingStrategy,
    GlobalConfig,
    LogAnalyzerConfig,
)


class ConfigError(Exception):
    """Exception raised for configuration errors."""

    pass


def load_config(config_path: Path) -> LogAnalyzerConfig:
    """Load configuration from YAML or JSON file.

    Args:
        config_path: Path to configuration file

    Returns:
        LogAnalyzerConfig object

    Raises:
        ConfigError: If file cannot be loaded or parsed
    """
    if not config_path.exists():
        raise ConfigError(f"Configuration file not found: {config_path}")

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            if config_path.suffix in [".yaml", ".yml"]:
                data = yaml.safe_load(f)
            elif config_path.suffix == ".json":
                data = json.load(f)
            else:
                raise ConfigError(
                    f"Unsupported file format: {config_path.suffix}. "
                    "Use .yaml, .yml, or .json"
                )
    except yaml.YAMLError as e:
        raise ConfigError(f"Invalid YAML syntax: {e}")
    except json.JSONDecodeError as e:
        raise ConfigError(f"Invalid JSON syntax: {e}")
    except Exception as e:
        raise ConfigError(f"Error reading configuration file: {e}")

    if data is None:
        raise ConfigError("Configuration file is empty")

    return _parse_config_data(data)


def _parse_config_data(data: dict) -> LogAnalyzerConfig:
    """Parse configuration data dictionary into LogAnalyzerConfig.

    Args:
        data: Configuration dictionary

    Returns:
        LogAnalyzerConfig object

    Raises:
        ConfigError: If configuration is invalid
    """
    # Parse global settings
    global_data = data.get("global", {})
    cross_file_data = global_data.get("cross_file_matching", {})

    global_config = GlobalConfig(
        timestamp_format=global_data.get("timestamp_format"),
        timestamp_patterns=global_data.get("timestamp_patterns"),
        recursive=global_data.get("recursive", True),
        file_patterns=global_data.get("file_patterns", ["*.log", "*.txt"]),
        encoding=global_data.get("encoding", "utf-8"),
        cross_file_matching=_parse_cross_file_config(cross_file_data),
    )

    # Parse features
    features_data = data.get("features", [])
    if not features_data:
        raise ConfigError("No features defined in configuration")

    features = []
    feature_names = set()

    for feature_data in features_data:
        feature = _parse_feature_config(feature_data)

        # Check for duplicate feature names
        if feature.name in feature_names:
            raise ConfigError(f"Duplicate feature name: {feature.name}")
        feature_names.add(feature.name)

        features.append(feature)

    return LogAnalyzerConfig(
        global_settings=global_config,
        features=features,
    )


def _parse_cross_file_config(data: dict) -> CrossFileConfig:
    """Parse cross-file matching configuration.

    Args:
        data: Cross-file configuration dictionary

    Returns:
        CrossFileConfig object
    """
    strategy_str = data.get("file_ordering_strategy", "first_timestamp")

    try:
        strategy = FileOrderingStrategy(strategy_str)
    except ValueError:
        valid_strategies = [s.value for s in FileOrderingStrategy]
        raise ConfigError(
            f"Invalid file_ordering_strategy: {strategy_str}. "
            f"Must be one of: {valid_strategies}"
        )

    return CrossFileConfig(
        enabled=data.get("enabled", True),
        file_ordering_strategy=strategy,
        custom_file_order=data.get("custom_file_order", []),
        staleness_timeout_seconds=data.get("staleness_timeout_seconds"),
        max_pending_events=data.get("max_pending_events", 1000),
    )


def _parse_feature_config(data: dict) -> FeatureConfig:
    """Parse feature configuration.

    Args:
        data: Feature configuration dictionary

    Returns:
        FeatureConfig object

    Raises:
        ConfigError: If configuration is invalid
    """
    name = data.get("name")
    if not name:
        raise ConfigError("Feature missing required field: name")

    start_pattern = data.get("start_pattern")
    if not start_pattern:
        raise ConfigError(f"Feature '{name}' missing required field: start_pattern")

    end_pattern = data.get("end_pattern")
    if not end_pattern:
        raise ConfigError(f"Feature '{name}' missing required field: end_pattern")

    return FeatureConfig(
        name=name,
        start_pattern=start_pattern,
        end_pattern=end_pattern,
        description=data.get("description"),
    )


def validate_config(config: LogAnalyzerConfig) -> list[str]:
    """Validate configuration and return list of warnings/errors.

    Args:
        config: Configuration to validate

    Returns:
        List of warning messages (empty if valid)
    """
    warnings = []

    # Validate cross-file settings
    if config.global_settings.cross_file_matching.enabled:
        xc = config.global_settings.cross_file_matching

        if xc.staleness_timeout_seconds is not None:
            if xc.staleness_timeout_seconds <= 0:
                warnings.append(
                    "staleness_timeout_seconds must be positive, "
                    f"got: {xc.staleness_timeout_seconds}"
                )

        if xc.max_pending_events <= 0:
            warnings.append(
                "max_pending_events must be positive, "
                f"got: {xc.max_pending_events}"
            )

        if xc.file_ordering_strategy == FileOrderingStrategy.CUSTOM:
            if not xc.custom_file_order:
                warnings.append(
                    "file_ordering_strategy is 'custom' but no custom_file_order provided"
                )

        if config.global_settings.timestamp_format is None:
            warnings.append(
                "cross_file_matching is enabled but no timestamp_format specified. "
                "Auto-detection may be inaccurate."
            )

    return warnings


def generate_default_config(output_path: Path) -> None:
    """Generate a default configuration file as a template.

    Args:
        output_path: Path where config file should be written
    """
    template = """# Log Analyzer Configuration File
# This file defines patterns for extracting timing data from log files

# Global settings
global:
  # Optional: Specify timestamp format (strptime format)
  # If not specified, the tool will auto-detect common formats
  timestamp_format: "%Y-%m-%d %H:%M:%S.%f"

  # Optional: Custom regex patterns to extract timestamps from log lines
  # Each pattern must contain a named capture group 'ts' for the timestamp
  # The tool will try these patterns in order before falling back to auto-detection
  # Uncomment and modify as needed for your log format
  # timestamp_patterns:
  #   - 'time=(?P<ts>[^\\s]+)'                 # Extract from "time=2024-01-15 09:00:00"
  #   - '\\[(?P<ts>\\d{4}-\\d{2}-\\d{2}[^\\]]*)\\]'  # Extract from [2024-01-15 09:00:00.123]
  #   - '(?P<ts>\\d{4}-\\d{2}-\\d{2}T[^\\s]+)'  # Extract ISO time: 2024-01-15T09:00:00
  #   - 'ts:\\s*(?P<ts>[^\\s,]+)'              # Extract from "ts: 2024-01-15 09:00:00"

  # Scan subdirectories recursively
  recursive: true

  # File patterns to include
  file_patterns:
    - "*.log"
    - "*.txt"

  # File encoding
  encoding: "utf-8"

  # Cross-file event matching settings
  cross_file_matching:
    # Enable matching events that span multiple files
    enabled: true

    # How to order files chronologically
    # Options: first_timestamp, modification_time, filename, custom
    file_ordering_strategy: "first_timestamp"

    # Custom file order (only used when strategy is "custom")
    custom_file_order: []

    # Timeout for unmatched start markers in seconds
    # Set to null to disable timeout
    staleness_timeout_seconds: 3600

    # Maximum pending events before forcing flush
    max_pending_events: 1000

# Feature/event definitions
features:
  - name: "user_login"
    start_pattern: 'START: LOGIN'
    end_pattern: 'END: LOGIN'
    description: "User authentication process"

  - name: "database_query"
    start_pattern: '=== QUERY START ==='
    end_pattern: '=== QUERY END ==='
    description: "Database query execution"

  - name: "api_request"
    start_pattern: 'TIMING: API_REQUEST_START'
    end_pattern: 'TIMING: API_REQUEST_END'
    description: "External API call"
"""

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(template)
