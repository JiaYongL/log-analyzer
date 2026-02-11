# Quick Start Guide

## Installation

### Option 1: Install from PyPI (Recommended)
```bash
pip install log-analyzer
```

### Option 2: Install from GitHub
```bash
pip install git+https://github.com/yourusername/log-analyzer.git
```

### Option 3: Install from local file
```bash
pip install /path/to/log_analyzer-0.1.0-py3-none-any.whl
```

## First Steps

### 1. Generate a Configuration File

```bash
log-analyzer generate-config my-config.yaml
```

### 2. Edit the Configuration

Open `my-config.yaml` and define your event patterns:

```yaml
global:
  timestamp_format: "%Y-%m-%d %H:%M:%S.%f"
  recursive: true
  file_patterns:
    - "*.log"

  cross_file_matching:
    enabled: true
    file_ordering_strategy: "first_timestamp"

features:
  - name: "api_call"
    start_pattern: "API_START"
    end_pattern: "API_END"
    description: "External API calls"

  - name: "db_query"
    start_pattern: "QUERY_START"
    end_pattern: "QUERY_END"
    description: "Database queries"
```

### 3. Analyze Your Logs

```bash
# Basic analysis
log-analyzer analyze /path/to/logs --config my-config.yaml

# Output to CSV
log-analyzer analyze /path/to/logs --config my-config.yaml --format csv -o results.csv

# Show per-file statistics
log-analyzer analyze /path/to/logs --config my-config.yaml --by-file

# Verbose mode with warnings
log-analyzer analyze /path/to/logs --config my-config.yaml --verbose
```

## Supported Timestamp Formats

The tool auto-detects common formats:

| Format | Example |
|--------|---------|
| Standard | `2024-01-15 09:00:15.000` |
| Bracketed | `[2024-01-15 09:00:15.000]` |
| ISO | `2024-01-15T09:00:15.000Z` |
| US Date | `01/15/2024 09:00:15` |
| European | `15/01/2024 09:00:15` |

## Example Log Format

```
[2024-01-15 09:00:00.123] Application started
[2024-01-15 09:00:01.500] API_START Calling external service
[2024-01-15 09:00:02.000] API response received
[2024-01-15 09:00:02.234] API_END Call completed
[2024-01-15 09:00:05.000] QUERY_START SELECT * FROM users
[2024-01-15 09:00:05.100] Query executing...
[2024-01-15 09:00:05.500] QUERY_END Query completed
```

## Understanding the Output

### Statistics Summary
```
Total events: 10
Complete events: 9
Incomplete events: 1 (orphaned start markers)
Cross-file events: 2 (span multiple files)
```

### Per-Event Statistics
```
api_call:
  Count: 5
  Mean duration: 234.56 ms
  Median: 200.00 ms
  P95: 500.00 ms
```

## Common Issues

### No Events Found
- Verify regex patterns match your log format
- Check timestamp format matches your logs
- Use `--verbose` to see parsing warnings

### Incorrect Timestamps
- Specify `timestamp_format` in config
- Ensure timestamps are at start of log lines

### Cross-File Events Not Matching
- Verify `cross_file_matching.enabled: true`
- Check `file_ordering_strategy`
- Use `--verbose` to see pending event counts

## Getting Help

- Full documentation: See README.md
- Report issues: https://github.com/yourusername/log-analyzer/issues
- Release guide: See RELEASE.md
