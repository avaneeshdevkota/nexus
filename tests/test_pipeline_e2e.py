import csv
import json
import sqlite3
import pytest
import boto3
import respx
from httpx import Response
from moto import mock_aws

from nexus.pipelines.pipeline import Pipeline
from nexus.sources.http.http_config import HTTPSourceConfig
from nexus.sources.http.http_source import HTTPSource
from nexus.sources.file.file_config import FileSourceConfig
from nexus.sources.file.file_source import FileSource
from nexus.sources.s3.s3_config import S3SourceConfig
from nexus.sources.s3.s3_source import S3Source
from nexus.sources.s3.s3_glob_config import S3GlobSourceConfig
from nexus.sources.s3.s3_glob_source import S3GlobSource
from nexus.sources.stripe.stripe_config import StripeSourceConfig
from nexus.sources.stripe.stripe_source import StripeSource
from nexus.steps.bytes_to_csv import BytesToCSV
from nexus.steps.bytes_to_json import BytesToJSON
from nexus.steps.json_to_rows import JSONToRows
from nexus.steps.cast_types import CastTypes
from nexus.sinks.sqlite.sqlite_config import SQLiteSinkConfig
from nexus.sinks.sqlite.sqlite_sink import SQLiteSink
from nexus.sinks.file.file_config import FileSinkConfig
from nexus.sinks.file.file_sink import FileSink

CSV_BYTES = b"name,age\nAlice,30\nBob,25\nCarol,35\n"
AWS_CREDS = {"aws_access_key_id": "testing", "aws_secret_access_key": "testing", "region_name": "us-east-1"}


@pytest.fixture
def s3_bucket():
    with mock_aws():
        client = boto3.client("s3", **AWS_CREDS)
        client.create_bucket(Bucket="test-bucket")
        yield client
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

class TestFileSourcePipeline:

    def test_file_csv_to_sqlite(self, tmp_path):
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

        rows = fetch_rows(db_path, "people")
        assert len(rows) == 2
        assert ("Alice", "30") in rows
        assert ("Bob", "25") in rows

    def test_file_json_to_sqlite(self, tmp_path):
        import json
        json_file = tmp_path / "posts.json"
        json_file.write_bytes(json.dumps([{"id": 1, "title": "Hello"}, {"id": 2, "title": "World"}]).encode())
        db_path = str(tmp_path / "posts.db")

        Pipeline(
            source=FileSource(FileSourceConfig(file_path=str(json_file))),
            steps=[BytesToJSON(), JSONToRows(column="posts")],
            sink=SQLiteSink(SQLiteSinkConfig(
                db_path=db_path,
                table_name="posts",
                schema={"posts": "TEXT"},
            )),
        ).run()

        rows = fetch_rows(db_path, "posts")
        assert len(rows) == 1
        assert json.loads(rows[0][0]) == [{"id": 1, "title": "Hello"}, {"id": 2, "title": "World"}]

    def test_file_not_found_propagates(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            Pipeline(
                source=FileSource(FileSourceConfig(file_path=str(tmp_path / "missing.csv"))),
                steps=[BytesToCSV()],
                sink=SQLiteSink(SQLiteSinkConfig(
                    db_path=str(tmp_path / "out.db"),
                    table_name="people",
                    schema={"name": "TEXT"},
                )),
            ).run()


class TestGlobSourcePipeline:

    def test_multiple_csv_files_to_sqlite(self, tmp_path):
        from nexus.sources.file.glob_config import GlobSourceConfig
        from nexus.sources.file.glob_source import GlobSource

        (tmp_path / "a.csv").write_bytes(b"name,age\nAlice,30\nBob,25\n")
        (tmp_path / "b.csv").write_bytes(b"name,age\nCarol,35\nDave,28\n")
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

        rows = fetch_rows(db_path, "people")
        assert len(rows) == 4
        assert ("Alice", "30") in rows
        assert ("Bob", "25") in rows
        assert ("Carol", "35") in rows
        assert ("Dave", "28") in rows

    def test_recursive_glob_csv_to_sqlite(self, tmp_path):
        from nexus.sources.file.glob_config import GlobSourceConfig
        from nexus.sources.file.glob_source import GlobSource

        subdir = tmp_path / "sub"
        subdir.mkdir()
        (tmp_path / "root.csv").write_bytes(b"name,age\nAlice,30\n")
        (subdir / "nested.csv").write_bytes(b"name,age\nBob,25\n")
        db_path = str(tmp_path / "people.db")

        Pipeline(
            source=GlobSource(GlobSourceConfig(directory=str(tmp_path), pattern="**/*.csv")),
            steps=[BytesToCSV()],
            sink=SQLiteSink(SQLiteSinkConfig(
                db_path=db_path,
                table_name="people",
                schema={"name": "TEXT", "age": "TEXT"},
            )),
        ).run()

        rows = fetch_rows(db_path, "people")
        assert len(rows) == 2
        assert ("Alice", "30") in rows
        assert ("Bob", "25") in rows

    def test_empty_directory_produces_no_rows(self, tmp_path):
        from nexus.sources.file.glob_config import GlobSourceConfig
        from nexus.sources.file.glob_source import GlobSource

        db_path = str(tmp_path / "empty.db")

        Pipeline(
            source=GlobSource(GlobSourceConfig(directory=str(tmp_path), pattern="*.csv")),
            steps=[BytesToCSV()],
            sink=SQLiteSink(SQLiteSinkConfig(
                db_path=db_path,
                table_name="people",
                schema={"name": "TEXT", "age": "TEXT"},
            )),
        ).run()

        assert fetch_rows(db_path, "people") == []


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

    def test_noaa_s3_to_sqlite(self, tmp_path):
        db_path = str(tmp_path / "noaa.db")

        Pipeline(
            source=S3Source(S3SourceConfig(
                bucket="noaa-ghcn-pds",
                key="csv/by_station/ACW00011604.csv",
                region_name="us-east-1",
            )),
            steps=[BytesToCSV()],
            sink=SQLiteSink(SQLiteSinkConfig(
                db_path=db_path,
                table_name="observations",
                schema={
                    "ID": "TEXT",
                    "DATE": "TEXT",
                    "ELEMENT": "TEXT",
                    "DATA_VALUE": "TEXT",
                    "M_FLAG": "TEXT",
                    "Q_FLAG": "TEXT",
                    "S_FLAG": "TEXT",
                    "OBS_TIME": "TEXT",
                },
            )),
        ).run()

        rows = fetch_rows(db_path, "observations")
        assert len(rows) > 0
        assert all(row[0] == "ACW00011604" for row in rows)


class TestFileSinkPipeline:

    @respx.mock
    def test_http_csv_to_file_csv(self, tmp_path):
        respx.get(CSV_URL).mock(return_value=Response(200, content=CSV_BYTES))
        out_path = str(tmp_path / "out.csv")

        Pipeline(
            source=HTTPSource(HTTPSourceConfig(url=CSV_URL)),
            steps=[BytesToCSV()],
            sink=FileSink(FileSinkConfig(file_path=out_path, format="csv")),
        ).run()

        with open(out_path) as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 3
        assert {"name": "Alice", "age": "30"} in rows
        assert {"name": "Bob", "age": "25"} in rows
        assert {"name": "Carol", "age": "35"} in rows

    @respx.mock
    def test_http_csv_to_file_json(self, tmp_path):
        respx.get(CSV_URL).mock(return_value=Response(200, content=CSV_BYTES))
        out_path = str(tmp_path / "out.json")

        Pipeline(
            source=HTTPSource(HTTPSourceConfig(url=CSV_URL)),
            steps=[BytesToCSV()],
            sink=FileSink(FileSinkConfig(file_path=out_path, format="json")),
        ).run()

        with open(out_path) as f:
            rows = json.load(f)
        assert len(rows) == 3
        assert {"name": "Alice", "age": "30"} in rows

    @respx.mock
    def test_http_csv_with_cast_to_file(self, tmp_path):
        respx.get(CSV_URL).mock(return_value=Response(200, content=CSV_BYTES))
        out_path = str(tmp_path / "out.json")

        Pipeline(
            source=HTTPSource(HTTPSourceConfig(url=CSV_URL)),
            steps=[BytesToCSV(), CastTypes({"age": int})],
            sink=FileSink(FileSinkConfig(file_path=out_path, format="json")),
        ).run()

        with open(out_path) as f:
            rows = json.load(f)
        assert rows[0]["age"] == 30
        assert isinstance(rows[0]["age"], int)

    @respx.mock
    def test_empty_response_writes_no_file(self, tmp_path):
        respx.get(CSV_URL).mock(return_value=Response(200, content=b"name,age\n"))
        out_path = str(tmp_path / "out.csv")

        Pipeline(
            source=HTTPSource(HTTPSourceConfig(url=CSV_URL)),
            steps=[BytesToCSV()],
            sink=FileSink(FileSinkConfig(file_path=out_path, format="csv")),
        ).run()

        assert not (tmp_path / "out.csv").exists()

    def test_file_source_csv_to_file_csv(self, tmp_path):
        csv_file = tmp_path / "input.csv"
        csv_file.write_bytes(b"name,age\nAlice,30\nBob,25\n")
        out_path = str(tmp_path / "out.csv")

        Pipeline(
            source=FileSource(FileSourceConfig(file_path=str(csv_file))),
            steps=[BytesToCSV()],
            sink=FileSink(FileSinkConfig(file_path=out_path, format="csv")),
        ).run()

        with open(out_path) as f:
            rows = list(csv.DictReader(f))
        assert rows == [{"name": "Alice", "age": "30"}, {"name": "Bob", "age": "25"}]


class TestS3SourcePipeline:

    def test_s3_csv_to_sqlite(self, s3_bucket, tmp_path):
        s3_bucket.put_object(Bucket="test-bucket", Key="people.csv", Body=CSV_BYTES)
        db_path = str(tmp_path / "people.db")

        Pipeline(
            source=S3Source(S3SourceConfig(bucket="test-bucket", key="people.csv", **AWS_CREDS)),
            steps=[BytesToCSV()],
            sink=SQLiteSink(SQLiteSinkConfig(
                db_path=db_path,
                table_name="people",
                schema={"name": "TEXT", "age": "TEXT"},
            )),
        ).run()

        rows = fetch_rows(db_path, "people")
        assert len(rows) == 3
        assert ("Alice", "30") in rows
        assert ("Bob", "25") in rows
        assert ("Carol", "35") in rows

    def test_s3_csv_to_file(self, s3_bucket, tmp_path):
        s3_bucket.put_object(Bucket="test-bucket", Key="people.csv", Body=CSV_BYTES)
        out_path = str(tmp_path / "out.csv")

        Pipeline(
            source=S3Source(S3SourceConfig(bucket="test-bucket", key="people.csv", **AWS_CREDS)),
            steps=[BytesToCSV()],
            sink=FileSink(FileSinkConfig(file_path=out_path, format="csv")),
        ).run()

        with open(out_path) as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 3
        assert {"name": "Alice", "age": "30"} in rows

    def test_s3_csv_with_cast_to_sqlite(self, s3_bucket, tmp_path):
        s3_bucket.put_object(Bucket="test-bucket", Key="people.csv", Body=CSV_BYTES)
        db_path = str(tmp_path / "people.db")

        Pipeline(
            source=S3Source(S3SourceConfig(bucket="test-bucket", key="people.csv", **AWS_CREDS)),
            steps=[BytesToCSV(), CastTypes({"age": int})],
            sink=SQLiteSink(SQLiteSinkConfig(
                db_path=db_path,
                table_name="people",
                schema={"name": "TEXT", "age": "INTEGER"},
            )),
        ).run()

        rows = fetch_rows(db_path, "people")
        assert ("Alice", 30) in rows

    def test_s3_missing_key_propagates(self, s3_bucket, tmp_path):
        from botocore.exceptions import ClientError
        with pytest.raises(ClientError):
            Pipeline(
                source=S3Source(S3SourceConfig(bucket="test-bucket", key="missing.csv", **AWS_CREDS)),
                steps=[BytesToCSV()],
                sink=SQLiteSink(SQLiteSinkConfig(
                    db_path=str(tmp_path / "out.db"),
                    table_name="people",
                    schema={"name": "TEXT"},
                )),
            ).run()


class TestS3GlobSourcePipeline:

    def test_multiple_csvs_to_sqlite(self, s3_bucket, tmp_path):
        s3_bucket.put_object(Bucket="test-bucket", Key="data/a.csv", Body=b"name,age\nAlice,30\n")
        s3_bucket.put_object(Bucket="test-bucket", Key="data/b.csv", Body=b"name,age\nBob,25\n")
        db_path = str(tmp_path / "people.db")

        Pipeline(
            source=S3GlobSource(S3GlobSourceConfig(bucket="test-bucket", prefix="data/", pattern="*.csv", **AWS_CREDS)),
            steps=[BytesToCSV()],
            sink=SQLiteSink(SQLiteSinkConfig(
                db_path=db_path,
                table_name="people",
                schema={"name": "TEXT", "age": "TEXT"},
            )),
        ).run()

        rows = fetch_rows(db_path, "people")
        assert len(rows) == 2
        assert ("Alice", "30") in rows
        assert ("Bob", "25") in rows

    def test_pattern_excludes_non_matching_files(self, s3_bucket, tmp_path):
        s3_bucket.put_object(Bucket="test-bucket", Key="data/a.csv", Body=b"name,age\nAlice,30\n")
        s3_bucket.put_object(Bucket="test-bucket", Key="data/b.json", Body=b'[{"name": "Bob"}]')
        db_path = str(tmp_path / "people.db")

        Pipeline(
            source=S3GlobSource(S3GlobSourceConfig(bucket="test-bucket", prefix="data/", pattern="*.csv", **AWS_CREDS)),
            steps=[BytesToCSV()],
            sink=SQLiteSink(SQLiteSinkConfig(
                db_path=db_path,
                table_name="people",
                schema={"name": "TEXT", "age": "TEXT"},
            )),
        ).run()

        rows = fetch_rows(db_path, "people")
        assert len(rows) == 1
        assert ("Alice", "30") in rows

    def test_empty_prefix_produces_no_rows(self, s3_bucket, tmp_path):
        db_path = str(tmp_path / "empty.db")

        Pipeline(
            source=S3GlobSource(S3GlobSourceConfig(bucket="test-bucket", prefix="data/", pattern="*.csv", **AWS_CREDS)),
            steps=[BytesToCSV()],
            sink=SQLiteSink(SQLiteSinkConfig(
                db_path=db_path,
                table_name="people",
                schema={"name": "TEXT", "age": "TEXT"},
            )),
        ).run()

        assert fetch_rows(db_path, "people") == []

    @pytest.mark.integration
    def test_noaa_s3_glob_to_sqlite(self, tmp_path):
        db_path = str(tmp_path / "noaa.db")

        Pipeline(
            source=S3GlobSource(S3GlobSourceConfig(
                bucket="noaa-ghcn-pds",
                prefix="csv/by_station/ACW000",
                pattern="*.csv",
                region_name="us-east-1",
            )),
            steps=[BytesToCSV()],
            sink=SQLiteSink(SQLiteSinkConfig(
                db_path=db_path,
                table_name="observations",
                schema={
                    "ID": "TEXT",
                    "DATE": "TEXT",
                    "ELEMENT": "TEXT",
                    "DATA_VALUE": "TEXT",
                    "M_FLAG": "TEXT",
                    "Q_FLAG": "TEXT",
                    "S_FLAG": "TEXT",
                    "OBS_TIME": "TEXT",
                },
            )),
        ).run()

        rows = fetch_rows(db_path, "observations")
        assert len(rows) > 0


class TestStripeSourcePipeline:

    def _make_mock_client(self, objects: list[dict], resource_attr: str = "customers"):
        from unittest.mock import MagicMock
        stripe_objects = []
        for o in objects:
            obj = MagicMock()
            obj.to_dict.return_value = o
            stripe_objects.append(obj)

        list_result = MagicMock()
        list_result.auto_paging_iter.return_value = iter(stripe_objects)
        resource = MagicMock()
        resource.list.return_value = list_result
        v1 = MagicMock()
        setattr(v1, resource_attr, resource)
        client = MagicMock()
        client.v1 = v1
        return client

    def test_stripe_customers_to_sqlite(self, tmp_path):
        from unittest.mock import patch
        customers = [
            {"id": "cus_1", "email": "alice@example.com", "name": "Alice", "created": 1700000000},
            {"id": "cus_2", "email": "bob@example.com", "name": "Bob", "created": 1700000001},
        ]
        db_path = str(tmp_path / "customers.db")

        with patch("nexus.sources.stripe.stripe_source.stripe.StripeClient") as mock_cls:
            mock_cls.return_value = self._make_mock_client(customers)
            Pipeline(
                source=StripeSource(StripeSourceConfig(api_key="sk_test_fake", resource="Customer")),
                steps=[],
                sink=SQLiteSink(SQLiteSinkConfig(
                    db_path=db_path,
                    table_name="customers",
                    schema={"id": "TEXT", "email": "TEXT", "name": "TEXT", "created": "INTEGER"},
                )),
            ).run()

        rows = fetch_rows(db_path, "customers")
        assert len(rows) == 2
        assert ("cus_1", "alice@example.com", "Alice", 1700000000) in rows

    def test_stripe_with_select_columns(self, tmp_path):
        from unittest.mock import patch
        from nexus.steps.select_columns import SelectColumns
        customers = [
            {"id": "cus_1", "email": "alice@example.com", "name": "Alice", "created": 1700000000},
        ]
        db_path = str(tmp_path / "customers.db")

        with patch("nexus.sources.stripe.stripe_source.stripe.StripeClient") as mock_cls:
            mock_cls.return_value = self._make_mock_client(customers)
            Pipeline(
                source=StripeSource(StripeSourceConfig(api_key="sk_test_fake", resource="Customer")),
                steps=[SelectColumns(["id", "email"])],
                sink=SQLiteSink(SQLiteSinkConfig(
                    db_path=db_path,
                    table_name="customers",
                    schema={"id": "TEXT", "email": "TEXT"},
                )),
            ).run()

        rows = fetch_rows(db_path, "customers")
        assert rows == [("cus_1", "alice@example.com")]

    def test_stripe_empty_resource_produces_no_rows(self, tmp_path):
        from unittest.mock import patch
        db_path = str(tmp_path / "customers.db")

        with patch("nexus.sources.stripe.stripe_source.stripe.StripeClient") as mock_cls:
            mock_cls.return_value = self._make_mock_client([])
            Pipeline(
                source=StripeSource(StripeSourceConfig(api_key="sk_test_fake", resource="Customer")),
                steps=[],
                sink=SQLiteSink(SQLiteSinkConfig(
                    db_path=db_path,
                    table_name="customers",
                    schema={"id": "TEXT"},
                )),
            ).run()

        assert fetch_rows(db_path, "customers") == []
