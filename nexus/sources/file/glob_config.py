from dataclasses import dataclass

@dataclass
class GlobSourceConfig:

    directory: str
    pattern: str
