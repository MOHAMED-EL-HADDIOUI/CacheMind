import json

from src.cli.main import main
from src.datasets.manager import dataset_manager
from src.experiments.store import experiment_store
from src.models.schemas import ExperimentConfig, EvalReport


class TestCLI:
    def test_datasets_command(self, capsys):
        import sys
        sys.argv = ["evalforge", "datasets"]
        try:
            main()
        except SystemExit:
            pass
        captured = capsys.readouterr()
        assert "qa_sample" in captured.out

    def test_leaderboard_empty(self, capsys):
        import sys
        sys.argv = ["evalforge", "leaderboard"]
        try:
            main()
        except SystemExit:
            pass
        captured = capsys.readouterr()
        assert "No experiments" in captured.out or "Leaderboard" in captured.out
