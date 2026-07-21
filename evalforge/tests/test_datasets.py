import pytest
from evalforge.src.datasets.manager import DatasetManager
from evalforge.src.models.schemas import Dataset, DatasetItem


class TestDatasetManager:
    def test_init(self):
        dm = DatasetManager()
        assert dm._dir.exists()

    def test_create_dataset(self):
        dm = DatasetManager()
        ds = dm.create_dataset("test", [{"input": "q", "expected_output": "a"}])
        assert ds.name == "test"
        assert len(ds.items) == 1

    def test_create_dataset_task_type(self):
        dm = DatasetManager()
        ds = dm.create_dataset("test", [{"input": "q", "expected_output": "a"}], task_type="rag")
        assert ds.task_type.value == "rag"

    def test_list_datasets_empty(self):
        dm = DatasetManager()
        ds_list = dm.list_datasets()
        assert isinstance(ds_list, list)

    def test_save_and_load(self, tmp_path):
        dm = DatasetManager(datasets_dir=str(tmp_path / "ds"))
        ds = dm.create_dataset("test_save", [{"input": "q1", "expected_output": "a1"}])
        dm.save(ds, str(tmp_path / "test_save.json"))
        loaded = dm.load(str(tmp_path / "test_save.json"))
        assert loaded.name == "test_save"
        assert len(loaded.items) == 1
        assert loaded.items[0].input == "q1"

    def test_load_not_found(self):
        dm = DatasetManager()
        with pytest.raises(FileNotFoundError):
            dm.load("nonexistent.json")

    def test_create_multiple_items(self):
        dm = DatasetManager()
        items = [{"input": f"q{i}", "expected_output": f"a{i}"} for i in range(10)]
        ds = dm.create_dataset("multi", items)
        assert len(ds.items) == 10

    def test_save_preserves_metadata(self, tmp_path):
        dm = DatasetManager(datasets_dir=str(tmp_path / "ds"))
        ds = Dataset(name="meta_test", items=[], metadata={"version": "2.0"})
        dm.save(ds, str(tmp_path / "meta.json"))
        loaded = dm.load(str(tmp_path / "meta.json"))
        assert loaded.metadata["version"] == "2.0"
