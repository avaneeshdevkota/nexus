from collections.abc import Iterator

import boto3
from botocore import UNSIGNED
from botocore.config import Config

from nexus.artifact import Artifact
from nexus.sources.base import Source
from nexus.sources.s3.s3_config import S3SourceConfig

class S3Source(Source):

    def __init__(self, config: S3SourceConfig) -> None:

        self.config = config
        anonymous = config.aws_access_key_id is None and config.aws_secret_access_key is None
        self.client = boto3.client(
            "s3",
            aws_access_key_id = config.aws_access_key_id,
            aws_secret_access_key = config.aws_secret_access_key,
            region_name = config.region_name,
            aws_session_token = config.aws_session_token,
            config = Config(signature_version=UNSIGNED) if anonymous else None,
        )

    def produce(self) -> Iterator[Artifact]:

        response = self.client.get_object(Bucket = self.config.bucket, Key = self.config.key)
        content = response["Body"].read()

        yield Artifact(
            content = content,
            metadata = {
                "source": "s3",
                "bucket": self.config.bucket,
                "key": self.config.key,
            },
        )
