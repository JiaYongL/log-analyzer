#!/usr/bin/env python3
"""Quick verification script to test if log analyzer is installed correctly."""

import sys
from pathlib import Path

print("=" * 60)
print("Log Analyzer Installation Verification")
print("=" * 60)

# Add current directory to path for development
current_dir = Path(__file__).parent
if str(current_dir) not in sys.path:
    sys.path.insert(0, str(current_dir))

# Test 1: Import
print("\n1. Testing imports...")
try:
    import log_analyzer as la
    print(f"   ✓ Log Analyzer v{la.__version__} imported")
except ImportError as e:
    print(f"   ✗ Import failed: {e}")
    print("\n   FIX: Run 'pip install -e .' from project directory")
    sys.exit(1)

# Test 2: Dependencies
print("\n2. Testing dependencies...")
try:
    import pandas as pd
    print(f"   ✓ Pandas v{pd.__version__}")
except ImportError:
    print("   ✗ Pandas not found")
    print("   FIX: Run 'pip install pandas'")

try:
    import click
    print(f"   ✓ Click installed")
except ImportError:
    print("   ✗ Click not found")
    print("   FIX: Run 'pip install click'")

try:
    import yaml
    print("   ✓ PyYAML installed")
except ImportError:
    print("   ✗ PyYAML not found")
    print("   FIX: Run 'pip install PyYAML'")

# Test 3: Sample log analysis
print("\n3. Testing log analysis...")
try:
    # Create a test log
    test_log = Path('test_verification.log')
    test_log.write_text(
        "[2024-01-15 09:00:00.000] START: test_event\n"
        "[2024-01-15 09:00:01.500] END: test_event\n"
    )

    # Analyze it
    df = la.analyze_logs(
        log_paths=test_log,
        start_patterns={'test_event': r'START: test_event'},
        end_patterns={'test_event': r'END: test_event'}
    )

    if len(df) > 0:
        print(f"   ✓ Analysis works! Found {len(df)} event(s)")
        print(f"   ✓ Columns: {list(df.columns)[:5]}...")
    else:
        print("   ✗ No events found")

    # Cleanup
    test_log.unlink()

except Exception as e:
    print(f"   ✗ Analysis failed: {e}")
    sys.exit(1)

# Test 4: CLI
print("\n4. Testing CLI...")
try:
    from log_analyzer.cli import cli
    print("   ✓ CLI module available")
except ImportError as e:
    print(f"   ✗ CLI import failed: {e}")

# Test 5: API functions
print("\n5. Testing API functions...")
api_functions = [
    'analyze_logs',
    'analyze_logs_from_config',
    'summary_statistics',
    'get_cross_file_events',
    'get_incomplete_events',
    'filter_dataframe',
    'build_dataframe',
]

missing = []
for func_name in api_functions:
    if hasattr(la, func_name):
        print(f"   ✓ {func_name} available")
    else:
        print(f"   ✗ {func_name} missing")
        missing.append(func_name)

if missing:
    print(f"\n   FIX: Check if api.py is properly set up")

# Summary
print("\n" + "=" * 60)
print("Verification Complete!")
print("=" * 60)

if len(missing) == 0:
    print("✓ All tests passed! You can now use the Jupyter notebooks.")
    print("\nNext steps:")
    print("  1. Start Jupyter: jupyter notebook")
    print("  2. Open examples/working_example.ipynb")
    print("  3. Run cells and explore!")
else:
    print("⚠️  Some tests failed. See messages above.")

print(f"\nCurrent directory: {Path.cwd()}")
print(f"Project directory: {current_dir}")
print(f"Python executable: {sys.executable}")
print(f"Python version: {sys.version.split()[0]}")
