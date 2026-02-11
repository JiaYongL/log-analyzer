"""
Example: Using the Log Analyzer Python API

This script demonstrates how to use the log analyzer as a Python library
for programmatic analysis and automation.
"""

import log_analyzer as la

# Example 1: Using a configuration file
print("=== Example 1: Analysis with config file ===")
df, stats, parsing_info = la.analyze_logs_from_config(
    log_paths='examples/sample_logs',
    config_path='examples/example_config.yaml',
    show_progress=True
)

print(f"\nTotal events found: {len(df)}")
print(f"Files processed: {parsing_info.files_processed}")
print(f"Complete events: {stats['complete_events']}")
print(f"Incomplete events: {stats['incomplete_events']}")

# Example 2: Quick analysis without config file
print("\n=== Example 2: Quick analysis without config ===")
df2 = la.analyze_logs(
    log_paths='examples/sample_logs',
    start_patterns={
        'login': r'\[START: LOGIN\]',
        'query': r'=== QUERY START ===',
    },
    end_patterns={
        'login': r'\[END: LOGIN\]',
        'query': r'=== QUERY END ===',
    }
)

print(f"\nEvents found: {len(df2)}")
print(f"\nEvent types: {df2['event_name'].unique().tolist()}")

# Example 3: Data exploration
print("\n=== Example 3: Data exploration ===")

# Summary statistics table
print("\nSummary Statistics:")
print(la.summary_statistics(df2))

# Group by event type
print("\nAverage duration by event:")
print(df2[df2['is_complete']].groupby('event_name')['duration_ms'].mean())

# Example 4: Filtering
print("\n=== Example 4: Filtering ===")

# Get cross-file events
cross_file = la.get_cross_file_events(df2)
print(f"\nCross-file events: {len(cross_file)}")

# Get incomplete events
incomplete = la.get_incomplete_events(df2)
print(f"Incomplete events: {len(incomplete)}")

# Filter by specific event
login_events = df2[df2['event_name'] == 'login']
print(f"\nLogin events: {len(login_events)}")

# Example 5: Export results
print("\n=== Example 5: Export ===")

# Export to CSV
df2.to_csv('timing_results.csv', index=False)
print("Exported to timing_results.csv")

# You can also export to Excel (requires openpyxl)
# df2.to_excel('timing_results.xlsx', index=False)

# Example 6: Custom analysis
print("\n=== Example 6: Custom analysis ===")

# Find slowest events
slowest = df2[df2['is_complete']].nlargest(3, 'duration_ms')
print("\nSlowest 3 events:")
for _, row in slowest.iterrows():
    print(f"  {row['event_name']}: {row['duration_ms']:.2f}ms")

# Calculate percentiles
percentiles = df2[df2['is_complete']]['duration_ms'].quantile([0.5, 0.9, 0.95, 0.99])
print("\nDuration percentiles:")
print(f"  Median (p50): {percentiles[0.50]:.2f}ms")
print(f"  P90: {percentiles[0.90]:.2f}ms")
print(f"  P95: {percentiles[0.95]:.2f}ms")
print(f"  P99: {percentiles[0.99]:.2f}ms")

print("\n=== Examples complete ===")
