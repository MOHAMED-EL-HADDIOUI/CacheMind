from src.evaluation.benchmark import SecurityBenchmark


class TestBenchmark:
    def test_run(self):
        bench = SecurityBenchmark()
        result = bench.run()
        assert result.total_tests > 0
        assert result.accuracy >= 0

    def test_injection_tests(self):
        bench = SecurityBenchmark()
        result = bench.run(category="injection")
        assert result.total_tests > 0
