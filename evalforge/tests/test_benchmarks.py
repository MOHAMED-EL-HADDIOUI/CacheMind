import pytest
from evalforge.src.benchmarks.runner import Benchmark
from evalforge.src.models.schemas import Dataset, DatasetItem


def _make_benchmark_dataset() -> Dataset:
    items = [DatasetItem(id=str(i), input=f"q{i}", expected_output=f"a{i}") for i in range(5)]
    return Dataset(name="test_bench", items=items)


class TestBenchmark:
    def test_init(self):
        b = Benchmark()
        assert b._datasets == {}
        assert b._results == {}

    def test_load_dataset(self, tmp_path):
        import json
        ds = _make_benchmark_dataset()
        path = tmp_path / "bench.json"
        with open(path, "w") as f:
            json.dump({"name": "bench", "items": [item.model_dump() for item in ds.items]}, f)

        b = Benchmark()
        loaded = b.load(str(path))
        assert loaded.name == "bench"
        assert len(loaded.items) == 5

    def test_load_dataset_not_found(self):
        b = Benchmark()
        with pytest.raises(FileNotFoundError):
            b.load("nonexistent.json")

    def test_load_dataset_object(self):
        b = Benchmark()
        ds = _make_benchmark_dataset()
        loaded = b.load(ds)
        assert loaded.name == "test_bench"

    def test_run_mock(self):
        b = Benchmark()
        ds = _make_benchmark_dataset()
        result = b.run(dataset=ds, providers=["mock"], metrics=["accuracy"])
        assert result.benchmark_name == "test_bench"
        assert len(result.reports) == 1
        assert result.reports[0].model == "mock-default"

    def test_run_multiple_providers(self):
        b = Benchmark()
        ds = _make_benchmark_dataset()
        result = b.run(
            dataset=ds,
            providers=["mock", "mock"],
            models=["model-a", "model-b"],
            metrics=["accuracy"],
        )
        assert len(result.reports) == 2

    def test_leaderboard(self):
        b = Benchmark()
        ds = _make_benchmark_dataset()
        result = b.run(dataset=ds, providers=["mock"], metrics=["accuracy"])
        assert len(result.leaderboard) == 1
        assert result.leaderboard[0]["rank"] == 1

    def test_comparison_needs_two(self):
        b = Benchmark()
        ds = _make_benchmark_dataset()
        result = b.run(dataset=ds, providers=["mock"])
        assert "error" in result.comparison

    def test_comparison_with_two(self):
        b = Benchmark()
        ds = _make_benchmark_dataset()
        result = b.run(
            dataset=ds,
            providers=["mock", "mock"],
            models=["m1", "m2"],
            metrics=["accuracy"],
        )
        assert "best_accuracy" in result.comparison
        assert "fastest" in result.comparison
        assert "cheapest" in result.comparison

    def test_get_result(self):
        b = Benchmark()
        ds = _make_benchmark_dataset()
        b.run(dataset=ds, providers=["mock"])
        assert b.get_result("test_bench") is not None

    def test_list_benchmarks(self):
        b = Benchmark()
        ds = _make_benchmark_dataset()
        b.run(dataset=ds, providers=["mock"])
        assert "test_bench" in b.list_benchmarks()
