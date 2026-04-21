import sqlite3

from nexus.artifact import Artifact

from nexus.sinks.base import Sink
from nexus.sinks.sqlite.sqlite_config import SQLiteSinkConfig

class SQLiteSink(Sink):

    def __init__(self, config: SQLiteSinkConfig):

        self.config = config
        self.conn = sqlite3.connect(self.config.db_path)
        self._create_table_if_not_exists()

    def _create_table_if_not_exists(self):

        column_definitions = ','.join(
            [f'{column} {datatype}' for column, datatype in self.config.schema.items()]
        )

        create_table_query = f"CREATE TABLE IF NOT EXISTS {self.config.table_name} ({column_definitions})"

        with self.conn as conn:
            cursor = conn.cursor()
            cursor.execute(create_table_query)

    def _insert_rows_into_table(self, rows: list[dict[str, str]]):

        columns = list(self.config.schema.keys())
        placeholder_columns = [f':{column}' for column in columns]

        column_names = f"({','.join(columns)})"
        placeholder_column_names = f"({','.join(placeholder_columns)})"

        insert_query = f"INSERT INTO {self.config.table_name} {column_names} VALUES {placeholder_column_names}"

        with self.conn as conn:
            cursor = conn.cursor()
            cursor.executemany(insert_query, rows)

    def consume(self, artifact: Artifact) -> None:

        if (
            not isinstance(artifact.content, list) or 
            not all(isinstance(row, dict) for row in artifact.content)
        ):

            raise TypeError(
                f"SQLiteSink expects artifact content: list of dicts, got {type(artifact.content).__name__}"
            )

        rows = artifact.content
        self._insert_rows_into_table(rows)
