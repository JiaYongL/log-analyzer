# Log Analyzer

A Python-based command-line tool for extracting and analyzing timing data from log files. The tool identifies event markers (start/end flags) in logs, calculates elapsed time, handles multiple occurrences, supports cross-file event matching, and generates comprehensive statistics using pandas.

## Features

- **Pattern-Based Event Detection**: Define custom start/end markers using regex patterns
- **Cross-File Event Matching**: Events can span across multiple log files
- **Multiple File Processing**: Analyze entire directories of log files
- **Flexible File Ordering**: Configure how files are ordered chronologically
- **Configurable Stale Event Detection**: Handle orphaned start markers
- **Multiple Output Formats**: Console table, CSV, or JSON export
- **Comprehensive Statistics**: Mean, median, percentiles, per-file breakdowns
- **Recursive Directory Scanning**: Automatically discover logs in nested directories

## Installation

### Requirements

- Python 3.9 or higher
- pip package manager

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Install in Development Mode

```bash
pip install -e .
```

## Quick Start

### 1. Generate a Configuration File

```bash
python -m src.cli generate-config config.yaml
```

### 2. Edit the Configuration

Edit `config.yaml` to define your event patterns:

```yaml
global:
  timestamp_format: "%Y-%m-%d %H:%M:%S.%f"
  recursive: true
  file_patterns:
    - "*.log"

  cross_file_matching:
    enabled: true
    file_ordering_strategy: "first_timestamp"
    staleness_timeout_seconds: 3600
    max_pending_events: 1000

features:
  - name: "user_login"
    start_pattern: "\\[START: LOGIN\\]"
    end_pattern: "\\[END: LOGIN\\]"
    description: "User authentication process"

  - name: "database_query"
    start_pattern: "=== QUERY START ==="
    end_pattern: "=== QUERY END ==="
    description: "Database query execution"
```

### 3. Analyze Your Logs

```bash
python -m src.cli analyze /path/to/logs --config config.yaml
```

## Usage

### Basic Commands

```bash
# Analyze logs in a directory
log-analyzer analyze /var/log/myapp --config config.yaml

# Analyze a single file
log-analyzer analyze /var/log/myapp/app.log --config config.yaml

# Output to CSV
log-analyzer analyze /var/log/myapp --config config.yaml --format csv -o results.csv

# Output to JSON
log-analyzer analyze /var/log/myapp --config config.yaml --format json -o results.json

# Filter by specific event
log-analyzer analyze /var/log/myapp --config config.yaml --filter user_login

# Include per-file statistics
log-analyzer analyze /var/log/myapp --config config.yaml --by-file

# Show incomplete events
log-analyzer analyze /var/log/myapp --config config.yaml --show-incomplete

# Verbose output with warnings
log-analyzer analyze /var/log/myapp --config config.yaml --verbose
```

### Cross-File Options

```bash
# Disable cross-file matching
log-analyzer analyze /var/log/myapp --config config.yaml --no-cross-file

# Use specific file ordering strategy
log-analyzer analyze /var/log/myapp --config config.yaml --file-ordering modification_time

# Set custom timeout for stale events (in seconds)
log-analyzer analyze /var/log/myapp --config config.yaml --staleness-timeout 7200

# Set maximum pending events before flush
log-analyzer analyze /var/log/myapp --config config.yaml --max-pending 500
```

### Configuration Management

```bash
# Validate a configuration file
log-analyzer validate-config config.yaml

# Generate a new configuration template
log-analyzer generate-config new_config.yaml
```

## Jupyter Notebook Integration

The log analyzer can be used as a Python API in Jupyter notebooks for interactive data exploration and analysis.

### Installation with Jupyter Support

```bash
pip install log-analyzer[jupyter]
```

### Basic Usage in Jupyter

```python
import log_analyzer as la

# Method 1: Using a config file (recommended)
df, stats, parsing_info = la.analyze_logs_from_config(
    log_paths='/path/to/logs',
    config_path='config.yaml',
    show_progress=True
)

# Display the DataFrame
df.head()

# Summary statistics
la.summary_statistics(df)
```

### Quick Analysis Without Config File

```python
# Define patterns inline
df = la.analyze_logs(
    log_paths='/path/to/logs',
    start_patterns={
        'login': r'\[START: LOGIN\]',
        'query': r'=== QUERY START ===',
    },
    end_patterns={
        'login': r'\[END: LOGIN\]',
        'query': r'=== QUERY END ===',
    }
)

# Explore data
df.groupby('event_name')['duration_ms'].mean()
df[df['is_cross_file']]
```

### Available API Functions

| Function | Description |
|----------|-------------|
| `analyze_logs_from_config()` | Analyze logs using a config file |
| `analyze_logs()` | Quick analysis with inline patterns |
| `summary_statistics()` | Generate summary statistics table |
| `plot_timeline()` | Visualize event timeline |
| `plot_durations()` | Plot duration distributions |
| `filter_dataframe()` | Filter DataFrame by criteria |
| `get_cross_file_events()` | Get only cross-file events |
| `get_incomplete_events()` | Get only incomplete events |

### Example: Data Exploration

```python
# Filter by event type
login_events = df[df['event_name'] == 'user_login']

# Calculate statistics
mean_duration = login_events['duration_ms'].mean()
median_duration = login_events['duration_ms'].median()

# Find slowest events
slowest = df.nlargest(10, 'duration_ms')

# Group by source file
by_file = df.groupby('start_file_name')['duration_ms'].agg(['mean', 'count'])

# Export to CSV
df.to_csv('results.csv', index=False)
```

### Example: Visualization

```python
# Plot timeline
la.plot_timeline(df, figsize=(14, 6))

# Plot box plots
la.plot_durations(df, kind='box')

# Plot histogram
la.plot_durations(df, kind='hist')
```

See [`examples/jupyter_tutorial.ipynb`](examples/jupyter_tutorial.ipynb) for a complete notebook tutorial.

## Configuration Reference

### Global Settings

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `timestamp_format` | string | `null` | strptime format for timestamps (auto-detected if null) |
| `recursive` | boolean | `true` | Scan subdirectories recursively |
| `file_patterns` | list | `["*.log", "*.txt"]` | Glob patterns for matching log files |
| `encoding` | string | `"utf-8"` | File encoding |

### Cross-File Matching Settings

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `enabled` | boolean | `true` | Enable cross-file event matching |
| `file_ordering_strategy` | string | `"first_timestamp"` | How to order files: `first_timestamp`, `modification_time`, `filename`, `custom` |
| `custom_file_order` | list | `[]` | Custom file order (when strategy is `custom`) |
| `staleness_timeout_seconds` | int | `null` | Timeout for unmatched events (null = no timeout) |
| `max_pending_events` | int | `1000` | Maximum pending events before forcing flush |

### Feature Definitions

Each feature requires:
- `name` (string): Unique identifier for the event
- `start_pattern` (string): Regex pattern matching start markers
- `end_pattern` (string): Regex pattern matching end markers
- `description` (string, optional): Human-readable description

## File Ordering Strategies

### `first_timestamp` (Default)
Extracts the first timestamp from each file and sorts chronologically. Best for logs where filenames don't reflect chronological order.

### `modification_time`
Uses file system modification time. Useful when log files are rotated/renamed but timestamps are unreliable.

### `filename`
Sorts lexicographically by filename. Useful for timestamp-based filenames (e.g., `app-2024-01-01.log`).

### `custom`
Uses explicit file order from configuration. Provides full control for complex scenarios.

## Output Formats

### Table (Default)
Human-readable console output with statistics summaries.

### CSV
Machine-readable format with all event data. Includes columns:
- `event_name`, `start_file_name`, `end_file_name`
- `start_time`, `end_time`, `duration_ms`
- `is_cross_file`, `is_complete`
- `occurrence_index`, `global_index`
- `start_line`, `end_line`

### JSON
Hierarchical structure with statistics and events:
```json
{
  "statistics": {
    "total_events": 100,
    "complete_events": 95,
    "incomplete_events": 5,
    "cross_file_events": 10,
    "by_event_type": { ... }
  },
  "events": [ ... ]
}
```

## Understanding the Output

### Statistics Summary

- **Total Events**: All events found (complete + incomplete)
- **Complete Events**: Events with both start and end markers
- **Incomplete Events**: Events with only start markers (orphaned)
- **Cross-File Events**: Events spanning multiple files

### Per-Event Statistics

For each event type:
- **Count**: Total occurrences
- **Mean/Median/Min/Max**: Duration statistics
- **P90/P95/P99**: Percentile durations
- **Complete/Incomplete**: Breakdown by status

### Event Table

Each event shows:
- Event name with `[CROSS-FILE]` or `[INCOMPLETE]` markers
- Source files (start → end)
- Duration in milliseconds
- Line numbers in source files

## Examples

See the `examples/` directory for:
- `example_config.yaml` - Detailed configuration with comments
- `sample_logs/` - Sample log files demonstrating various scenarios

## Troubleshooting

### No Events Found

**Problem**: Tool reports no events found.

**Solutions**:
1. Verify your regex patterns match log content
2. Check that timestamp_format matches your log format
3. Use `--verbose` to see parsing warnings
4. Validate config with `validate-config` command

### Incorrect Timestamps

**Problem**: Durations are wrong or timestamps are null.

**Solutions**:
1. Specify `timestamp_format` in config
2. Ensure timestamps are at the start of log lines
3. Check file encoding matches `encoding` setting

### Cross-File Events Not Matching

**Problem**: Events spanning files aren't being matched.

**Solutions**:
1. Verify `cross_file_matching.enabled` is `true`
2. Check `file_ordering_strategy` - files must be ordered chronologically
3. Use `--verbose` to see pending event counts
4. Ensure event names match exactly in start/end patterns

### Too Many Incomplete Events

**Problem**: Many events marked as incomplete.

**Solutions**:
1. Check if log files are truncated
2. Verify end patterns match log content
3. Adjust `staleness_timeout_seconds` if needed
4. Use `--show-incomplete` to see which events are affected

### Performance Issues

**Problem**: Analysis is slow on large datasets.

**Solutions**:
1. Reduce `max_pending_events` to limit memory usage
2. Process directories separately if needed
3. Use more specific `file_patterns` to exclude irrelevant files
4. Disable cross-file matching with `--no-cross-file` if not needed

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_config.py
```

### Project Structure

```
log-analyzer/
├── src/
│   ├── __init__.py
│   ├── cli.py              # Command-line interface
│   ├── parser.py           # Log parsing logic
│   ├── analyzer.py         # Timing analysis engine
│   ├── models.py           # Data models and schemas
│   ├── config.py           # Configuration file parser
│   ├── scanner.py          # Directory/file scanner
│   └── state.py            # Cross-file state management
├── tests/
│   ├── test_*.py           # Test files
│   └── fixtures/           # Test data
├── examples/               # Example configurations and logs
├── requirements.txt        # Python dependencies
├── pyproject.toml         # Project configuration
└── README.md              # This file
```

## License

MIT License

## Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request
