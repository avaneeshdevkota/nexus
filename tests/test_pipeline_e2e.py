import sqlite3
import pytest
import respx
from httpx import Response

from pipeline import Pipeline
from sources.http.http_config import HTTPSourceConfig
from sources.http.http_source import HTTPSource
from steps.bytes_to_csv import BytesToCSV
from sinks.sqlite.sqlite_config import SQLiteSinkConfig
from sinks.sqlite.sqlite_sink import SQLiteSink

CSV_BYTES = b"name,age\nAlice,30\nBob,25\nCarol,35\n"
CSV_URL = "https://example.com/data.csv"

def fetch_rows(db_path: str, table_name: str) -> list[tuple]:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(f"SELECT * FROM {table_name}")
    rows = cursor.fetchall()
    conn.close()
    return rows

class TestFullPipeline:

    @respx.mock
    def test_http_to_csv_to_sqlite(self, tmp_path):
        respx.get(CSV_URL).mock(return_value=Response(200, content=CSV_BYTES))

        db_path = str(tmp_path / "test.db")
        pipeline = Pipeline(
            source=HTTPSource(HTTPSourceConfig(url=CSV_URL)),
            steps=[BytesToCSV()],
            sink=SQLiteSink(SQLiteSinkConfig(
                db_path=db_path,
                table_name="people",
                schema={"name": "TEXT", "age": "TEXT"},
            )),
        )
        pipeline.run()

        rows = fetch_rows(db_path, "people")
        assert len(rows) == 3
        assert ("Alice", "30") in rows
        assert ("Bob", "25") in rows
        assert ("Carol", "35") in rows

    @respx.mock
    def test_pipeline_with_empty_csv(self, tmp_path):
        respx.get(CSV_URL).mock(return_value=Response(200, content=b"name,age\n"))

        db_path = str(tmp_path / "test.db")
        Pipeline(
            source=HTTPSource(HTTPSourceConfig(url=CSV_URL)),
            steps=[BytesToCSV()],
            sink=SQLiteSink(SQLiteSinkConfig(
                db_path=db_path,
                table_name="people",
                schema={"name": "TEXT", "age": "TEXT"},
            )),
        ).run()

        assert fetch_rows(db_path, "people") == []

    @respx.mock
    def test_pipeline_propagates_http_error(self, tmp_path):
        respx.get(CSV_URL).mock(return_value=Response(500))

        import httpx
        with pytest.raises(httpx.HTTPStatusError):
            Pipeline(
                source=HTTPSource(HTTPSourceConfig(url=CSV_URL)),
                steps=[BytesToCSV()],
                sink=SQLiteSink(SQLiteSinkConfig(
                    db_path=str(tmp_path / "test.db"),
                    table_name="people",
                    schema={"name": "TEXT", "age": "TEXT"},
                )),
            ).run()

@pytest.mark.integration
class TestFullPipelineIntegration:

    def test_iris_csv_to_sqlite(self, tmp_path):
        url = "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/iris.csv"
        db_path = str(tmp_path / "iris.db")

        Pipeline(
            source=HTTPSource(HTTPSourceConfig(url=url)),
            steps=[BytesToCSV()],
            sink=SQLiteSink(SQLiteSinkConfig(
                db_path=db_path,
                table_name="iris",
                schema={
                    "sepal_length": "TEXT",
                    "sepal_width": "TEXT",
                    "petal_length": "TEXT",
                    "petal_width": "TEXT",
                    "species": "TEXT",
                },
            )),
        ).run()

        rows = fetch_rows(db_path, "iris")
        assert len(rows) == 150
        species = {row[4] for row in rows}
        assert species == {"setosa", "versicolor", "virginica"}
