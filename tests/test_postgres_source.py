import pytest
from unittest.mock import MagicMock, patch, call

from nexus.sources.postgres.postgres_config import PostgresSourceConfig
from nexus.sources.postgres.postgres_source import PostgresSource


CONN_STR = "postgresql://user:pass@localhost:5432/testdb"
QUERY = "SELECT id, email FROM customers"


def make_mock_connection(rows: list[dict]):
    cursor = MagicMock()
    cursor.fetchall.return_value = rows
    cursor.__enter__ = lambda s: s
    cursor.__exit__ = MagicMock(return_value=False)

    conn = MagicMock()
    conn.cursor.return_value = cursor
    conn.__enter__ = lambda s: s
    conn.__exit__ = MagicMock(return_value=False)

    return conn, cursor


class TestPostgresSource:

    def test_yields_one_artifact(self):
        conn, _ = make_mock_connection([{"id": 1, "email": "alice@example.com"}])
        with patch("nexus.sources.postgres.postgres_source.psycopg.connect", return_value=conn):
            artifacts = list(PostgresSource(PostgresSourceConfig(CONN_STR, QUERY)).produce())
        assert len(artifacts) == 1

    def test_artifact_content_is_rows(self):
        rows = [{"id": 1, "email": "alice@example.com"}, {"id": 2, "email": "bob@example.com"}]
        conn, _ = make_mock_connection(rows)
        with patch("nexus.sources.postgres.postgres_source.psycopg.connect", return_value=conn):
            artifact = next(PostgresSource(PostgresSourceConfig(CONN_STR, QUERY)).produce())
        assert artifact.content == rows

    def test_empty_result_yields_empty_content(self):
        conn, _ = make_mock_connection([])
        with patch("nexus.sources.postgres.postgres_source.psycopg.connect", return_value=conn):
            artifact = next(PostgresSource(PostgresSourceConfig(CONN_STR, QUERY)).produce())
        assert artifact.content == []

    def test_metadata_contains_source_and_query(self):
        conn, _ = make_mock_connection([])
        with patch("nexus.sources.postgres.postgres_source.psycopg.connect", return_value=conn):
            artifact = next(PostgresSource(PostgresSourceConfig(CONN_STR, QUERY)).produce())
        assert artifact.metadata["source"] == "postgres"
        assert artifact.metadata["query"] == QUERY

    def test_connects_with_correct_connection_string(self):
        conn, _ = make_mock_connection([])
        with patch("nexus.sources.postgres.postgres_source.psycopg.connect", return_value=conn) as mock_connect:
            list(PostgresSource(PostgresSourceConfig(CONN_STR, QUERY)).produce())
        assert mock_connect.call_args[0][0] == CONN_STR

    def test_executes_correct_query(self):
        from psycopg import sql
        conn, cursor = make_mock_connection([])
        with patch("nexus.sources.postgres.postgres_source.psycopg.connect", return_value=conn):
            list(PostgresSource(PostgresSourceConfig(CONN_STR, QUERY)).produce())
        cursor.execute.assert_called_once_with(sql.SQL(QUERY))
