from unittest.mock import MagicMock, patch

from nexus.sources.mysql.mysql_config import MySQLSourceConfig
from nexus.sources.mysql.mysql_source import MySQLSource


CONN_STR = "mysql://user:pass@localhost:3306/testdb"
QUERY = "SELECT id, email FROM customers"


def make_mock_connection(rows: list[dict]):
    cursor = MagicMock()
    cursor.fetchall.return_value = rows
    cursor.__enter__ = lambda s: s
    cursor.__exit__ = MagicMock(return_value=False)

    conn = MagicMock()
    conn.cursor.return_value = cursor

    return conn, cursor


class TestMySQLSource:

    def test_yields_one_artifact(self):
        conn, _ = make_mock_connection([{"id": 1, "email": "alice@example.com"}])
        with patch("nexus.sources.mysql.mysql_source.pymysql.connect", return_value=conn):
            artifacts = list(MySQLSource(MySQLSourceConfig(CONN_STR, QUERY)).produce())
        assert len(artifacts) == 1

    def test_artifact_content_is_rows(self):
        rows = [{"id": 1, "email": "alice@example.com"}, {"id": 2, "email": "bob@example.com"}]
        conn, _ = make_mock_connection(rows)
        with patch("nexus.sources.mysql.mysql_source.pymysql.connect", return_value=conn):
            artifact = next(MySQLSource(MySQLSourceConfig(CONN_STR, QUERY)).produce())
        assert artifact.content == rows

    def test_empty_result_yields_empty_content(self):
        conn, _ = make_mock_connection([])
        with patch("nexus.sources.mysql.mysql_source.pymysql.connect", return_value=conn):
            artifact = next(MySQLSource(MySQLSourceConfig(CONN_STR, QUERY)).produce())
        assert artifact.content == []

    def test_metadata_contains_source_and_query(self):
        conn, _ = make_mock_connection([])
        with patch("nexus.sources.mysql.mysql_source.pymysql.connect", return_value=conn):
            artifact = next(MySQLSource(MySQLSourceConfig(CONN_STR, QUERY)).produce())
        assert artifact.metadata["source"] == "mysql"
        assert artifact.metadata["query"] == QUERY

    def test_connects_with_parsed_connection_string(self):
        conn, _ = make_mock_connection([])
        with patch("nexus.sources.mysql.mysql_source.pymysql.connect", return_value=conn) as mock_connect:
            list(MySQLSource(MySQLSourceConfig(CONN_STR, QUERY)).produce())
        call_kwargs = mock_connect.call_args.kwargs
        assert call_kwargs["host"] == "localhost"
        assert call_kwargs["port"] == 3306
        assert call_kwargs["user"] == "user"
        assert call_kwargs["password"] == "pass"
        assert call_kwargs["database"] == "testdb"

    def test_executes_correct_query(self):
        conn, cursor = make_mock_connection([])
        with patch("nexus.sources.mysql.mysql_source.pymysql.connect", return_value=conn):
            list(MySQLSource(MySQLSourceConfig(CONN_STR, QUERY)).produce())
        cursor.execute.assert_called_once_with(QUERY)

    def test_connection_is_closed_after_run(self):
        conn, _ = make_mock_connection([])
        with patch("nexus.sources.mysql.mysql_source.pymysql.connect", return_value=conn):
            list(MySQLSource(MySQLSourceConfig(CONN_STR, QUERY)).produce())
        conn.close.assert_called_once()

    def test_connection_is_closed_on_error(self):
        conn, cursor = make_mock_connection([])
        cursor.execute.side_effect = RuntimeError("query failed")
        with patch("nexus.sources.mysql.mysql_source.pymysql.connect", return_value=conn):
            try:
                list(MySQLSource(MySQLSourceConfig(CONN_STR, QUERY)).produce())
            except RuntimeError:
                pass
        conn.close.assert_called_once()
