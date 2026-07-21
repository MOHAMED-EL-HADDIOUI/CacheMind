# Contributing to CacheMind

Thanks for your interest in contributing!

## Development Setup

```bash
git clone https://github.com/yourname/cachemind.git
cd cachemind/cachemind
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install pytest pytest-asyncio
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

## PR Guidelines

1. One logical change per PR
2. Include tests for new features
3. Update documentation if needed
4. Keep commits focused and well-described

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
