import pytest
from fastapi.testclient import TestClient
from evalforge.src.main import app


client = TestClient(app)


class TestHealthEndpoint:
    def test_health(self):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["version"] == "1.0.0"
        assert data["service"] == "evalforge"


class TestAuthEndpoints:
    def test_login_success(self):
        response = client.post("/auth/login", json={"username": "admin", "password": "admin"})
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_login_wrong_password(self):
        response = client.post("/auth/login", json={"username": "admin", "password": "wrong"})
        assert response.status_code == 401

    def test_login_unknown_user(self):
        response = client.post("/auth/login", json={"username": "nobody", "password": "pass"})
        assert response.status_code == 401

    def test_create_api_key(self):
        response = client.post("/auth/api-keys", json={"name": "test-key"})
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "test-key"
        assert data["full_key"].startswith("ef_")

    def test_list_api_keys(self):
        client.post("/auth/api-keys", json={"name": "k1"})
        client.post("/auth/api-keys", json={"name": "k2"})
        response = client.get("/auth/api-keys")
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 2


class TestEvaluateEndpoint:
    def test_evaluate_default(self):
        response = client.post("/evaluate", json={
            "model": "mock",
            "dataset": "test.json",
            "metrics": ["accuracy"],
        })
        assert response.status_code == 200
        data = response.json()
        assert "model" in data
        assert "accuracy" in data

    def test_evaluate_with_config(self):
        response = client.post("/evaluate", json={
            "model": "gpt-4o",
            "dataset": "qa.json",
            "metrics": ["accuracy", "f1"],
            "temperature": 0.3,
        })
        assert response.status_code == 200


class TestBenchmarkEndpoint:
    def test_benchmark(self):
        response = client.post("/benchmark", json={
            "dataset": "test.json",
            "providers": ["mock"],
            "metrics": ["accuracy"],
        })
        assert response.status_code == 200
        data = response.json()
        assert "benchmark_name" in data
        assert "leaderboard" in data


class TestExperimentEndpoints:
    def test_list_experiments_empty(self):
        response = client.get("/experiments")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_get_experiment_not_found(self):
        response = client.get("/experiments/nonexistent")
        assert response.status_code == 404


class TestCompareEndpoint:
    def test_compare_not_found(self):
        response = client.post("/compare", json={
            "baseline_id": "a",
            "current_id": "b",
        })
        assert response.status_code == 404


class TestLeaderboardEndpoint:
    def test_leaderboard_empty(self):
        response = client.get("/leaderboard")
        assert response.status_code == 200
        assert isinstance(response.json(), list)


class TestMetricsEndpoint:
    def test_prometheus_metrics(self):
        response = client.get("/metrics")
        assert response.status_code == 200
        assert "evalforge" in response.text


class TestReportEndpoint:
    def test_report_not_found(self):
        response = client.get("/reports/nonexistent")
        assert response.status_code == 404
