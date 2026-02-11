# Release Guide

This guide explains how to release the log analyzer tool to share with others.

## Option 1: Publish to PyPI (Recommended)

### Prerequisites

1. **PyPI Account**: Sign up at https://pypi.org/account/register/

2. **API Token**: Generate an API token at https://pypi.org/manage/account/token/

3. **Configure ~/.pypirc**:
   ```bash
   mkdir -p ~/.config
   cat > ~/.pypirc << 'EOF'
   [pypi]
   username = __token__
   password = <your-pypi-token-here>
   EOF
   ```

### Build the Package

```bash
# Install build tools
pip install build twine

# Clean previous builds
rm -rf dist/ build/

# Build the package
python -m build
```

### Test the Package Locally

```bash
# Create a test virtual environment
python -m venv test_env
source test_env/bin/activate

# Install the package
pip install dist/log_analyzer-0.1.0-py3-none-any.whl

# Test it
log-analyzer generate-config test_config.yaml
log-analyzer validate-config test_config.yaml

# Deactivate
deactivate
rm -rf test_env
```

### Publish to PyPI

```bash
# Upload to TestPyPI first (optional but recommended)
python -m twine upload --repository testpypi dist/*

# Test from TestPyPI
pip install --index-url https://test.pypi.org/simple/ log-analyzer

# Upload to production PyPI
python -m twine upload dist/*
```

### Users can now install with:
```bash
pip install log-analyzer
```

## Option 2: GitHub Release

### Create a GitHub Repository

```bash
# Initialize git (if not already done)
git init

# Create .gitignore
cat > .gitignore << 'EOF'
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg
.pytest_cache/
.coverage
htmlcov/
.tox/
.env
.venv
venv/
ENV/
EOF

# Add files
git add .
git commit -m "Initial commit: Log Analyzer v0.1.0"

# Create repo on GitHub and link
git remote add origin https://github.com/yourusername/log-analyzer.git
git push -u origin main
```

### Create a GitHub Release

1. Go to https://github.com/yourusername/log-analyzer/releases
2. Click "Draft a new release"
3. Tag version: `v0.1.0`
4. Title: `Version 0.1.0`
5. Description: Copy from CHANGELOG or release notes
6. Attach built files from `dist/` directory
7. Publish release

### Users can install from GitHub:
```bash
pip install git+https://github.com/yourusername/log-analyzer.git
```

## Option 3: Direct File Sharing

### Create a distributable package

```bash
# Build the package
python -m build

# The files are in dist/:
# - log_analyzer-0.1.0-py3-none-any.whl
# - log-analyzer-0.1.0.tar.gz

# Share these files via:
# - Email attachment
# - Google Drive / Dropbox
# - Internal file server
```

### Users install with:
```bash
pip install /path/to/log_analyzer-0.1.0-py3-none-any.whl
```

## Option 4: Docker Container

### Create Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY . .

RUN pip install .

ENTRYPOINT ["log-analyzer"]
```

### Build and push

```bash
# Build
docker build -t yourusername/log-analyzer:v0.1.0 .

# Tag and push to Docker Hub
docker tag yourusername/log-analyzer:v0.1.0 yourusername/log-analyzer:latest
docker push yourusername/log-analyzer:v0.1.0
docker push yourusername/log-analyzer:latest
```

### Users run with:
```bash
docker run -v /path/to/logs:/logs yourusername/log-analyzer analyze /logs --config config.yaml
```

## Option 5: Standalone Script

Create a single-file version for easy sharing:

```bash
# Create a standalone script
cat > log-analyzer.py << 'EOF'
#!/usr/bin/env python3
"""
Log Analyzer - Standalone Version
Package all code into a single file
"""
# ... (combine all source files)
EOF

chmod +x log-analyzer.py
```

## Checklist Before Release

- [ ] Update version in `pyproject.toml`
- [ ] Update README.md with installation instructions
- [ ] Update author info in `pyproject.toml`
- [ ] Add LICENSE file
- [ ] Run all tests: `pytest`
- [ ] Build package: `python -m build`
- [ ] Test installation: `pip install dist/*.whl`
- [ ] Test basic functionality
- [ ] Tag the release in git: `git tag v0.1.0`
- [ ] Push tag: `git push origin v0.1.0`

## Post-Release

- [ ] Announce on social media/teams
- [ ] Monitor issues on GitHub
- [ ] Gather user feedback
- [ ] Plan next release
