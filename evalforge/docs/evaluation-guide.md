# Evaluation Guide

## Basic Evaluation

```python
from evalforge import Evaluator

evaluator = Evaluator()
report = evaluator.evaluate(
    model="gpt-4",
    dataset="qa.json",
    metrics=["accuracy", "f1", "rouge"]
)
```

## Custom Datasets

```python
from evalforge.src.models.schemas import Dataset, DatasetItem

dataset = Dataset(
    name="my_qa",
    items=[
        DatasetItem(id="1", input="What is Python?", expected_output="A programming language"),
        DatasetItem(id="2", input="What is 2+2?", expected_output="4"),
    ]
)
```

## RAG Evaluation

```python
evaluator = Evaluator()
report = evaluator.evaluate(
    model="gpt-4",
    dataset=rag_dataset,
    metrics=["faithfulness", "hallucination_rate", "answer_relevance"]
)
```

## Experiment Tracking

```python
from evalforge.src.experiments.tracker import ExperimentTracker

tracker = ExperimentTracker()
exp = tracker.create_experiment("baseline-v1", config)
tracker.save_report(exp.id, report)
```

## Regression Detection

```python
from evalforge.src.experiments.regression import RegressionDetector

detector = RegressionDetector()
result = detector.detect(baseline_report, current_report)
print(result.summary)  # "PASS: 2 improvements, 0 regressions"
```
