# CacheMind PyPI Release Guide

## Prerequisites

```bash
pip install build twine
```

## Build

```bash
cd cachemind
python -m build
```

This creates:
- `dist/cachemind-2.0.0.tar.gz` (source distribution)
- `dist/cachemind-2.0.0-py3-none-any.whl` (wheel)

## Validate

```bash
twine check dist/*
```

Expected output:
```
PASSED
```

## Publish to PyPI

```bash
# Set up PyPI token
export TWINE_USERNAME=__token__
export TWINE_PASSWORD=pypi-your-api-token-here

# Upload
twine upload dist/*
```

## Test Installation

```bash
# Create fresh environment
python -m venv test-env
source test-env/bin/activate  # or test-env\Scripts\activate on Windows

# Install from PyPI
pip install cachemind

# Verify
python -c "from app.main import app; print('CacheMind installed successfully')"
```

## Troubleshooting

### "Package already exists"
- Version already published. Bump version in `pyproject.toml`.

### "Invalid distribution"
- Run `twine check dist/*` and fix any warnings.

### "Authentication failed"
- Verify PyPI token is valid and has write permissions.

### "Module not found after install"
- Ensure `pyproject.toml` has correct `[tool.setuptools.packages.find]`.

## Version Management

1. Update version in `pyproject.toml`
2. Update `CHANGELOG.md`
3. Create git tag: `git tag v2.0.0`
4. Push tag: `git push origin v2.0.0`
5. Create GitHub release
6. Publish to PyPI
