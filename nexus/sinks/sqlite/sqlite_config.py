from dataclasses import dataclass

@dataclass
class SQLiteSinkConfig:

    db_path: str
    table_name: str
    schema: dict[str, str]
