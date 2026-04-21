from dataclasses import dataclass
from typing import Literal

@dataclass
class FileSinkConfig:

    file_path: str
    format: Literal["csv", "json"]
