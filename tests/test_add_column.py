from nexus.artifact import Artifact
from nexus.steps.add_column import AddColumn


def make_artifact(rows: list[dict]) -> Artifact:
    return Artifact(content=rows)


class TestAddColumn:

    def test_returns_artifact(self):
        result = AddColumn("upper", lambda r: r["name"].upper()).transform(make_artifact([{"name": "alice"}]))
        assert isinstance(result, Artifact)

    def test_adds_column(self):
        result = AddColumn("upper", lambda r: r["name"].upper()).transform(make_artifact([{"name": "alice"}]))
        assert result.content[0]["upper"] == "ALICE"

    def test_existing_columns_are_preserved(self):
        result = AddColumn("upper", lambda r: r["name"].upper()).transform(make_artifact([{"name": "alice"}]))
        assert result.content[0]["name"] == "alice"

    def test_applies_to_all_rows(self):
        rows = [{"name": "alice"}, {"name": "bob"}]
        result = AddColumn("upper", lambda r: r["name"].upper()).transform(make_artifact(rows))
        assert [r["upper"] for r in result.content] == ["ALICE", "BOB"]

    def test_fn_receives_full_row(self):
        result = AddColumn("total", lambda r: r["price"] * r["qty"]).transform(
            make_artifact([{"price": 10, "qty": 3}])
        )
        assert result.content[0]["total"] == 30

    def test_overwrites_existing_column(self):
        result = AddColumn("name", lambda r: r["name"].upper()).transform(make_artifact([{"name": "alice"}]))
        assert result.content[0]["name"] == "ALICE"

    def test_empty_rows_returns_empty_list(self):
        result = AddColumn("x", lambda r: 1).transform(make_artifact([]))
        assert result.content == []

    def test_original_artifact_is_not_mutated(self):
        artifact = make_artifact([{"name": "alice"}])
        AddColumn("upper", lambda r: r["name"].upper()).transform(artifact)
        assert "upper" not in artifact.content[0]

    def test_existing_metadata_is_preserved(self):
        artifact = Artifact(content=[{"name": "alice"}], metadata={"source": "postgres"})
        result = AddColumn("upper", lambda r: r["name"].upper()).transform(artifact)
        assert result.metadata["source"] == "postgres"

    def test_step_metadata_is_added(self):
        result = AddColumn("upper", lambda r: r["name"].upper()).transform(make_artifact([{"name": "alice"}]))
        assert result.metadata["step"] == "AddColumn"
