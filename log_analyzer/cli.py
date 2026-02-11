"""Command-line interface for log analyzer."""

import json
import sys
from pathlib import Path
from typing import Optional

import click
from pandas import DataFrame

from .analyzer import (
    build_dataframe,
    compare_files,
    filter_dataframe,
    generate_statistics,
    get_incomplete_events,
)
from .config import ConfigError, generate_default_config, load_config, validate_config
from .models import FileOrderingStrategy
from .parser import parse_log_files_with_state
from .scanner import collect_log_files


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """Log Analyzer - Extract timing data from log files."""
    pass


@cli.command()
@click.argument("path", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--config", "-c",
    type=click.Path(exists=True, path_type=Path),
    required=True,
    help="Path to configuration file (YAML or JSON)",
)
@click.option(
    "--recursive", "-r",
    is_flag=True,
    default=True,
    help="Scan directories recursively (default: True)",
)
@click.option(
    "--no-recursive",
    is_flag=True,
    help="Disable recursive directory scanning",
)
@click.option(
    "--cross-file", "-x",
    is_flag=True,
    default=None,
    help="Enable cross-file event matching",
)
@click.option(
    "--no-cross-file",
    is_flag=True,
    help="Disable cross-file event matching",
)
@click.option(
    "--file-ordering",
    type=click.Choice(["first_timestamp", "modification_time", "filename", "custom"], case_sensitive=False),
    help="File ordering strategy",
)
@click.option(
    "--staleness-timeout",
    type=int,
    help="Timeout for unmatched events in seconds",
)
@click.option(
    "--max-pending",
    type=int,
    help="Maximum pending events before flush",
)
@click.option(
    "--output", "-o",
    type=click.Path(path_type=Path),
    help="Output file path",
)
@click.option(
    "--format", "-f",
    type=click.Choice(["table", "csv", "json"], case_sensitive=False),
    default="table",
    help="Output format (default: table)",
)
@click.option(
    "--filter",
    "event_filter",
    type=str,
    help="Filter by event name",
)
@click.option(
    "--by-file",
    is_flag=True,
    help="Include per-file statistics",
)
@click.option(
    "--show-incomplete",
    is_flag=True,
    help="Show incomplete/orphaned events",
)
@click.option(
    "--verbose", "-v",
    is_flag=True,
    help="Verbose output with warnings",
)
def analyze(
    path: Path,
    config: Path,
    recursive: bool,
    no_recursive: bool,
    cross_file: Optional[bool],
    no_cross_file: bool,
    file_ordering: Optional[str],
    staleness_timeout: Optional[int],
    max_pending: Optional[int],
    output: Optional[Path],
    format: str,
    event_filter: Optional[str],
    by_file: bool,
    show_incomplete: bool,
    verbose: bool,
):
    """Analyze log files and extract timing data.

    PATH can be a file or directory to analyze.
    """
    try:
        # Load configuration
        click.echo(f"Loading configuration from {config}...")
        cfg = load_config(config)

        # Override config with CLI options
        if no_recursive:
            cfg.global_settings.recursive = False

        if cross_file is not None:
            cfg.global_settings.cross_file_matching.enabled = cross_file
        elif no_cross_file:
            cfg.global_settings.cross_file_matching.enabled = False

        if file_ordering:
            cfg.global_settings.cross_file_matching.file_ordering_strategy = FileOrderingStrategy(file_ordering)

        if staleness_timeout is not None:
            cfg.global_settings.cross_file_matching.staleness_timeout_seconds = staleness_timeout

        if max_pending is not None:
            cfg.global_settings.cross_file_matching.max_pending_events = max_pending

        # Validate config
        warnings = validate_config(cfg)
        if warnings and verbose:
            click.echo("Configuration warnings:", err=True)
            for warning in warnings:
                click.echo(f"  - {warning}", err=True)

        # Collect files
        click.echo(f"Scanning {path} for log files...")
        files_metadata = collect_log_files([path], cfg)
        click.echo(f"Found {len(files_metadata)} log file(s)")

        if not files_metadata:
            click.echo("No log files found. Exiting.", err=True)
            sys.exit(1)

        # Parse files with progress
        click.echo("Parsing log files...")

        def progress_callback(current: int, total: int, filename: str):
            click.echo(f"  [{current}/{total}] Processing {filename}...", err=True)

        events, parsing_stats = parse_log_files_with_state(
            files_metadata,
            cfg,
            progress_callback if verbose else None,
        )

        # Show parsing stats
        click.echo(f"\nParsing complete:")
        click.echo(f"  Files processed: {parsing_stats.files_processed}")
        click.echo(f"  Total lines: {parsing_stats.total_lines}")
        click.echo(f"  Markers found: {parsing_stats.markers_found}")
        click.echo(f"  Events completed: {parsing_stats.events_completed}")
        click.echo(f"  Events incomplete: {parsing_stats.events_incomplete}")
        click.echo(f"  Cross-file events: {parsing_stats.cross_file_events}")

        if parsing_stats.files_with_errors > 0:
            click.echo(f"  Files with errors: {parsing_stats.files_with_errors}", err=True)

        # Build DataFrame
        df = build_dataframe(events)

        if df.empty:
            click.echo("\nNo events found in logs. Exiting.")
            sys.exit(0)

        # Filter if requested
        if event_filter:
            df = filter_dataframe(df, event_name=event_filter)
            click.echo(f"\nFiltered to event: {event_filter} ({len(df)} events)")

        # Show incomplete events if requested
        if show_incomplete:
            incomplete = get_incomplete_events(df)
            if not incomplete.empty:
                click.echo(f"\nIncomplete events: {len(incomplete)}")
                if verbose:
                    for _, row in incomplete.iterrows():
                        click.echo(
                            f"  - {row['event_name']} started in {row['start_file_name']}:"
                            f"{row['start_line']} (no end marker found)"
                        )

        # Generate statistics
        stats = generate_statistics(df, by_file=by_file)

        # Output results
        if output:
            # Write to file
            output_path = Path(output)

            if format == "csv":
                df.to_csv(output_path, index=False)
                click.echo(f"\nResults written to {output_path}")
            elif format == "json":
                _write_json_output(output_path, df, stats)
                click.echo(f"\nResults written to {output_path}")
            else:  # table
                _write_table_output(output_path, df, stats, by_file)
                click.echo(f"\nResults written to {output_path}")
        else:
            # Write to stdout
            if format == "csv":
                click.echo(df.to_csv(index=False))
            elif format == "json":
                _write_json_output(None, df, stats, to_stdout=True)
            else:  # table
                _write_table_output(None, df, stats, by_file, to_stdout=True)

        # Show comparison if cross-file enabled
        if cfg.global_settings.cross_file_matching.enabled and not df.empty:
            comparison = compare_files(df)
            if comparison["transition_matrix"] and verbose:
                click.echo("\nFile transition matrix:")
                for start_file, end_files in comparison["transition_matrix"].items():
                    click.echo(f"  {start_file} ->")
                    for end_file, count in end_files.items():
                        click.echo(f"    {end_file}: {count}")

    except ConfigError as e:
        click.echo(f"Configuration error: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


@cli.command("generate-config")
@click.argument("output", type=click.Path(path_type=Path))
def generate_config(output: Path):
    """Generate a default configuration file.

    OUTPUT is the path where the config file will be written.
    """
    try:
        generate_default_config(output)
        click.echo(f"Default configuration written to {output}")
        click.echo("\nEdit this file to define your event patterns and settings.")
    except Exception as e:
        click.echo(f"Error generating config: {e}", err=True)
        sys.exit(1)


@cli.command("validate-config")
@click.argument("config", type=click.Path(exists=True, path_type=Path))
def validate_config_cmd(config: Path):
    """Validate a configuration file.

    CONFIG is the path to the configuration file.
    """
    try:
        cfg = load_config(config)
        warnings = validate_config(cfg)

        click.echo(f"Configuration file is valid: {config}")

        if warnings:
            click.echo("\nWarnings:")
            for warning in warnings:
                click.echo(f"  - {warning}")
        else:
            click.echo("\nNo warnings.")

        click.echo(f"\nFeatures defined: {len(cfg.features)}")
        for feature in cfg.features:
            click.echo(f"  - {feature.name}: {feature.description or 'No description'}")

    except ConfigError as e:
        click.echo(f"Configuration error: {e}", err=True)
        sys.exit(1)


def _write_table_output(
    output_path: Optional[Path],
    df: DataFrame,
    stats: dict,
    by_file: bool,
    to_stdout: bool = False,
):
    """Write table format output."""
    lines = []

    # Statistics summary
    lines.append("=" * 80)
    lines.append("TIMING STATISTICS")
    lines.append("=" * 80)
    lines.append(f"Total events: {stats['total_events']}")
    lines.append(f"Complete events: {stats['complete_events']}")
    lines.append(f"Incomplete events: {stats['incomplete_events']}")
    lines.append(f"Cross-file events: {stats['cross_file_events']}")
    lines.append("")

    # Per-event statistics
    lines.append("-" * 80)
    lines.append("PER-EVENT STATISTICS")
    lines.append("-" * 80)

    for event_name, event_stats in stats["by_event_type"].items():
        lines.append(f"\n{event_name}:")
        lines.append(f"  Count: {event_stats['count']}")
        lines.append(f"  Complete: {event_stats['complete_count']}")
        lines.append(f"  Incomplete: {event_stats['incomplete_count']}")
        lines.append(f"  Cross-file: {event_stats['cross_file_count']}")

        if event_stats["complete_count"] > 0:
            lines.append(f"  Mean duration: {event_stats['mean_duration_ms']:.2f} ms")
            lines.append(f"  Median duration: {event_stats['median_duration_ms']:.2f} ms")
            lines.append(f"  Min duration: {event_stats['min_duration_ms']:.2f} ms")
            lines.append(f"  Max duration: {event_stats['max_duration_ms']:.2f} ms")
            lines.append(f"  P90 duration: {event_stats['p90_duration_ms']:.2f} ms")
            lines.append(f"  P95 duration: {event_stats['p95_duration_ms']:.2f} ms")
            lines.append(f"  P99 duration: {event_stats['p99_duration_ms']:.2f} ms")

    # Per-file statistics if requested
    if by_file and "by_file" in stats:
        lines.append("\n" + "-" * 80)
        lines.append("PER-FILE STATISTICS")
        lines.append("-" * 80)

        for file_name, file_stats in stats["by_file"].items():
            lines.append(f"\n{file_name}:")
            lines.append(f"  Total events: {file_stats['total_events']}")
            lines.append(f"  Complete: {file_stats['complete_events']}")
            lines.append(f"  Incomplete: {file_stats['incomplete_events']}")
            lines.append(f"  Cross-file: {file_stats['cross_file_events']}")

            if file_stats["complete_events"] > 0:
                lines.append(f"  Mean duration: {file_stats['mean_duration_ms']:.2f} ms")

    # Events table (first 20)
    lines.append("\n" + "-" * 80)
    lines.append("EVENTS (showing first 20)")
    lines.append("-" * 80)

    for _, row in df.head(20).iterrows():
        cross_file_marker = " [CROSS-FILE]" if row["is_cross_file"] else ""
        complete_marker = "" if row["is_complete"] else " [INCOMPLETE]"
        duration_str = f"{row['duration_ms']:.2f} ms" if row["is_complete"] else "N/A"

        lines.append(
            f"{row['event_name']}{cross_file_marker}{complete_marker}\n"
            f"  Files: {row['start_file_name']} -> {row['end_file_name']}\n"
            f"  Duration: {duration_str}\n"
            f"  Lines: {row['start_line']} -> {row['end_line']}"
        )

    if len(df) > 20:
        lines.append(f"\n... and {len(df) - 20} more events")

    output = "\n".join(lines)

    if to_stdout:
        click.echo(output)
    else:
        output_path.write_text(output, encoding="utf-8")


def _write_json_output(
    output_path: Optional[Path],
    df: DataFrame,
    stats: dict,
    to_stdout: bool = False,
):
    """Write JSON format output."""
    output = {
        "statistics": stats,
        "events": json.loads(df.to_json(orient="records", date_format="iso")),
    }

    json_str = json.dumps(output, indent=2, default=str)

    if to_stdout:
        click.echo(json_str)
    else:
        output_path.write_text(json_str, encoding="utf-8")


def main():
    """Main entry point for CLI."""
    cli(obj={})


if __name__ == "__main__":
    main()
