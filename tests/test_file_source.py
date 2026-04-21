import pytest
from nexus.artifact import Artifact
from nexus.sources.file.file_config import FileSourceConfig
from nexus.sources.file.file_source import FileSource


class TestFileSourceConfig:

    def test_stores_file_path(self, tmp_path):
        path = str(tmp_path / "data.csv")
        config = FileSourceConfig(file_path=path)
        assert config.file_path == path


class TestFileSourceProduce:

    def test_yields_one_artifact(self, tmp_path):
        f = tmp_path / "data.csv"
        f.write_bytes(b"name,age\nAlice,30\n")
        artifacts = list(FileSource(FileSourceConfig(file_path=str(f))).produce())
        assert len(artifacts) == 1

    def test_artifact_content_is_file_bytes(self, tmp_path):
        f = tmp_path / "data.csv"
        f.write_bytes(b"name,age\nAlice,30\n")
        artifact = next(iter(FileSource(FileSourceConfig(file_path=str(f))).produce()))
        assert artifact.content == b"name,age\nAlice,30\n"

    def test_artifact_is_artifact_instance(self, tmp_path):
        f = tmp_path / "data.csv"
        f.write_bytes(b"data")
        artifact = next(iter(FileSource(FileSourceConfig(file_path=str(f))).produce()))
        assert isinstance(artifact, Artifact)

    def test_metadata_contains_source(self, tmp_path):
        f = tmp_path / "data.csv"
        f.write_bytes(b"data")
        artifact = next(iter(FileSource(FileSourceConfig(file_path=str(f))).produce()))
        assert artifact.metadata["source"] == "file"

    def test_metadata_contains_file_path(self, tmp_path):
        f = tmp_path / "data.csv"
        f.write_bytes(b"data")
        path = str(f)
        artifact = next(iter(FileSource(FileSourceConfig(file_path=path)).produce()))
        assert artifact.metadata["file_path"] == path

    def test_reads_empty_file(self, tmp_path):
        f = tmp_path / "empty.csv"
        f.write_bytes(b"")
        artifact = next(iter(FileSource(FileSourceConfig(file_path=str(f))).produce()))
        assert artifact.content == b""

    def test_reads_binary_content(self, tmp_path):
        f = tmp_path / "data.bin"
        f.write_bytes(b"\x00\x01\x02\x03")
        artifact = next(iter(FileSource(FileSourceConfig(file_path=str(f))).produce()))
        assert artifact.content == b"\x00\x01\x02\x03"

    def test_raises_on_missing_file(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            list(FileSource(FileSourceConfig(file_path=str(tmp_path / "missing.csv"))).produce())


class TestFileSourceEndToEnd:

    def test_csv_file_to_sqlite(self, tmp_path):
        import sqlite3
        from nexus.pipelines.pipeline import Pipeline
        from nexus.steps.bytes_to_csv import BytesToCSV
        from nexus.sinks.sqlite.sqlite_config import SQLiteSinkConfig
        from nexus.sinks.sqlite.sqlite_sink import SQLiteSink

        csv_file = tmp_path / "people.csv"
        csv_file.write_bytes(b"name,age\nAlice,30\nBob,25\n")
        db_path = str(tmp_path / "people.db")

        Pipeline(
            source=FileSource(FileSourceConfig(file_path=str(csv_file))),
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
