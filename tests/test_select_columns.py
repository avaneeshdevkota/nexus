import pytest
from nexus.artifact import Artifact
from nexus.steps.select_columns import SelectColumns


def make_artifact(rows: list[dict]) -> Artifact:
    return Artifact(content=rows)


class TestSelectColumnsTransform:

    def test_returns_artifact(self):
        result = SelectColumns(["name"]).transform(make_artifact([{"name": "Alice", "age": "30"}]))
        assert isinstance(result, Artifact)

    def test_keeps_selected_columns(self):
        result = SelectColumns(["name"]).transform(make_artifact([{"name": "Alice", "age": "30"}]))
        assert result.content[0] == {"name": "Alice"}

    def test_drops_unselected_columns(self):
        result = SelectColumns(["name"]).transform(make_artifact([{"name": "Alice", "age": "30"}]))
        assert "age" not in result.content[0]

    def test_selects_multiple_columns(self):
        result = SelectColumns(["name", "city"]).transform(
            make_artifact([{"name": "Alice", "age": "30", "city": "NYC"}])
        )
        assert result.content[0] == {"name": "Alice", "city": "NYC"}

    def test_missing_column_is_silently_skipped(self):
        result = SelectColumns(["name", "missing"]).transform(
            make_artifact([{"name": "Alice"}])
        )
        assert result.content[0] == {"name": "Alice"}

    def test_all_columns_missing_produces_empty_dicts(self):
        result = SelectColumns(["x", "y"]).transform(make_artifact([{"name": "Alice"}]))
        assert result.content == [{}]

    def test_empty_column_list_produces_empty_dicts(self):
        result = SelectColumns([]).transform(make_artifact([{"name": "Alice"}]))
        assert result.content == [{}]

    def test_applies_to_all_rows(self):
        rows = [{"name": "Alice", "age": "30"}, {"name": "Bob", "age": "25"}]
        result = SelectColumns(["name"]).transform(make_artifact(rows))
        assert result.content == [{"name": "Alice"}, {"name": "Bob"}]

    def test_empty_rows_returns_empty_list(self):
        result = SelectColumns(["name"]).transform(make_artifact([]))
        assert result.content == []

    def test_original_artifact_is_not_mutated(self):
        artifact = make_artifact([{"name": "Alice", "age": "30"}])
        SelectColumns(["name"]).transform(artifact)
        assert "age" in artifact.content[0]

    def test_existing_metadata_is_preserved(self):
        artifact = Artifact(content=[{"name": "Alice"}], metadata={"source": "s3"})
        result = SelectColumns(["name"]).transform(artifact)
        assert result.metadata["source"] == "s3"

    def test_step_metadata_is_added(self):
        result = SelectColumns(["name"]).transform(make_artifact([{"name": "Alice"}]))
        assert result.metadata["step"] == "SelectColumns"

    def test_column_order_follows_selection(self):
        result = SelectColumns(["city", "name"]).transform(
            make_artifact([{"name": "Alice", "age": "30", "city": "NYC"}])
        )
        assert list(result.content[0].keys()) == ["city", "name"]
