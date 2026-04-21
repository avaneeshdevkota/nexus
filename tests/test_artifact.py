import pytest
from nexus.artifact import Artifact

class TestArtifactConstruction:

    def test_content_is_stored(self):
        a = Artifact(content="hello")
        assert a.content == "hello"

    def test_metadata_defaults_to_empty_dict(self):
        a = Artifact(content="hello")
        assert a.metadata == {}

    def test_explicit_metadata_is_stored(self):
        a = Artifact(content="hello", metadata={"key": "value"})
        assert a.metadata == {"key": "value"}

    def test_none_metadata_becomes_empty_dict(self):
        a = Artifact(content="hello", metadata=None)
        assert a.metadata == {}

    def test_content_can_be_any_type(self):
        assert Artifact(content=42).content == 42
        assert Artifact(content=b"bytes").content == b"bytes"
        assert Artifact(content={"nested": True}).content == {"nested": True}
        assert Artifact(content=None).content is None
        assert Artifact(content=[1, 2, 3]).content == [1, 2, 3]

    def test_metadata_values_can_be_any_type(self):
        a = Artifact(content="x", metadata={"int": 1, "list": [1, 2], "none": None})
        assert a.metadata["int"] == 1
        assert a.metadata["list"] == [1, 2]
        assert a.metadata["none"] is None

    def test_default_metadata_is_independent_across_instances(self):
        a = Artifact(content="a")
        b = Artifact(content="b")
        a.metadata["key"] = "value"
        assert "key" not in b.metadata

class TestArtifactWithContent:

    def test_returns_new_artifact_with_updated_content(self):
        a = Artifact(content="original", metadata={"k": "v"})
        b = a.with_content("updated")
        assert b.content == "updated"

    def test_metadata_is_preserved(self):
        a = Artifact(content="original", metadata={"k": "v"})
        b = a.with_content("updated")
        assert b.metadata == {"k": "v"}

    def test_original_is_not_mutated(self):
        a = Artifact(content="original", metadata={"k": "v"})
        a.with_content("updated")
        assert a.content == "original"

    def test_returns_new_instance(self):
        a = Artifact(content="original")
        b = a.with_content("updated")
        assert b is not a

    def test_content_can_change_type(self):
        a = Artifact(content="text")
        b = a.with_content(b"bytes")
        assert b.content == b"bytes"

    def test_metadata_is_not_shared_between_original_and_copy(self):
        a = Artifact(content="original", metadata={"k": "v"})
        b = a.with_content("updated")
        b.metadata["new"] = "value"
        assert "new" not in a.metadata

class TestArtifactWithMetadata:

    def test_returns_new_artifact_with_merged_metadata(self):
        a = Artifact(content="x", metadata={"a": 1})
        b = a.with_metadata({"b": 2})
        assert b.metadata == {"a": 1, "b": 2}

    def test_content_is_preserved(self):
        a = Artifact(content="x", metadata={"a": 1})
        b = a.with_metadata({"b": 2})
        assert b.content == "x"

    def test_original_is_not_mutated(self):
        a = Artifact(content="x", metadata={"a": 1})
        a.with_metadata({"b": 2})
        assert a.metadata == {"a": 1}

    def test_returns_new_instance(self):
        a = Artifact(content="x", metadata={"a": 1})
        b = a.with_metadata({"b": 2})
        assert b is not a

    def test_new_key_overwrites_existing(self):
        a = Artifact(content="x", metadata={"a": 1})
        b = a.with_metadata({"a": 99})
        assert b.metadata["a"] == 99

    def test_merging_empty_dict_produces_copy(self):
        a = Artifact(content="x", metadata={"a": 1})
        b = a.with_metadata({})
        assert b.metadata == {"a": 1}
        assert b is not a

    def test_merging_into_empty_metadata(self):
        a = Artifact(content="x")
        b = a.with_metadata({"k": "v"})
        assert b.metadata == {"k": "v"}

    def test_chained_with_metadata_calls(self):
        a = Artifact(content="x")
        b = a.with_metadata({"a": 1}).with_metadata({"b": 2})
        assert b.metadata == {"a": 1, "b": 2}
