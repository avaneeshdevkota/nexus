from collections.abc import Iterator
from typing import LiteralString, cast

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

from nexus.artifact import Artifact
from nexus.sources.base import Source
from nexus.sources.postgres.postgres_config import PostgresSourceConfig

class PostgresSource(Source):

    def __init__(self, config: PostgresSourceConfig) -> None:
        self.config = config

    def produce(self) -> Iterator[Artifact]:

        with psycopg.connect(self.config.connection_string) as conn:

            with conn.cursor(row_factory = dict_row) as cursor:

                cursor.execute(sql.SQL(cast(LiteralString, self.config.query)))
                rows = cursor.fetchall()

        yield Artifact(
            content = rows,
            metadata = {
                "source": "postgres",
                "query": self.config.query,
            },
        )
