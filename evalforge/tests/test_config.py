import pytest
from evalforge.src.config import Settings


class TestSettings:
    def test_defaults(self):
        s = Settings()
        assert s.app_name == "EvalForge"
        assert s.app_version == "1.0.0"
        assert s.debug is False

    def test_llm_provider(self):
        s = Settings()
        assert s.llm_provider == "mock"

    def test_openai_defaults(self):
        s = Settings()
        assert s.openai_base_url == "https://api.openai.com/v1"
        assert s.openai_default_model == "gpt-4"

    def test_jwt_defaults(self):
        s = Settings()
        assert s.jwt_algorithm == "HS256"
        assert s.jwt_expire_minutes == 1440

    def test_api_key_prefix(self):
        s = Settings()
        assert s.api_key_prefix == "ef_"

    def test_metrics_enabled(self):
        s = Settings()
        assert s.enable_metrics is True

    def test_results_dir(self):
        s = Settings()
        assert s.results_dir == "results"

    def test_model_config(self):
        s = Settings()
        assert s.model_config["env_file"] == ".env"
