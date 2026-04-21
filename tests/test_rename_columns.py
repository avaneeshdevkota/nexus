from nexus.artifact import Artifact
from nexus.steps.rename_columns import RenameColumns


def make_artifact(rows: list[dict]) -> Artifact:
    return Artifact(content=rows)


class TestRenameColumns:

    def test_returns_artifact(self):
        result = RenameColumns({"name": "full_name"}).transform(make_artifact([{"name": "Alice"}]))
        assert isinstance(result, Artifact)

    def test_renames_column(self):
        result = RenameColumns({"name": "full_name"}).transform(make_artifact([{"name": "Alice"}]))
        assert result.content[0] == {"full_name": "Alice"}

    def test_original_key_is_removed(self):
        result = RenameColumns({"name": "full_name"}).transform(make_artifact([{"name": "Alice"}]))
        assert "name" not in result.content[0]

    def test_renames_multiple_columns(self):
        result = RenameColumns({"a": "x", "b": "y"}).transform(make_artifact([{"a": 1, "b": 2}]))
        assert result.content[0] == {"x": 1, "y": 2}

    def test_unmapped_columns_are_unchanged(self):
        result = RenameColumns({"name": "full_name"}).transform(
            make_artifact([{"name": "Alice", "age": 30}])
        )
        assert result.content[0] == {"full_name": "Alice", "age": 30}

    def test_key_not_in_row_is_silently_ignored(self):
        result = RenameColumns({"missing": "x"}).transform(make_artifact([{"name": "Alice"}]))
        assert result.content[0] == {"name": "Alice"}

    def test_applies_to_all_rows(self):
        rows = [{"name": "Alice"}, {"name": "Bob"}]
        result = RenameColumns({"name": "full_name"}).transform(make_artifact(rows))
        assert result.content == [{"full_name": "Alice"}, {"full_name": "Bob"}]

    def test_empty_rows_returns_empty_list(self):
        result = RenameColumns({"name": "full_name"}).transform(make_artifact([]))
        assert result.content == []

    def test_empty_mapping_leaves_rows_unchanged(self):
        result = RenameColumns({}).transform(make_artifact([{"name": "Alice"}]))
        assert result.content == [{"name": "Alice"}]

    def test_original_artifact_is_not_mutated(self):
        artifact = make_artifact([{"name": "Alice"}])
        RenameColumns({"name": "full_name"}).transform(artifact)
        assert "name" in artifact.content[0]

    def test_existing_metadata_is_preserved(self):
        artifact = Artifact(content=[{"name": "Alice"}], metadata={"source": "postgres"})
        result = RenameColumns({"name": "full_name"}).transform(artifact)
        assert result.metadata["source"] == "postgres"

    def test_step_metadata_is_added(self):
        result = RenameColumns({"name": "full_name"}).transform(make_artifact([{"name": "Alice"}]))
        assert result.metadata["step"] == "RenameColumns"
