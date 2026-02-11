# How to Run the Jupyter Notebooks

## Quick Start (3 Steps)

### Step 1: Install the Package

From the project directory:

```bash
# Option A: Install in editable mode (recommended for development)
pip install -e .

# Option B: Install with Jupyter support
pip install -e ".[jupyter]"

# Option C: Just install required packages
pip install pandas click python-dateutil PyYAML jupyter matplotlib
```

### Step 2: Start Jupyter

```bash
# From the project directory
jupyter notebook

# Or if installed separately
python -m jupyter notebook
```

### Step 3: Open and Run

1. Navigate to `examples/`
2. Open `working_example.ipynb`
3. Run cells sequentially (Cell → Run All)

## Common Issues and Fixes

### Issue: "Module 'log_analyzer' not found"

**Solution:** The package isn't installed. Run:
```bash
cd /Users/li/Documents/claude-playground/log-analyzer
pip install -e .
```

### Issue: "No module named 'jupyter'"

**Solution:** Install Jupyter:
```bash
pip install jupyter
```

### Issue: "No module named 'matplotlib'"

**Solution:** Install matplotlib (optional, for visualization):
```bash
pip install matplotlib
```

## Full Setup Script

Here's a complete setup script:

```bash
#!/bin/bash
# Navigate to project directory
cd /Users/li/Documents/claude-playground/log-analyzer

# Install the package
echo "Installing log analyzer..."
pip install -e ".[jupyter]"

# Verify installation
echo "Verifying installation..."
python -c "import log_analyzer; print(f'✓ Log Analyzer {log_analyzer.__version__} installed')"

# Start Jupyter
echo "Starting Jupyter notebook..."
jupyter notebook
```

Save this as `run_jupyter.sh` and run:
```bash
chmod +x run_jupyter.sh
./run_jupyter.sh
```

## Notebook Files Available

| Notebook | Description | Complexity |
|----------|-------------|------------|
| [`working_example.ipynb`](examples/working_example.ipynb) | **Start here** - Simple working example | ⭐ Simple |
| [`quickstart.ipynb`](examples/quickstart.ipynb) | Quick reference guide | ⭐⭐ Medium |
| [`jupyter_tutorial.ipynb`](examples/jupyter_tutorial.ipynb) | Comprehensive tutorial | ⭐⭐⭐ Complex |

## Running in Different Environments

### VS Code with Jupyter

1. Install the Python extension in VS Code
2. Install the package: `pip install -e .`
3. Open `.ipynb` file in VS Code
4. Click "Run All" in the notebook toolbar

### Google Colab

```python
# First cell - install the package
!pip install log-analyzer

# Second cell - if running from local files
# (You'll need to upload your log files first)

# Third cell - import and use
import log_analyzer as la
```

### JupyterLab

```bash
# Install JupyterLab
pip install jupyterlab

# Start JupyterLab
jupyter lab

# Then open the notebook
```

## Quick Test

Before running notebooks, test the installation:

```python
# Run this in a Python REPL or notebook cell
import sys
sys.path.insert(0, '.')

import log_analyzer as la
print(f"✓ Log Analyzer {la.__version__} ready!")

# Quick test
df = la.analyze_logs(
    log_paths='examples/sample_logs',
    start_patterns={'batch': r'=== BATCH START ==='},
    end_patterns={'batch': r'=== BATCH END ==='}
)
print(f"✓ Analysis works! Found {len(df)} events")
```

## If You Still Have Issues

1. **Check Python version**: Must be 3.9+
   ```bash
   python --version
   ```

2. **Check installation**:
   ```bash
   pip list | grep log-analyzer
   ```

3. **Check current directory**:
   ```bash
   pwd
   # Should be: /Users/li/Documents/claude-playground/log-analyzer
   ```

4. **Reinstall**:
   ```bash
   pip uninstall log-analyzer -y
   pip install -e .
   ```

## Need Help?

- See [README.md](README.md) for general documentation
- See [docs/PYTHON_API.md](docs/PYTHON_API.md) for API reference
- See [QUICKSTART.md](QUICKSTART.md) for quick start guide
