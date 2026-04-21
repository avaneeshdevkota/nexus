import pytest
from nexus.artifact import Artifact
from nexus.steps.cast_types import CastTypes


def make_artifact(rows: list[dict]) -> Artifact:
    return Artifact(content=rows)


class TestCastTypesTransform:

    def test_returns_artifact(self):
        result = CastTypes({"age": int}).transform(make_artifact([{"age": "30"}]))
        assert isinstance(result, Artifact)

    def test_casts_string_to_int(self):
        result = CastTypes({"age": int}).transform(make_artifact([{"age": "30"}]))
        assert result.content[0]["age"] == 30
        assert isinstance(result.content[0]["age"], int)

    def test_casts_string_to_float(self):
        result = CastTypes({"score": float}).transform(make_artifact([{"score": "3.14"}]))
        assert result.content[0]["score"] == pytest.approx(3.14)
        assert isinstance(result.content[0]["score"], float)

    def test_casts_int_to_string(self):
        result = CastTypes({"age": str}).transform(make_artifact([{"age": 30}]))
        assert result.content[0]["age"] == "30"
        assert isinstance(result.content[0]["age"], str)

    def test_casts_multiple_columns(self):
        result = CastTypes({"age": int, "score": float}).transform(
            make_artifact([{"age": "30", "score": "9.5"}])
        )
        assert result.content[0]["age"] == 30
        assert result.content[0]["score"] == pytest.approx(9.5)

    def test_uncasted_columns_are_passed_through(self):
        result = CastTypes({"age": int}).transform(
            make_artifact([{"name": "Alice", "age": "30"}])
        )
        assert result.content[0]["name"] == "Alice"

    def test_partial_schema_only_casts_specified_columns(self):
        result = CastTypes({"age": int}).transform(
            make_artifact([{"name": "Alice", "age": "30", "city": "NYC"}])
        )
        assert isinstance(result.content[0]["age"], int)
        assert isinstance(result.content[0]["name"], str)
        assert isinstance(result.content[0]["city"], str)

    def test_casts_multiple_rows(self):
        result = CastTypes({"age": int}).transform(
            make_artifact([{"age": "30"}, {"age": "25"}, {"age": "35"}])
        )
        assert [r["age"] for r in result.content] == [30, 25, 35]

    def test_cast_failure_falls_back_to_original_value(self):
        result = CastTypes({"age": int}).transform(make_artifact([{"age": "not_a_number"}]))
        assert result.content[0]["age"] == "not_a_number"

    def test_empty_rows_returns_empty_list(self):
        result = CastTypes({"age": int}).transform(make_artifact([]))
        assert result.content == []

    def test_original_artifact_is_not_mutated(self):
        artifact = make_artifact([{"age": "30"}])
        CastTypes({"age": int}).transform(artifact)
        assert artifact.content[0]["age"] == "30"

    def test_existing_metadata_is_preserved(self):
        artifact = Artifact(content=[{"age": "30"}], metadata={"source": "file"})
        result = CastTypes({"age": int}).transform(artifact)
        assert result.metadata["source"] == "file"

    def test_step_metadata_is_added(self):
        result = CastTypes({"age": int}).transform(make_artifact([{"age": "30"}]))
        assert result.metadata["step"] == "CastTypes"

    def test_empty_schema_passes_all_values_through(self):
        rows = [{"name": "Alice", "age": "30"}]
        result = CastTypes({}).transform(make_artifact(rows))
        assert result.content == rows

    def test_none_value_cast_failure_falls_back(self):
        result = CastTypes({"age": int}).transform(make_artifact([{"age": None}]))
        assert result.content[0]["age"] is None
