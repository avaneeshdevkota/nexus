import pytest
import boto3
from moto import mock_aws

from nexus.artifact import Artifact
from nexus.sources.s3.s3_glob_config import S3GlobSourceConfig
from nexus.sources.s3.s3_glob_source import S3GlobSource

AWS_ACCESS_KEY_ID = "testing"
AWS_SECRET_ACCESS_KEY = "testing"
REGION = "us-east-1"
BUCKET = "test-bucket"

CSV_A = b"name,age\nAlice,30\n"
CSV_B = b"name,age\nBob,25\n"
CSV_C = b"name,age\nCarol,35\n"


def make_config(prefix: str = "data/", pattern: str = "*.csv") -> S3GlobSourceConfig:
    return S3GlobSourceConfig(
        bucket=BUCKET,
        prefix=prefix,
        pattern=pattern,
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
        region_name=REGION,
    )


@pytest.fixture
def s3():
    with mock_aws():
        client = boto3.client(
            "s3",
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=REGION,
        )
        client.create_bucket(Bucket=BUCKET)
        yield client


class TestS3GlobSourceProduces:

    def test_yields_one_artifact_per_matching_key(self, s3):
        s3.put_object(Bucket=BUCKET, Key="data/a.csv", Body=CSV_A)
        s3.put_object(Bucket=BUCKET, Key="data/b.csv", Body=CSV_B)
        artifacts = list(S3GlobSource(make_config()).produce())
        assert len(artifacts) == 2

    def test_artifact_contents_match_objects(self, s3):
        s3.put_object(Bucket=BUCKET, Key="data/a.csv", Body=CSV_A)
        s3.put_object(Bucket=BUCKET, Key="data/b.csv", Body=CSV_B)
        artifacts = list(S3GlobSource(make_config()).produce())
        contents = {a.content for a in artifacts}
        assert CSV_A in contents
        assert CSV_B in contents

    def test_artifacts_are_sorted_by_key(self, s3):
        s3.put_object(Bucket=BUCKET, Key="data/c.csv", Body=CSV_C)
        s3.put_object(Bucket=BUCKET, Key="data/a.csv", Body=CSV_A)
        s3.put_object(Bucket=BUCKET, Key="data/b.csv", Body=CSV_B)
        artifacts = list(S3GlobSource(make_config()).produce())
        keys = [a.metadata["key"] for a in artifacts]
        assert keys == sorted(keys)

    def test_metadata_source_is_s3(self, s3):
        s3.put_object(Bucket=BUCKET, Key="data/a.csv", Body=CSV_A)
        artifact = next(S3GlobSource(make_config()).produce())
        assert artifact.metadata["source"] == "s3"

    def test_metadata_contains_bucket(self, s3):
        s3.put_object(Bucket=BUCKET, Key="data/a.csv", Body=CSV_A)
        artifact = next(S3GlobSource(make_config()).produce())
        assert artifact.metadata["bucket"] == BUCKET

    def test_metadata_contains_key(self, s3):
        s3.put_object(Bucket=BUCKET, Key="data/a.csv", Body=CSV_A)
        artifact = next(S3GlobSource(make_config()).produce())
        assert artifact.metadata["key"] == "data/a.csv"

    def test_pattern_filters_non_matching_files(self, s3):
        s3.put_object(Bucket=BUCKET, Key="data/a.csv", Body=CSV_A)
        s3.put_object(Bucket=BUCKET, Key="data/b.json", Body=b"{}")
        artifacts = list(S3GlobSource(make_config(pattern="*.csv")).produce())
        assert len(artifacts) == 1
        assert artifacts[0].metadata["key"] == "data/a.csv"

    def test_prefix_filters_other_directories(self, s3):
        s3.put_object(Bucket=BUCKET, Key="data/a.csv", Body=CSV_A)
        s3.put_object(Bucket=BUCKET, Key="other/b.csv", Body=CSV_B)
        artifacts = list(S3GlobSource(make_config(prefix="data/")).produce())
        assert len(artifacts) == 1
        assert artifacts[0].metadata["key"] == "data/a.csv"

    def test_empty_prefix_matches_all_keys(self, s3):
        s3.put_object(Bucket=BUCKET, Key="x/a.csv", Body=CSV_A)
        s3.put_object(Bucket=BUCKET, Key="y/b.csv", Body=CSV_B)
        artifacts = list(S3GlobSource(make_config(prefix="")).produce())
        assert len(artifacts) == 2

    def test_no_matching_keys_yields_nothing(self, s3):
        s3.put_object(Bucket=BUCKET, Key="data/a.json", Body=b"{}")
        artifacts = list(S3GlobSource(make_config(pattern="*.csv")).produce())
        assert artifacts == []

    def test_empty_prefix_no_objects_yields_nothing(self, s3):
        artifacts = list(S3GlobSource(make_config()).produce())
        assert artifacts == []

    def test_each_artifact_is_artifact_instance(self, s3):
        s3.put_object(Bucket=BUCKET, Key="data/a.csv", Body=CSV_A)
        artifact = next(S3GlobSource(make_config()).produce())
        assert isinstance(artifact, Artifact)

    def test_wildcard_pattern_matches_all_files(self, s3):
        s3.put_object(Bucket=BUCKET, Key="data/a.csv", Body=CSV_A)
        s3.put_object(Bucket=BUCKET, Key="data/b.json", Body=b"{}")
        artifacts = list(S3GlobSource(make_config(pattern="*")).produce())
        assert len(artifacts) == 2
