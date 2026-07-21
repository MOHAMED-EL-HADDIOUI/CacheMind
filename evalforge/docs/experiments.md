# Experiments

## Creating Experiments

```python
from evalforge.src.experiments.tracker import ExperimentTracker
from evalforge.src.models.schemas import ExperimentConfig

tracker = ExperimentTracker()
config = ExperimentConfig(
    model="gpt-4o",
    temperature=0.3,
    metrics=["accuracy", "f1"],
    system_prompt="You are a helpful assistant."
)
exp = tracker.create_experiment("prompt-v2-test", config)
```

## Storing Results

```python
tracker.save_report(exp.id, report)
```

## Comparing Experiments

```python
comparison = tracker.compare(exp1_id, exp2_id)
print(comparison["delta"]["accuracy"])  # 0.05
```

## Experiment Metadata

Each experiment stores:
- ID (auto-generated)
- Name
- Config (model, temperature, metrics, system_prompt)
- Results (accuracy, latency, cost, per-item results)
- Timestamp
- Tags
