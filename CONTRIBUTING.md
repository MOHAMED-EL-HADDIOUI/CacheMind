# Contributing to CacheMind

Thanks for your interest in contributing! Here's how to get started.

## Development Setup

```bash
git clone https://github.com/yourname/cachemind.git
cd cachemind/cachemind

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt
pip install pytest pytest-asyncio

# Start Redis (required for tests)
docker run -d -p 6379:6379 redis:7-alpine
```

## Running Tests

```bash
pytest tests/ -v
```

All 92 tests must pass before submitting a PR.

## Code Style

- Python 3.12+
- Type hints on all public functions
- Docstrings only when the WHY is non-obvious
- No comments that explain WHAT the code does

## PR Guidelines

1. One logical change per PR
2. Include tests for new features
3. Update documentation if needed
4. Keep commits focused and well-described

## Reporting Issues

Open a GitHub issue with:
- What you expected
- What actually happened
- Steps to reproduce
- Python version, OS

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
