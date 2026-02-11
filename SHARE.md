# Sharing Your Log Analyzer Tool

Your package is built and ready to share! Here's how:

## 📦 Built Files

Located in [`dist/`](dist/):
- `log_analyzer-0.1.0-py3-none-any.whl` (23 KB) - Wheel file
- `log_analyzer-0.1.0.tar.gz` (30 KB) - Source distribution

## 🚀 Quick Sharing Options

### 1. **Email/File Sharing** (Easiest)

Share the `.whl` file directly:
```bash
# Recipient installs with:
pip install log_analyzer-0.1.0-py3-none-any.whl
```

### 2. **GitHub Release** (Recommended for Open Source)

```bash
# Initialize git if needed
git init
git add .
git commit -m "Initial release: Log Analyzer v0.1.0"

# Create GitHub repo and link
git remote add origin https://github.com/yourusername/log-analyzer.git
git push -u origin main

# Tag release
git tag v0.1.0
git push origin v0.1.0
```

Then create a release on GitHub with the built files attached.

Users install with:
```bash
pip install git+https://github.com/yourusername/log-analyzer.git
```

### 3. **PyPI** (For Public Distribution)

```bash
# One-time setup: Create PyPI account and API token
# See https://pypi.org/account/register/

# Upload to TestPyPI first (recommended)
python3 -m twine upload --repository testpypi dist/*

# Test from TestPyPI
pip install --index-url https://test.pypi.org/simple/ log-analyzer

# Upload to production PyPI
python3 -m twine upload dist/*
```

Users install with:
```bash
pip install log-analyzer
```

### 4. **Internal Company Server**

Upload `dist/` files to your internal PyPI server or file share.

```bash
# Users install from internal server
pip install --index-url https://pypi.company.com/simple/ log-analyzer

# Or directly from file
pip install //server/share/log_analyzer-0.1.0-py3-none-any.whl
```

## 📋 Pre-Release Checklist

Before sharing, update in [`pyproject.toml`](pyproject.toml):
- [ ] `version` - Current version (0.1.0)
- [ ] `authors` - Your name and email
- [ ] `project.urls` - Your GitHub/repository URLs

Update documentation:
- [ ] [`README.md`](README.md) - Main documentation
- [ ] [`QUICKSTART.md`](QUICKSTART.md) - Quick start guide
- [ ] [`LICENSE`](LICENSE) - License file

## 🧪 Test Before Sharing

```bash
# Test in clean environment
python3 -m venv test_env
source test_env/bin/activate
pip install dist/log_analyzer-0.1.0-py3-none-any.whl

# Test basic functionality
log-analyzer --help
log-analyzer generate-config test.yaml

# Test on example logs
log-analyzer analyze examples/sample_logs --config examples/example_config.yaml

deactivate
rm -rf test_env
```

## 📝 What to Tell Users

Share these instructions:

```
# Installation
pip install log-analyzer-0.1.0-py3-none-any.whl

# Quick start
log-analyzer generate-config my-config.yaml
# Edit my-config.yaml with your event patterns
log-analyzer analyze /path/to/logs --config my-config.yaml

# Full documentation
# See README.md or https://github.com/yourusername/log-analyzer
```

## 🔐 For Private/Internal Sharing

### Option A: Private PyPI Server
```bash
# Use devpi, pypiserver, or Nexus
pip install -i https://pypi.company.com/simple/ log-analyzer
```

### Option B: Direct Install
```bash
# From shared folder
pip install //fileserver/share/log_analyzer-0.1.0-py3-none-any.whl
```

### Option C: requirements.txt
Add to your project's requirements.txt:
```
# //fileserver/share/log_analyzer-0.1.0-py3-none-any.whl
log-analyzer @ file://localhost/path/to/log_analyzer-0.1.0-py3-none-any.whl
```

## 📊 Build Stats

- Version: 0.1.0
- Python: 3.9+
- Dependencies: pandas, click, python-dateutil, PyYAML
- Tests: 57 passing (54% coverage)
- Package size: ~23 KB (wheel)

## 🆘 Need Help?

- Full release guide: See [`RELEASE.md`](RELEASE.md)
- Quick start: See [`QUICKSTART.md`](QUICKSTART.md)
- Build script: Run `./build.sh`

## 📌 Next Steps

1. Update author info in [`pyproject.toml`](pyproject.toml)
2. Customize URLs in [`pyproject.toml`](pyproject.toml)
3. Test installation in clean environment
4. Choose sharing method above
5. Share with users!
