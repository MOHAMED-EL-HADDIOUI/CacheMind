from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from evalforge.src.models.schemas import Dataset, DatasetItem, EvalTaskType


class DatasetManager:
    """Load, save, and manage evaluation datasets."""

    def __init__(self, datasets_dir: str = "datasets"):
        self._dir = Path(datasets_dir)
        self._dir.mkdir(parents=True, exist_ok=True)

    def load(self, path: str) -> Dataset:
        p = Path(path)
        if not p.exists():
            p = self._dir / path
        if not p.exists():
            raise FileNotFoundError(f"Dataset not found: {path}")

        with open(p) as f:
            data = json.load(f)

        items = []
        for item in data.get("items", data if isinstance(data, list) else []):
            items.append(DatasetItem(**item))

        return Dataset(
            name=data.get("name", p.stem),
            task_type=EvalTaskType(data.get("task_type", "qa")),
            items=items,
            metadata=data.get("metadata", {}),
        )

    def save(self, dataset: Dataset, path: str) -> None:
        p = Path(path)
        data = {
            "name": dataset.name,
            "task_type": dataset.task_type.value,
            "items": [item.model_dump() for item in dataset.items],
            "metadata": dataset.metadata,
        }
        with open(p, "w") as f:
            json.dump(data, f, indent=2)

    def list_datasets(self) -> list[str]:
        return [f.name for f in self._dir.glob("*.json")]

    def create_dataset(
        self,
        name: str,
        items: list[dict[str, str]],
        task_type: str = "qa",
    ) -> Dataset:
        ds_items = [DatasetItem(**item) for item in items]
        return Dataset(
            name=name,
            task_type=EvalTaskType(task_type),
            items=ds_items,
        )
