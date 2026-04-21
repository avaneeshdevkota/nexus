from dataclasses import dataclass

@dataclass
class MySQLSourceConfig:

    connection_string: str
    query: str
