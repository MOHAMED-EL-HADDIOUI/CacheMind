from __future__ import annotations

import json
import time
from typing import Any

from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from evalforge.src.config import settings
from evalforge.src.core.auth import AuthManager
from evalforge.src.core.metrics import MetricsCollector
from evalforge.src.core.evaluator import Evaluator
from evalforge.src.models.schemas import (
    APIKeyCreate,
    BenchmarkResult,
    EvalReport,
    ExperimentConfig,
    LoginRequest,
    RegressionResult,
)
from evalforge.src.benchmarks.runner import Benchmark
from evalforge.src.experiments.tracker import ExperimentTracker
from evalforge.src.experiments.regression import RegressionDetector
from evalforge.src.reports.generator import ReportGenerator


auth_manager = AuthManager(secret_key=settings.secret_key)
metrics = MetricsCollector()
evaluator = Evaluator()
benchmark = Benchmark()
tracker = ExperimentTracker()
regression_detector = RegressionDetector()
report_gen = ReportGenerator()

app = FastAPI(title="EvalForge", version="1.0.0", description="Enterprise LLM Evaluation Platform")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class EvaluateRequest(BaseModel):
    model: str = "gpt-4"
    dataset: str
    metrics: list[str] = ["accuracy"]
    system_prompt: str = ""
    temperature: float = 0.7
    task_type: str = "qa"


class CompareRequest(BaseModel):
    baseline_id: str
    current_id: str
    thresholds: dict[str, float] | None = None


def _auth(authorization: str | None = None) -> dict[str, Any] | None:
    if not authorization:
        return None
    token = authorization.replace("Bearer ", "")
    session = auth_manager.verify_token(token)
    if session:
        return session
    key_data = auth_manager.verify_api_key(token)
    return key_data


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "version": "1.0.0", "service": "evalforge"}


@app.post("/auth/login")
def login(request: LoginRequest) -> dict[str, Any]:
    token = auth_manager.login(request)
    if not token:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return token.model_dump()


@app.post("/auth/api-keys")
def create_api_key(request: APIKeyCreate, authorization: str | None = Header(None)) -> dict[str, Any]:
    result = auth_manager.create_api_key(request)
    return result.model_dump()


@app.get("/auth/api-keys")
def list_api_keys(authorization: str | None = Header(None)) -> list[dict[str, Any]]:
    return [k.model_dump() for k in auth_manager.list_api_keys()]


@app.post("/evaluate")
def evaluate(request: EvaluateRequest, authorization: str | None = Header(None)) -> dict[str, Any]:
    metrics.record_request("POST", "/evaluate", "200")
    config = ExperimentConfig(
        model=request.model,
        dataset_name=request.dataset,
        metrics=request.metrics,
        system_prompt=request.system_prompt,
        temperature=request.temperature,
    )
    report = evaluator.evaluate(model=request.model, dataset=request.dataset, metrics=request.metrics, config=config)
    return report.model_dump()


@app.post("/benchmark")
def run_benchmark(request: dict[str, Any], authorization: str | None = Header(None)) -> dict[str, Any]:
    metrics.record_request("POST", "/benchmark", "200")
    result = benchmark.run(
        dataset=request.get("dataset", ""),
        providers=request.get("providers", ["mock"]),
        metrics=request.get("metrics", ["accuracy"]),
    )
    return result.model_dump()


@app.get("/experiments")
def list_experiments(authorization: str | None = Header(None)) -> list[dict[str, Any]]:
    return tracker.list_experiments()


@app.get("/experiments/{exp_id}")
def get_experiment(exp_id: str, authorization: str | None = Header(None)) -> dict[str, Any]:
    exp = tracker.get_experiment(exp_id)
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return exp.model_dump()


@app.post("/compare")
def compare(request: CompareRequest, authorization: str | None = Header(None)) -> dict[str, Any]:
    baseline = tracker.get_experiment(request.baseline_id)
    current = tracker.get_experiment(request.current_id)
    if not baseline or not current:
        raise HTTPException(status_code=404, detail="Experiment(s) not found")
    if not baseline.report or not current.report:
        raise HTTPException(status_code=400, detail="Experiment(s) missing reports")
    result = regression_detector.detect(baseline.report, current.report)
    return result.model_dump()


@app.get("/leaderboard")
def leaderboard(authorization: str | None = Header(None)) -> list[dict[str, Any]]:
    results = []
    for bm_name in benchmark.list_benchmarks():
        result = benchmark.get_result(bm_name)
        if result:
            results.extend(result.leaderboard)
    results.sort(key=lambda x: x.get("accuracy", 0), reverse=True)
    return results


@app.get("/metrics")
def prometheus_metrics() -> str:
    return metrics.get_metrics()


@app.get("/reports/{exp_id}")
def get_report(exp_id: str, format: str = "json", authorization: str | None = Header(None)) -> dict[str, Any]:
    exp = tracker.get_experiment(exp_id)
    if not exp or not exp.report:
        raise HTTPException(status_code=404, detail="Report not found")
    return exp.report.model_dump()
