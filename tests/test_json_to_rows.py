import json
import pytest
from nexus.artifact import Artifact
from nexus.steps.json_to_rows import JSONToRows


def make_artifact(content) -> Artifact:
    return Artifact(content=content)


class TestJSONToRows:

    def test_returns_artifact(self):
        result = JSONToRows().transform(make_artifact([{"id": 1}]))
        assert isinstance(result, Artifact)

    def test_content_is_list_with_one_dict(self):
        result = JSONToRows().transform(make_artifact([{"id": 1}]))
        assert isinstance(result.content, list)
        assert len(result.content) == 1
        assert isinstance(result.content[0], dict)

    def test_default_column_is_response(self):
        result = JSONToRows().transform(make_artifact({"key": "value"}))
        assert "response" in result.content[0]

    def test_custom_column_name(self):
        result = JSONToRows(column="payload").transform(make_artifact({"key": "value"}))
        assert "payload" in result.content[0]
        assert "response" not in result.content[0]

    def test_content_is_json_serialized_string(self):
        data = {"id": 1, "name": "Alice"}
        result = JSONToRows().transform(make_artifact(data))
        value = result.content[0]["response"]
        assert isinstance(value, str)
        assert json.loads(value) == data

    def test_list_content_is_serialized(self):
        data = [{"id": 1}, {"id": 2}]
        result = JSONToRows().transform(make_artifact(data))
        value = result.content[0]["response"]
        assert json.loads(value) == data

    def test_original_artifact_is_not_mutated(self):
        data = {"id": 1}
        artifact = make_artifact(data)
        JSONToRows().transform(artifact)
        assert artifact.content == data

    def test_existing_metadata_is_preserved(self):
        artifact = Artifact(content={"id": 1}, metadata={"source": "http"})
        result = JSONToRows().transform(artifact)
        assert result.metadata["source"] == "http"

    def test_step_metadata_is_added(self):
        result = JSONToRows().transform(make_artifact({"id": 1}))
        assert result.metadata["step"] == "JSONToRow"

    def test_empty_dict_is_serialized(self):
        result = JSONToRows().transform(make_artifact({}))
        assert json.loads(result.content[0]["response"]) == {}

    def test_empty_list_is_serialized(self):
        result = JSONToRows().transform(make_artifact([]))
        assert json.loads(result.content[0]["response"]) == []

    def test_nested_content_is_serialized(self):
        data = {"user": {"name": "Alice", "scores": [1, 2, 3]}}
        result = JSONToRows().transform(make_artifact(data))
        assert json.loads(result.content[0]["response"]) == data
