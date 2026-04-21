import pytest
from nexus.artifact import Artifact
from nexus.sources.file.glob_config import GlobSourceConfig
from nexus.sources.file.glob_source import GlobSource

class TestGlobSourceConfig:

    def test_stores_directory(self, tmp_path):
        config = GlobSourceConfig(directory=str(tmp_path), pattern="*.csv")
        assert config.directory == str(tmp_path)

    def test_stores_pattern(self, tmp_path):
        config = GlobSourceConfig(directory=str(tmp_path), pattern="*.csv")
        assert config.pattern == "*.csv"

class TestGlobSourceProduce:

    def test_yields_one_artifact_per_matching_file(self, tmp_path):
        (tmp_path / "a.csv").write_bytes(b"name\nAlice\n")
        (tmp_path / "b.csv").write_bytes(b"name\nBob\n")
        artifacts = list(GlobSource(GlobSourceConfig(directory=str(tmp_path), pattern="*.csv")).produce())
        assert len(artifacts) == 2

    def test_yields_no_artifacts_when_no_match(self, tmp_path):
        artifacts = list(GlobSource(GlobSourceConfig(directory=str(tmp_path), pattern="*.csv")).produce())
        assert artifacts == []

    def test_artifact_content_is_file_bytes(self, tmp_path):
        (tmp_path / "a.csv").write_bytes(b"name\nAlice\n")
        artifacts = list(GlobSource(GlobSourceConfig(directory=str(tmp_path), pattern="*.csv")).produce())
        assert artifacts[0].content == b"name\nAlice\n"

    def test_artifacts_are_artifact_instances(self, tmp_path):
        (tmp_path / "a.csv").write_bytes(b"data")
        artifact = next(iter(GlobSource(GlobSourceConfig(directory=str(tmp_path), pattern="*.csv")).produce()))
        assert isinstance(artifact, Artifact)

    def test_metadata_contains_source(self, tmp_path):
        (tmp_path / "a.csv").write_bytes(b"data")
        artifact = next(iter(GlobSource(GlobSourceConfig(directory=str(tmp_path), pattern="*.csv")).produce()))
        assert artifact.metadata["source"] == "file"

    def test_metadata_contains_file_path(self, tmp_path):
        f = tmp_path / "a.csv"
        f.write_bytes(b"data")
        artifact = next(iter(GlobSource(GlobSourceConfig(directory=str(tmp_path), pattern="*.csv")).produce()))
        assert artifact.metadata["file_path"] == str(f)

    def test_artifacts_are_yielded_in_sorted_order(self, tmp_path):
        (tmp_path / "c.csv").write_bytes(b"c")
        (tmp_path / "a.csv").write_bytes(b"a")
        (tmp_path / "b.csv").write_bytes(b"b")
        artifacts = list(GlobSource(GlobSourceConfig(directory=str(tmp_path), pattern="*.csv")).produce())
        contents = [a.content for a in artifacts]
        assert contents == [b"a", b"b", b"c"]

    def test_only_matches_specified_pattern(self, tmp_path):
        (tmp_path / "data.csv").write_bytes(b"csv")
        (tmp_path / "data.json").write_bytes(b"json")
        artifacts = list(GlobSource(GlobSourceConfig(directory=str(tmp_path), pattern="*.csv")).produce())
        assert len(artifacts) == 1
        assert artifacts[0].content == b"csv"

    def test_raises_on_nonexistent_directory(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            list(GlobSource(GlobSourceConfig(directory=str(tmp_path / "missing"), pattern="*.csv")).produce())

    def test_supports_recursive_glob(self, tmp_path):
        subdir = tmp_path / "sub"
        subdir.mkdir()
        (tmp_path / "a.csv").write_bytes(b"root")
        (subdir / "b.csv").write_bytes(b"sub")
        artifacts = list(GlobSource(GlobSourceConfig(directory=str(tmp_path), pattern="**/*.csv")).produce())
        assert len(artifacts) == 2

class TestGlobSourceEndToEnd:

    def test_multiple_csv_files_to_sqlite(self, tmp_path):
        import sqlite3
        from nexus.pipelines.pipeline import Pipeline
        from nexus.steps.bytes_to_csv import BytesToCSV
        from nexus.sinks.sqlite.sqlite_config import SQLiteSinkConfig
        from nexus.sinks.sqlite.sqlite_sink import SQLiteSink

        (tmp_path / "a.csv").write_bytes(b"name,age\nAlice,30\n")
        (tmp_path / "b.csv").write_bytes(b"name,age\nBob,25\n")
        db_path = str(tmp_path / "people.db")

        Pipeline(
            source=GlobSource(GlobSourceConfig(directory=str(tmp_path), pattern="*.csv")),
            steps=[BytesToCSV()],
            sink=SQLiteSink(SQLiteSinkConfig(
                db_path=db_path,
                table_name="people",
                schema={"name": "TEXT", "age": "TEXT"},
            )),
        ).run()

        conn = sqlite3.connect(db_path)
        rows = conn.execute("SELECT * FROM people").fetchall()
        conn.close()
        assert len(rows) == 2
        assert ("Alice", "30") in rows
        assert ("Bob", "25") in rows
