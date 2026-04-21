import csv
import json
import pytest

from nexus.artifact import Artifact
from nexus.sinks.file.file_config import FileSinkConfig
from nexus.sinks.file.file_sink import FileSink


def make_artifact(rows: list[dict]) -> Artifact:
    return Artifact(content=rows)


class TestFileSinkCSV:

    def test_writes_csv_file(self, tmp_path):
        path = str(tmp_path / "out.csv")
        FileSink(FileSinkConfig(file_path=path, format="csv")).consume(
            make_artifact([{"name": "Alice", "age": "30"}])
        )
        assert (tmp_path / "out.csv").exists()

    def test_csv_has_header_row(self, tmp_path):
        path = str(tmp_path / "out.csv")
        FileSink(FileSinkConfig(file_path=path, format="csv")).consume(
            make_artifact([{"name": "Alice", "age": "30"}])
        )
        with open(path) as f:
            reader = csv.DictReader(f)
            assert reader.fieldnames == ["name", "age"]

    def test_csv_contains_all_rows(self, tmp_path):
        path = str(tmp_path / "out.csv")
        rows = [{"name": "Alice", "age": "30"}, {"name": "Bob", "age": "25"}]
        FileSink(FileSinkConfig(file_path=path, format="csv")).consume(make_artifact(rows))
        with open(path) as f:
            result = list(csv.DictReader(f))
        assert result == rows

    def test_csv_single_row(self, tmp_path):
        path = str(tmp_path / "out.csv")
        FileSink(FileSinkConfig(file_path=path, format="csv")).consume(
            make_artifact([{"x": "1"}])
        )
        with open(path) as f:
            result = list(csv.DictReader(f))
        assert result == [{"x": "1"}]

    def test_csv_overwrites_existing_file(self, tmp_path):
        path = str(tmp_path / "out.csv")
        sink = FileSink(FileSinkConfig(file_path=path, format="csv"))
        sink.consume(make_artifact([{"name": "Alice"}]))
        sink.consume(make_artifact([{"name": "Bob"}]))
        with open(path) as f:
            result = list(csv.DictReader(f))
        assert result == [{"name": "Bob"}]

    def test_csv_preserves_column_order(self, tmp_path):
        path = str(tmp_path / "out.csv")
        FileSink(FileSinkConfig(file_path=path, format="csv")).consume(
            make_artifact([{"z": "1", "a": "2", "m": "3"}])
        )
        with open(path) as f:
            reader = csv.DictReader(f)
            assert reader.fieldnames == ["z", "a", "m"]


class TestFileSinkJSON:

    def test_writes_json_file(self, tmp_path):
        path = str(tmp_path / "out.json")
        FileSink(FileSinkConfig(file_path=path, format="json")).consume(
            make_artifact([{"name": "Alice"}])
        )
        assert (tmp_path / "out.json").exists()

    def test_json_is_valid(self, tmp_path):
        path = str(tmp_path / "out.json")
        rows = [{"name": "Alice", "age": "30"}, {"name": "Bob", "age": "25"}]
        FileSink(FileSinkConfig(file_path=path, format="json")).consume(make_artifact(rows))
        with open(path) as f:
            result = json.load(f)
        assert result == rows

    def test_json_single_row(self, tmp_path):
        path = str(tmp_path / "out.json")
        FileSink(FileSinkConfig(file_path=path, format="json")).consume(
            make_artifact([{"id": 1}])
        )
        with open(path) as f:
            result = json.load(f)
        assert result == [{"id": 1}]

    def test_json_overwrites_existing_file(self, tmp_path):
        path = str(tmp_path / "out.json")
        sink = FileSink(FileSinkConfig(file_path=path, format="json"))
        sink.consume(make_artifact([{"name": "Alice"}]))
        sink.consume(make_artifact([{"name": "Bob"}]))
        with open(path) as f:
            result = json.load(f)
        assert result == [{"name": "Bob"}]

    def test_json_integer_values_preserved(self, tmp_path):
        path = str(tmp_path / "out.json")
        FileSink(FileSinkConfig(file_path=path, format="json")).consume(
            make_artifact([{"age": 30}])
        )
        with open(path) as f:
            result = json.load(f)
        assert result[0]["age"] == 30
        assert isinstance(result[0]["age"], int)


class TestFileSinkValidation:

    def test_raises_on_non_list_content(self, tmp_path):
        path = str(tmp_path / "out.csv")
        with pytest.raises(TypeError):
            FileSink(FileSinkConfig(file_path=path, format="csv")).consume(
                Artifact(content="not a list")
            )

    def test_raises_on_list_of_non_dicts(self, tmp_path):
        path = str(tmp_path / "out.csv")
        with pytest.raises(TypeError):
            FileSink(FileSinkConfig(file_path=path, format="csv")).consume(
                Artifact(content=["a", "b"])
            )

    def test_empty_rows_writes_no_file(self, tmp_path):
        path = str(tmp_path / "out.csv")
        FileSink(FileSinkConfig(file_path=path, format="csv")).consume(make_artifact([]))
        assert not (tmp_path / "out.csv").exists()

    def test_empty_rows_json_writes_no_file(self, tmp_path):
        path = str(tmp_path / "out.json")
        FileSink(FileSinkConfig(file_path=path, format="json")).consume(make_artifact([]))
        assert not (tmp_path / "out.json").exists()
