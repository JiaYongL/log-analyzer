# Python API Reference

Complete reference for using the log analyzer as a Python library.

## Installation

```bash
# Basic installation
pip install log-analyzer

# With visualization support
pip install log-analyzer[jupyter]

# From local file
pip install /path/to/log_analyzer-0.1.0-py3-none-any.whl
```

## Quick Start

```python
import log_analyzer as la

# Method 1: Using a config file (recommended)
df, stats, info = la.analyze_logs_from_config(
    log_paths='/path/to/logs',
    config_path='config.yaml'
)

# Method 2: Quick analysis without config
df = la.analyze_logs(
    log_paths='/path/to/logs',
    start_patterns={'event': r'START'},
    end_patterns={'event': r'END'}
)
```

## Main Functions

### analyze_logs_from_config()

Analyze logs using a configuration file.

**Parameters:**
- `log_paths` (str | Path | list): Path(s) to log files or directories
- `config_path` (str | Path): Path to YAML/JSON configuration file
- `show_progress` (bool): Show progress while parsing

**Returns:**
- `df` (pd.DataFrame): DataFrame with timing data
- `stats` (dict): Statistics dictionary
- `parsing_info` (ParsingStats): Parsing metadata

**Example:**
```python
df, stats, info = la.analyze_logs_from_config(
    '/var/log/app',
    'config.yaml'
)

print(f"Found {len(df)} events")
print(f"Files: {info.files_processed}")
```

### analyze_logs()

Quick analysis with inline configuration (no config file needed).

**Parameters:**
- `log_paths` (str | Path | list): Path(s) to log files or directories
- `start_patterns` (dict): Event names to start regex patterns
- `end_patterns` (dict): Event names to end regex patterns
- `timestamp_format` (str, optional): strptime format
- `timestamp_patterns` (list, optional): List of regex patterns with named 'ts' group for custom timestamp extraction
- `recursive` (bool): Scan subdirectories (default: True)
- `file_patterns` (list, optional): File glob patterns (default: ["*.log", "*.txt"])
- `cross_file_enabled` (bool): Enable cross-file matching (default: True)
- `show_progress` (bool): Show progress

**Returns:**
- `df` (pd.DataFrame): DataFrame with timing data

**Example:**
```python
df = la.analyze_logs(
    '/var/log/app',
    start_patterns={
        'api_call': r'API_START',
        'db_query': r'QUERY_START'
    },
    end_patterns={
        'api_call': r'API_END',
        'db_query': r'QUERY_END'
    },
    timestamp_patterns=[
        r'time=(?P<ts>[^\s]+)',           # Extract from "time=2024-01-15 09:00:00"
        r'\[(?P<ts>\d{4}-\d{2}-\d{2}[^\]]*)\]',  # Extract from [2024-01-15 09:00:00]
    ]
)
```

## DataFrame Functions

### summary_statistics(df)

Generate a summary statistics DataFrame.

**Parameters:**
- `df` (pd.DataFrame): DataFrame from analyze_logs()

**Returns:**
- pd.DataFrame: Summary statistics table

**Example:**
```python
summary = la.summary_statistics(df)
print(summary)
```

### filter_dataframe(df, ...)

Filter DataFrame by criteria.

**Parameters:**
- `df` (pd.DataFrame): Input DataFrame
- `event_name` (str, optional): Filter by event name
- `is_complete` (bool, optional): Filter by completion status
- `is_cross_file` (bool, optional): Filter by cross-file status

**Returns:**
- pd.DataFrame: Filtered DataFrame

**Example:**
```python
# Complete login events only
complete_logins = la.filter_dataframe(
    df,
    event_name='login',
    is_complete=True
)
```

### get_cross_file_events(df)

Get only cross-file events (events spanning multiple files).

**Parameters:**
- `df` (pd.DataFrame): Input DataFrame

**Returns:**
- pd.DataFrame: Cross-file events only

**Example:**
```python
cross_file = la.get_cross_file_events(df)
print(f"Cross-file events: {len(cross_file)}")
```

### get_incomplete_events(df)

Get only incomplete events (orphaned start markers).

**Parameters:**
- `df` (pd.DataFrame): Input DataFrame

**Returns:**
- pd.DataFrame: Incomplete events only

**Example:**
```python
incomplete = la.get_incomplete_events(df)
for _, row in incomplete.iterrows():
    print(f"Incomplete {row['event_name']} at {row['start_file_name']}:{row['start_line']}")
```

## Visualization Functions

### plot_timeline(df, ...)

Plot a timeline of events.

**Parameters:**
- `df` (pd.DataFrame): DataFrame from analyze_logs()
- `event_name` (str, optional): Filter by event name
- `figsize` (tuple): Figure size (default: (12, 6))

**Example:**
```python
la.plot_timeline(df, figsize=(14, 6))
```

### plot_durations(df, ...)

Plot duration distributions.

**Parameters:**
- `df` (pd.DataFrame): DataFrame from analyze_logs()
- `event_name` (str, optional): Filter by event name
- `kind` (str): Plot type - 'box', 'hist', 'violin', or 'bar'
- `figsize` (tuple): Figure size (default: (10, 6))

**Example:**
```python
la.plot_durations(df, kind='box')
la.plot_durations(df, kind='hist')
la.plot_durations(df, kind='bar')
```

## DataFrame Columns

The DataFrame returned by analyze_logs() contains these columns:

| Column | Type | Description |
|--------|------|-------------|
| `event_name` | str | Name of the event |
| `start_file_name` | str | Source file name (start) |
| `end_file_name` | str | Source file name (end) |
| `start_time` | datetime | Event start timestamp |
| `end_time` | datetime or NaT | Event end timestamp |
| `duration_ms` | float or NaN | Duration in milliseconds |
| `is_cross_file` | bool | True if event spans files |
| `is_complete` | bool | True if end marker found |
| `occurrence_index` | int | Occurrence number per event |
| `global_index` | int | Global occurrence number |
| `start_line` | int | Line number of start marker |
| `end_line` | int or NaN | Line number of end marker |
| `start_file_path` | str | Full path to start file |
| `end_file_path` | str | Full path to end file |

## Common Patterns

### Basic Exploration

```python
import log_analyzer as la

df, _, _ = la.analyze_logs_from_config('/logs', 'config.yaml')

# View data
df.head()
df.info()
df.describe()

# Summary table
la.summary_statistics(df)
```

### Filtering

```python
# Complete events only
complete = df[df['is_complete']]

# Specific event
login = df[df['event_name'] == 'user_login']

# Multiple conditions
slow_complete = df[
    (df['is_complete']) &
    (df['duration_ms'] > 1000)
]
```

### Grouping and Aggregation

```python
# By event type
by_event = df.groupby('event_name')['duration_ms'].agg(['mean', 'median', 'count'])

# By file
by_file = df.groupby('start_file_name')['duration_ms'].mean()

# Percentiles
percentiles = df['duration_ms'].quantile([0.5, 0.9, 0.95, 0.99])
```

### Time Analysis

```python
# Convert times
df['hour'] = df['start_time'].dt.hour
df['date'] = df['start_time'].dt.date

# Events over time
hourly = df.groupby('hour').size()
daily = df.groupby('date').size()
```

### Export

```python
# CSV
df.to_csv('results.csv', index=False)

# Excel (requires openpyxl)
df.to_excel('results.xlsx', index=False)

# JSON
df.to_json('results.json', orient='records', indent=2)
```

## Complete Example

```python
#!/usr/bin/env python3
import log_analyzer as la

def analyze_performance_logs(log_dir):
    """Analyze application performance logs."""

    # Load config and analyze
    df, stats, info = la.analyze_logs_from_config(
        log_paths=log_dir,
        config_path='perf_config.yaml'
    )

    print(f"Analyzed {info.files_processed} files")
    print(f"Found {len(df)} events")

    # Generate summary
    summary = la.summary_statistics(df)
    print("\nPerformance Summary:")
    print(summary)

    # Find slow operations
    slow = df[df['duration_ms'] > 1000]
    if not slow.empty:
        print(f"\n{len(slow)} slow operations found:")
        for _, row in slow.iterrows():
            print(f"  {row['event_name']}: {row['duration_ms']:.0f}ms "
                  f"at {row['start_file_name']}:{row['start_line']}")

    # Export for further analysis
    df.to_csv('performance_report.csv', index=False)
    print("\nExported to performance_report.csv")

    return df

if __name__ == '__main__':
    analyze_performance_logs('/var/log/app')
```

## See Also

- [README.md](../README.md) - General documentation
- [examples/jupyter_tutorial.ipynb](../examples/jupyter_tutorial.ipynb) - Interactive notebook tutorial
- [examples/python_api_example.py](../examples/python_api_example.py) - Complete script example
