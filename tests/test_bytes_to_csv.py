import pytest
from nexus.artifact import Artifact
from nexus.steps.bytes_to_csv import BytesToCSV

def make_artifact(content: bytes, metadata: dict | None = None) -> Artifact:
    return Artifact(content=content, metadata=metadata or {})

class TestBytesToCSVTransform:

    def test_returns_artifact(self):
        step = BytesToCSV()
        artifact = make_artifact(b"name,age\nAlice,30\n")
        result = step.transform(artifact)
        assert isinstance(result, Artifact)

    def test_content_is_list_of_dicts(self):
        step = BytesToCSV()
        artifact = make_artifact(b"name,age\nAlice,30\n")
        result = step.transform(artifact)
        assert isinstance(result.content, list)
        assert all(isinstance(row, dict) for row in result.content)

    def test_parses_single_row(self):
        step = BytesToCSV()
        artifact = make_artifact(b"name,age\nAlice,30\n")
        result = step.transform(artifact)
        assert result.content == [{"name": "Alice", "age": "30"}]

    def test_parses_multiple_rows(self):
        step = BytesToCSV()
        artifact = make_artifact(b"name,age\nAlice,30\nBob,25\n")
        result = step.transform(artifact)
        assert result.content == [
            {"name": "Alice", "age": "30"},
            {"name": "Bob", "age": "25"},
        ]

    def test_header_row_is_not_included_in_rows(self):
        step = BytesToCSV()
        artifact = make_artifact(b"name,age\nAlice,30\n")
        result = step.transform(artifact)
        assert len(result.content) == 1

    def test_parses_many_columns(self):
        step = BytesToCSV()
        artifact = make_artifact(b"a,b,c,d\n1,2,3,4\n")
        result = step.transform(artifact)
        assert result.content == [{"a": "1", "b": "2", "c": "3", "d": "4"}]

    def test_empty_csv_body_yields_empty_list(self):
        step = BytesToCSV()
        artifact = make_artifact(b"name,age\n")
        result = step.transform(artifact)
        assert result.content == []

    def test_original_artifact_content_is_not_mutated(self):
        step = BytesToCSV()
        artifact = make_artifact(b"name,age\nAlice,30\n")
        step.transform(artifact)
        assert artifact.content == b"name,age\nAlice,30\n"

    def test_existing_metadata_is_preserved(self):
        step = BytesToCSV()
        artifact = make_artifact(b"name,age\nAlice,30\n", metadata={"url": "http://example.com"})
        result = step.transform(artifact)
        assert result.metadata["url"] == "http://example.com"

    def test_step_metadata_is_added(self):
        step = BytesToCSV()
        artifact = make_artifact(b"name,age\nAlice,30\n")
        result = step.transform(artifact)
        assert result.metadata["step"] == "BytesToCSV"

    def test_values_are_strings(self):
        step = BytesToCSV()
        artifact = make_artifact(b"x\n42\n")
        result = step.transform(artifact)
        assert result.content[0]["x"] == "42"
        assert isinstance(result.content[0]["x"], str)

    def test_raises_on_non_bytes_content(self):
        step = BytesToCSV()
        artifact = Artifact(content="not bytes")
        with pytest.raises(AttributeError):
            step.transform(artifact)

    def test_handles_csv_with_spaces_in_values(self):
        step = BytesToCSV()
        artifact = make_artifact(b"name,city\nAlice,New York\n")
        result = step.transform(artifact)
        assert result.content == [{"name": "Alice", "city": "New York"}]

    def test_handles_single_column(self):
        step = BytesToCSV()
        artifact = make_artifact(b"name\nAlice\nBob\n")
        result = step.transform(artifact)
        assert result.content == [{"name": "Alice"}, {"name": "Bob"}]
