from dataclasses import dataclass

@dataclass
class S3SourceConfig:

    bucket: str
    key: str
    aws_access_key_id: str | None = None
    aws_secret_access_key: str | None = None
    region_name: str | None = None
    aws_session_token: str | None = None
