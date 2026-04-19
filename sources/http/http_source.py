from collections.abc import Iterator

import httpx

from artifact import Artifact
from sources.base import Source
from sources.http.http_config import HTTPSourceConfig

class HTTPSource(Source):

    def __init__(self, config: HTTPSourceConfig):

        self.config = config

    def produce(self) -> Iterator[Artifact]:

        response = httpx.get(self.config.url)
        response.raise_for_status()
        artifact = Artifact(
                content = response.content,
                metadata = {
                    "source": "http",
                    "url": self.config.url,
                    "status_code": response.status_code
                })

        yield artifact
