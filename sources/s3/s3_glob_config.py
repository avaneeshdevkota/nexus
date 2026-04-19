from dataclasses import dataclass

@dataclass
class S3GlobSourceConfig:

    bucket: str
    prefix: str
    pattern: str
    aws_access_key_id: str | None = None
    aws_secret_access_key: str | None = None
    region_name: str | None = None
    aws_session_token: str | None = None
