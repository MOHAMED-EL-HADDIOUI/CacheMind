from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from evalforge.src.models.schemas import Experiment, ExperimentConfig, EvalReport


class ExperimentTracker:
    """Track and manage evaluation experiments."""

    def __init__(self, storage_dir: str = "experiments"):
        self._dir = Path(storage_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._index = self._load_index()

    def _index_path(self) -> Path:
        return self._dir / "index.json"

    def _load_index(self) -> dict[str, Any]:
        p = self._index_path()
        if p.exists():
            with open(p) as f:
                return json.load(f)
        return {"experiments": []}

    def _save_index(self) -> None:
        with open(self._index_path(), "w") as f:
            json.dump(self._index, f, indent=2, default=str)

    def create_experiment(self, name: str, config: ExperimentConfig) -> Experiment:
        exp_id = str(uuid.uuid4())[:8]
        exp = Experiment(id=exp_id, name=name, config=config)
        self._index["experiments"].append(
            {"id": exp_id, "name": name, "config": config.model_dump(), "created_at": str(exp.created_at)}
        )
        self._save_index()
        self._save_experiment(exp)
        return exp

    def _save_experiment(self, exp: Experiment) -> None:
        exp_dir = self._dir / exp.id
        exp_dir.mkdir(parents=True, exist_ok=True)
        with open(exp_dir / "experiment.json", "w") as f:
            json.dump(exp.model_dump(), f, indent=2, default=str)

    def get_experiment(self, exp_id: str) -> Experiment | None:
        exp_dir = self._dir / exp_id
        p = exp_dir / "experiment.json"
        if p.exists():
            with open(p) as f:
                data = json.load(f)
            return Experiment(**data)
        return None

    def save_report(self, exp_id: str, report: EvalReport) -> None:
        exp = self.get_experiment(exp_id)
        if exp:
            exp.report = report
            self._save_experiment(exp)

    def list_experiments(self) -> list[dict[str, Any]]:
        return self._index.get("experiments", [])

    def compare(self, exp_id_a: str, exp_id_b: str) -> dict[str, Any]:
        a = self.get_experiment(exp_id_a)
        b = self.get_experiment(exp_id_b)
        if not a or not b or not a.report or not b.report:
            return {"error": "Experiments not found or missing reports"}

        comparison: dict[str, Any] = {
            "baseline": {"id": exp_id_a, "model": a.report.model, "accuracy": a.report.accuracy},
            "current": {"id": exp_id_b, "model": b.report.model, "accuracy": b.report.accuracy},
            "delta": {"accuracy": b.report.accuracy - a.report.accuracy},
            "metrics": {},
        }

        for metric in a.report.metric_scores:
            val_a = a.report.metric_scores.get(metric, 0.0)
            val_b = b.report.metric_scores.get(metric, 0.0)
            comparison["metrics"][metric] = {
                "baseline": val_a,
                "current": val_b,
                "delta": val_b - val_a,
            }

        return comparison
