from dataclasses import dataclass

@dataclass
class PostgresSourceConfig:

    connection_string: str
    query: str
