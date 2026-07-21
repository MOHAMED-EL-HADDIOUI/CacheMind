import pytest
from evalforge.src.models.schemas import (
    Dataset,
    DatasetItem,
    EvalReport,
    EvalResult,
    EvalTaskType,
    Experiment,
    ExperimentConfig,
    BenchmarkResult,
    RegressionResult,
    MetricType,
    LoginRequest,
    TokenResponse,
    APIKeyCreate,
    APIKeyResponse,
    APIKeyCreated,
)


class TestDatasetItem:
    def test_basic(self):
        item = DatasetItem(id="1", input="hello", expected_output="world")
        assert item.id == "1"
        assert item.input == "hello"
        assert item.expected_output == "world"
        assert item.metadata == {}

    def test_optional_fields(self):
        item = DatasetItem(input="test")
        assert item.id == ""
        assert item.context == ""
        assert item.category == ""

    def test_with_metadata(self):
        item = DatasetItem(input="q", metadata={"difficulty": "hard"})
        assert item.metadata["difficulty"] == "hard"

    def test_to_dict(self):
        item = DatasetItem(id="1", input="q", expected_output="a")
        d = item.model_dump()
        assert d["id"] == "1"
        assert d["input"] == "q"


class TestDataset:
    def test_basic(self):
        ds = Dataset(name="test")
        assert ds.name == "test"
        assert ds.items == []
        assert ds.task_type == EvalTaskType.QA

    def test_with_items(self):
        items = [DatasetItem(id="1", input="q", expected_output="a")]
        ds = Dataset(name="test", items=items)
        assert len(ds.items) == 1

    def test_task_types(self):
        for tt in EvalTaskType:
            ds = Dataset(name="test", task_type=tt)
            assert ds.task_type == tt

    def test_metadata(self):
        ds = Dataset(name="test", metadata={"version": "1.0"})
        assert ds.metadata["version"] == "1.0"


class TestEvalResult:
    def test_basic(self):
        r = EvalResult(input_text="q", expected="a", actual="b")
        assert r.input_text == "q"
        assert r.passed is True
        assert r.metrics == {}

    def test_with_metrics(self):
        r = EvalResult(metrics={"accuracy": 1.0, "f1": 0.8})
        assert r.metrics["accuracy"] == 1.0
        assert r.metrics["f1"] == 0.8

    def test_failed(self):
        r = EvalResult(passed=False)
        assert r.passed is False

    def test_latency(self):
        r = EvalResult(latency_ms=123.4)
        assert r.latency_ms == 123.4

    def test_cost(self):
        r = EvalResult(cost_usd=0.001)
        assert r.cost_usd == 0.001

    def test_tokens(self):
        r = EvalResult(tokens_used=500)
        assert r.tokens_used == 500


class TestEvalReport:
    def test_basic(self):
        r = EvalReport()
        assert r.total_items == 0
        assert r.accuracy == 0.0
        assert r.results == []

    def test_with_results(self):
        results = [EvalResult(passed=True), EvalResult(passed=False)]
        r = EvalReport(results=results, total_items=2, passed=1, failed=1, accuracy=0.5)
        assert r.passed == 1
        assert r.failed == 1

    def test_metric_scores(self):
        r = EvalReport(metric_scores={"accuracy": 0.9, "f1": 0.85})
        assert r.metric_scores["accuracy"] == 0.9

    def test_timestamp(self):
        r = EvalReport()
        assert r.timestamp is not None


class TestExperimentConfig:
    def test_defaults(self):
        c = ExperimentConfig()
        assert c.model == "gpt-4"
        assert c.temperature == 0.7
        assert c.metrics == ["accuracy"]

    def test_custom(self):
        c = ExperimentConfig(model="gpt-4o", temperature=0.3, metrics=["f1", "rouge"])
        assert c.model == "gpt-4o"
        assert c.temperature == 0.3


class TestExperiment:
    def test_basic(self):
        e = Experiment(id="abc123", config=ExperimentConfig())
        assert e.id == "abc123"
        assert e.report is None
        assert e.tags == []

    def test_with_report(self):
        e = Experiment(id="x", config=ExperimentConfig(), report=EvalReport(model="gpt-4"))
        assert e.report.model == "gpt-4"


class TestBenchmarkResult:
    def test_basic(self):
        b = BenchmarkResult(benchmark_name="test")
        assert b.benchmark_name == "test"
        assert b.providers == []
        assert b.leaderboard == []


class TestRegressionResult:
    def test_basic(self):
        r = RegressionResult(baseline_id="a", current_id="b")
        assert r.baseline_id == "a"
        assert r.current_id == "b"
        assert r.regressions == []
        assert r.improvements == []

    def test_with_data(self):
        r = RegressionResult(
            baseline_id="a",
            current_id="b",
            regressions=["accuracy dropped"],
            improvements=["latency improved"],
            summary="mixed",
        )
        assert len(r.regressions) == 1
        assert len(r.improvements) == 1


class TestAuthModels:
    def test_login_request(self):
        r = LoginRequest(username="admin", password="pass")
        assert r.username == "admin"

    def test_token_response(self):
        t = TokenResponse(access_token="abc", expires_in=3600)
        assert t.token_type == "bearer"

    def test_api_key_create(self):
        k = APIKeyCreate(name="test-key")
        assert k.scopes == ["evaluate"]

    def test_api_key_created(self):
        k = APIKeyCreated(id="1", name="test", key_prefix="ef_...", scopes=[], created_at=None)
        assert k.full_key == ""


class TestMetricType:
    def test_all_values(self):
        assert MetricType.ACCURACY == "accuracy"
        assert MetricType.F1 == "f1"
        assert MetricType.LATENCY == "latency"
        assert MetricType.HALLUCINATION_RATE == "hallucination_rate"
        assert len(MetricType) >= 12


class TestEvalTaskType:
    def test_all_values(self):
        assert EvalTaskType.QA == "qa"
        assert EvalTaskType.RAG == "rag"
        assert EvalTaskType.AGENT == "agent"
        assert EvalTaskType.CODE_GENERATION == "code_generation"
        assert len(EvalTaskType) >= 10
