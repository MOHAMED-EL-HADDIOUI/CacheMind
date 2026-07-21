# CI/CD Integration

## GitHub Actions

The included workflow (`.github/workflows/ci.yml`) runs:

1. **Lint**: ruff check + format
2. **Test**: pytest with coverage
3. **Docker**: build + smoke test

## Custom Workflow

```yaml
name: Eval Regression Check

on:
  pull_request:
    paths:
      - 'prompts/**'
      - 'src/**'

jobs:
  eval:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run evaluation
        run: |
          pip install -e .
          evalforge evaluate --model gpt-4 --dataset evals/regression.json --metrics accuracy,f1
      - name: Check regression
        run: |
          python -c "
          from evalforge.src.experiments.regression import RegressionDetector
          # Load baseline and current, compare
          "
```

## Pre-commit Hook

```bash
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: eval-check
        name: EvalForge regression check
        entry: evalforge evaluate --dataset evals/quick.json
        language: system
        pass_filenames: false
```
