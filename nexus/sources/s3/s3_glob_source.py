from collections.abc import Iterator
from fnmatch import fnmatch

import boto3
from botocore import UNSIGNED
from botocore.config import Config

from nexus.artifact import Artifact
from nexus.sources.base import Source
from nexus.sources.s3.s3_glob_config import S3GlobSourceConfig

class S3GlobSource(Source):

    def __init__(self, config: S3GlobSourceConfig) -> None:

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

    def _list_matching_keys(self) -> list[str]:

        keys = []
        paginator = self.client.get_paginator("list_objects_v2")

        for page in paginator.paginate(Bucket = self.config.bucket, Prefix = self.config.prefix):
            for obj in page.get("Contents", []):
                key = obj["Key"]
                if fnmatch(key.split("/")[-1], self.config.pattern):
                    keys.append(key)

        return sorted(keys)

    def produce(self) -> Iterator[Artifact]:

        for key in self._list_matching_keys():

            response = self.client.get_object(Bucket = self.config.bucket, Key = key)
            content = response["Body"].read()

            yield Artifact(
                content = content,
                metadata = {
                    "source": "s3",
                    "bucket": self.config.bucket,
                    "key": key,
                },
            )
