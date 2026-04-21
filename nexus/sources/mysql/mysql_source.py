from collections.abc import Iterator
from urllib.parse import urlparse

import pymysql
import pymysql.cursors

from nexus.artifact import Artifact
from nexus.sources.base import Source
from nexus.sources.mysql.mysql_config import MySQLSourceConfig


class MySQLSource(Source):

    def __init__(self, config: MySQLSourceConfig) -> None:
        self.config = config

    def produce(self) -> Iterator[Artifact]:

        url = urlparse(self.config.connection_string)

        conn = pymysql.connect(
            host = url.hostname,
            port = url.port or 3306,
            user = url.username,
            password = url.password,
            database = url.path.lstrip("/"),
            cursorclass = pymysql.cursors.DictCursor,
        )

        try:
            with conn.cursor() as cursor:
                cursor.execute(self.config.query)
                rows = cursor.fetchall()
        finally:
            conn.close()

        yield Artifact(
            content = list(rows),
            metadata = {
                "source": "mysql",
                "query": self.config.query,
            },
        )
