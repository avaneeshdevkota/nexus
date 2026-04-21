import sqlite3
import pytest
from nexus.artifact import Artifact
from nexus.sinks.sqlite.sqlite_config import SQLiteSinkConfig
from nexus.sinks.sqlite.sqlite_sink import SQLiteSink

SCHEMA = {"name": "TEXT", "age": "TEXT"}

def make_config(db_path: str, table_name: str = "people", schema: dict = SCHEMA) -> SQLiteSinkConfig:
    return SQLiteSinkConfig(db_path=db_path, table_name=table_name, schema=schema)

def make_artifact(content) -> Artifact:
    return Artifact(content=content)

def fetch_rows(db_path: str, table_name: str) -> list[tuple]:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(f"SELECT * FROM {table_name}")
    rows = cursor.fetchall()
    conn.close()
    return rows

def table_exists(db_path: str, table_name: str) -> bool:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
    result = cursor.fetchone()
    conn.close()
    return result is not None

class TestSQLiteSinkConfig:

    def test_stores_db_path(self, tmp_path):
        config = make_config(db_path=str(tmp_path / "test.db"))
        assert config.db_path == str(tmp_path / "test.db")

    def test_stores_table_name(self, tmp_path):
        config = make_config(db_path=str(tmp_path / "test.db"), table_name="users")
        assert config.table_name == "users"

    def test_stores_schema(self, tmp_path):
        config = make_config(db_path=str(tmp_path / "test.db"))
        assert config.schema == SCHEMA

class TestSQLiteSinkInit:

    def test_creates_db_file(self, tmp_path):
        db_path = str(tmp_path / "test.db")
        SQLiteSink(make_config(db_path=db_path))
        assert (tmp_path / "test.db").exists()

    def test_creates_table_on_init(self, tmp_path):
        db_path = str(tmp_path / "test.db")
        SQLiteSink(make_config(db_path=db_path, table_name="people"))
        assert table_exists(db_path, "people")

    def test_does_not_recreate_existing_table(self, tmp_path):
        db_path = str(tmp_path / "test.db")
        SQLiteSink(make_config(db_path=db_path))
        SQLiteSink(make_config(db_path=db_path))
        assert table_exists(db_path, "people")

    def test_creates_table_with_correct_columns(self, tmp_path):
        db_path = str(tmp_path / "test.db")
        SQLiteSink(make_config(db_path=db_path))
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(people)")
        columns = {row[1] for row in cursor.fetchall()}
        conn.close()
        assert columns == {"name", "age"}

class TestSQLiteSinkConsume:

    def test_inserts_single_row(self, tmp_path):
        db_path = str(tmp_path / "test.db")
        sink = SQLiteSink(make_config(db_path=db_path))
        sink.consume(make_artifact([{"name": "Alice", "age": "30"}]))
        rows = fetch_rows(db_path, "people")
        assert rows == [("Alice", "30")]

    def test_inserts_multiple_rows(self, tmp_path):
        db_path = str(tmp_path / "test.db")
        sink = SQLiteSink(make_config(db_path=db_path))
        sink.consume(make_artifact([
            {"name": "Alice", "age": "30"},
            {"name": "Bob", "age": "25"},
        ]))
        rows = fetch_rows(db_path, "people")
        assert len(rows) == 2
        assert ("Alice", "30") in rows
        assert ("Bob", "25") in rows

    def test_multiple_consume_calls_accumulate_rows(self, tmp_path):
        db_path = str(tmp_path / "test.db")
        sink = SQLiteSink(make_config(db_path=db_path))
        sink.consume(make_artifact([{"name": "Alice", "age": "30"}]))
        sink.consume(make_artifact([{"name": "Bob", "age": "25"}]))
        rows = fetch_rows(db_path, "people")
        assert len(rows) == 2

    def test_empty_list_inserts_nothing(self, tmp_path):
        db_path = str(tmp_path / "test.db")
        sink = SQLiteSink(make_config(db_path=db_path))
        sink.consume(make_artifact([]))
        rows = fetch_rows(db_path, "people")
        assert rows == []

    def test_consume_returns_none(self, tmp_path):
        db_path = str(tmp_path / "test.db")
        sink = SQLiteSink(make_config(db_path=db_path))
        result = sink.consume(make_artifact([{"name": "Alice", "age": "30"}]))
        assert result is None

    def test_raises_type_error_for_non_list_content(self, tmp_path):
        db_path = str(tmp_path / "test.db")
        sink = SQLiteSink(make_config(db_path=db_path))
        with pytest.raises(TypeError):
            sink.consume(make_artifact("not a list"))

    def test_raises_type_error_for_list_of_non_dicts(self, tmp_path):
        db_path = str(tmp_path / "test.db")
        sink = SQLiteSink(make_config(db_path=db_path))
        with pytest.raises(TypeError):
            sink.consume(make_artifact(["Alice", "Bob"]))

    def test_raises_type_error_for_dict_content(self, tmp_path):
        db_path = str(tmp_path / "test.db")
        sink = SQLiteSink(make_config(db_path=db_path))
        with pytest.raises(TypeError):
            sink.consume(make_artifact({"name": "Alice"}))
