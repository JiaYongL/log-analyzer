# Jupyter Notebook Integration - Complete

The log analyzer now has full Python API support for Jupyter notebooks and programmatic use.

## ✅ What's New

### Python API Module

Created [`log_analyzer/api.py`](log_analyzer/api.py) with high-level functions:

| Function | Purpose |
|----------|---------|
| `analyze_logs_from_config()` | Analyze logs using YAML/JSON config |
| `analyze_logs()` | Quick analysis with inline patterns |
| `summary_statistics()` | Generate summary table |
| `plot_timeline()` | Visualize event timeline |
| `plot_durations()` | Plot duration distributions |

### Files Created

- [`log_analyzer/api.py`](log_analyzer/api.py) - Main API module
- [`examples/jupyter_tutorial.ipynb`](examples/jupyter_tutorial.ipynb) - Complete tutorial
- [`examples/quickstart.ipynb`](examples/quickstart.ipynb) - Quick start notebook
- [`examples/python_api_example.py`](examples/python_api_example.py) - Script example
- [`docs/PYTHON_API.md`](docs/PYTHON_API.md) - Full API reference

## 🚀 Quick Start in Jupyter

### Installation

```bash
pip install log-analyzer[jupyter]
```

### Basic Usage

```python
import log_analyzer as la

# Method 1: With config file
df, stats, info = la.analyze_logs_from_config(
    log_paths='/path/to/logs',
    config_path='config.yaml'
)

# Method 2: Quick analysis
df = la.analyze_logs(
    log_paths='/path/to/logs',
    start_patterns={'login': r'\[START: LOGIN\]'},
    end_patterns={'login': r'\[END: LOGIN\]'}
)

# Explore data
df.head()
la.summary_statistics(df)
df.groupby('event_name')['duration_ms'].mean()
```

## 📊 DataFrame Features

The returned DataFrame has 14 columns:

| Column | Description |
|--------|-------------|
| `event_name` | Event type |
| `start_file_name` | Source file (start) |
| `end_file_name` | Source file (end) |
| `start_time` | Start timestamp |
| `end_time` | End timestamp |
| `duration_ms` | Duration in milliseconds |
| `is_cross_file` | Spans multiple files |
| `is_complete` | Has end marker |
| `occurrence_index` | Nth occurrence (per event) |
| `global_index` | Global occurrence number |
| `start_line` | Line number (start) |
| `end_line` | Line number (end) |
| `start_file_path` | Full path (start) |
| `end_file_path` | Full path (end) |

## 🎯 Common Use Cases

### 1. Quick Summary
```python
df, stats, _ = la.analyze_logs_from_config('logs', 'config.yaml')
la.summary_statistics(df)
```

### 2. Find Slow Events
```python
slow = df[df['duration_ms'] > 1000].nlargest(10, 'duration_ms')
```

### 3. Filter by Event
```python
logins = df[df['event_name'] == 'user_login']
queries = df[df['event_name'] == 'database_query']
```

### 4. Time Series Analysis
```python
df['hour'] = df['start_time'].dt.hour
events_by_hour = df.groupby('hour').size()
```

### 5. Export Results
```python
df.to_csv('results.csv', index=False)
df.to_excel('results.xlsx', index=False)  # needs openpyxl
```

## 📈 Visualization

```python
# Timeline plot
la.plot_timeline(df, figsize=(14, 6))

# Box plots
la.plot_durations(df, kind='box')

# Histogram
la.plot_durations(df, kind='hist')

# Bar chart
la.plot_durations(df, kind='bar')
```

## 📚 Documentation

- [docs/PYTHON_API.md](docs/PYTHON_API.md) - Complete API reference
- [README.md](README.md) - Updated with Jupyter section
- [examples/jupyter_tutorial.ipynb](examples/jupyter_tutorial.ipynb) - Full tutorial
- [examples/quickstart.ipynb](examples/quickstart.ipynb) - Quick examples

## ✅ Verified

- All 57 tests passing
- API tested with sample logs
- Documentation complete

## 🎉 Ready to Use

```python
import log_analyzer as la

df, _, _ = la.analyze_logs_from_config('/logs', 'config.yaml')
df  # <- Your timing data as pandas DataFrame
```
