import pytest
import boto3
from moto import mock_aws

from nexus.artifact import Artifact
from nexus.sources.s3.s3_config import S3SourceConfig
from nexus.sources.s3.s3_source import S3Source

AWS_ACCESS_KEY_ID = "testing"
AWS_SECRET_ACCESS_KEY = "testing"
REGION = "us-east-1"
BUCKET = "test-bucket"
KEY = "data/people.csv"
CSV_BYTES = b"name,age\nAlice,30\nBob,25\n"


def make_config(key: str = KEY) -> S3SourceConfig:
    return S3SourceConfig(
        bucket=BUCKET,
        key=key,
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
        region_name=REGION,
    )


@pytest.fixture
def s3(monkeypatch):
    with mock_aws():
        client = boto3.client(
            "s3",
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=REGION,
        )
        client.create_bucket(Bucket=BUCKET)
        yield client


def put_object(s3, key: str = KEY, content: bytes = CSV_BYTES) -> None:
    s3.put_object(Bucket=BUCKET, Key=key, Body=content)


class TestS3SourceProduces:

    def test_yields_one_artifact(self, s3):
        put_object(s3)
        artifacts = list(S3Source(make_config()).produce())
        assert len(artifacts) == 1

    def test_artifact_content_matches_object(self, s3):
        put_object(s3)
        artifact = next(S3Source(make_config()).produce())
        assert artifact.content == CSV_BYTES

    def test_artifact_is_artifact_instance(self, s3):
        put_object(s3)
        artifact = next(S3Source(make_config()).produce())
        assert isinstance(artifact, Artifact)

    def test_metadata_source_is_s3(self, s3):
        put_object(s3)
        artifact = next(S3Source(make_config()).produce())
        assert artifact.metadata["source"] == "s3"

    def test_metadata_contains_bucket(self, s3):
        put_object(s3)
        artifact = next(S3Source(make_config()).produce())
        assert artifact.metadata["bucket"] == BUCKET

    def test_metadata_contains_key(self, s3):
        put_object(s3)
        artifact = next(S3Source(make_config()).produce())
        assert artifact.metadata["key"] == KEY

    def test_binary_content_preserved(self, s3):
        binary = b"\x00\x01\x02\x03"
        put_object(s3, content=binary)
        artifact = next(S3Source(make_config()).produce())
        assert artifact.content == binary

    def test_empty_object_yields_empty_bytes(self, s3):
        put_object(s3, content=b"")
        artifact = next(S3Source(make_config()).produce())
        assert artifact.content == b""

    def test_nested_key_path(self, s3):
        nested_key = "a/b/c/data.csv"
        put_object(s3, key=nested_key)
        artifact = next(S3Source(make_config(key=nested_key)).produce())
        assert artifact.metadata["key"] == nested_key
        assert artifact.content == CSV_BYTES

    def test_json_object(self, s3):
        json_bytes = b'[{"id": 1}, {"id": 2}]'
        put_object(s3, content=json_bytes)
        artifact = next(S3Source(make_config()).produce())
        assert artifact.content == json_bytes


class TestS3SourceErrors:

    def test_missing_key_raises(self, s3):
        from botocore.exceptions import ClientError
        with pytest.raises(ClientError):
            list(S3Source(make_config(key="nonexistent.csv")).produce())

    def test_missing_bucket_raises(self, s3):
        from botocore.exceptions import ClientError
        config = S3SourceConfig(
            bucket="nonexistent-bucket",
            key=KEY,
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=REGION,
        )
        with pytest.raises(ClientError):
            list(S3Source(config).produce())
