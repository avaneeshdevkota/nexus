import pytest
from nexus.artifact import Artifact
from nexus.steps.filter_rows import FilterRows


def make_artifact(rows: list[dict]) -> Artifact:
    return Artifact(content=rows)


class TestFilterRowsTransform:

    def test_returns_artifact(self):
        result = FilterRows(lambda row: True).transform(make_artifact([{"age": 30}]))
        assert isinstance(result, Artifact)

    def test_keeps_matching_rows(self):
        rows = [{"age": 30}, {"age": 25}, {"age": 35}]
        result = FilterRows(lambda row: row["age"] >= 30).transform(make_artifact(rows))
        assert len(result.content) == 2

    def test_drops_non_matching_rows(self):
        rows = [{"age": 30}, {"age": 25}, {"age": 35}]
        result = FilterRows(lambda row: row["age"] >= 30).transform(make_artifact(rows))
        assert {"age": 25} not in result.content

    def test_all_rows_match(self):
        rows = [{"age": 30}, {"age": 35}]
        result = FilterRows(lambda row: True).transform(make_artifact(rows))
        assert result.content == rows

    def test_no_rows_match(self):
        rows = [{"age": 30}, {"age": 35}]
        result = FilterRows(lambda row: False).transform(make_artifact(rows))
        assert result.content == []

    def test_empty_input_returns_empty(self):
        result = FilterRows(lambda row: True).transform(make_artifact([]))
        assert result.content == []

    def test_filters_by_string_value(self):
        rows = [{"element": "TMAX"}, {"element": "TMIN"}, {"element": "TMAX"}]
        result = FilterRows(lambda row: row["element"] == "TMAX").transform(make_artifact(rows))
        assert len(result.content) == 2
        assert all(r["element"] == "TMAX" for r in result.content)

    def test_filters_by_multiple_conditions(self):
        rows = [
            {"element": "TMAX", "value": 300},
            {"element": "TMAX", "value": 200},
            {"element": "TMIN", "value": 300},
        ]
        result = FilterRows(
            lambda row: row["element"] == "TMAX" and row["value"] > 250
        ).transform(make_artifact(rows))
        assert len(result.content) == 1
        assert result.content[0] == {"element": "TMAX", "value": 300}

    def test_original_artifact_is_not_mutated(self):
        rows = [{"age": 30}, {"age": 25}]
        artifact = make_artifact(rows)
        FilterRows(lambda row: row["age"] >= 30).transform(artifact)
        assert len(artifact.content) == 2

    def test_existing_metadata_is_preserved(self):
        artifact = Artifact(content=[{"age": 30}], metadata={"source": "s3"})
        result = FilterRows(lambda row: True).transform(artifact)
        assert result.metadata["source"] == "s3"

    def test_step_metadata_is_added(self):
        result = FilterRows(lambda row: True).transform(make_artifact([{"age": 30}]))
        assert result.metadata["step"] == "FilterRows"

    def test_row_order_is_preserved(self):
        rows = [{"id": 3}, {"id": 1}, {"id": 2}]
        result = FilterRows(lambda row: True).transform(make_artifact(rows))
        assert [r["id"] for r in result.content] == [3, 1, 2]
