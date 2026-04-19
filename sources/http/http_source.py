from collections.abc import Iterator

import httpx

from artifact import Artifact
from sources.base import Source
from sources.http.http_config import HTTPSourceConfig

class HTTPSource(Source):

    def __init__(self, config: HTTPSourceConfig):

        self.config = config

    def produce(self) -> Iterator[Artifact]:

        response = None

        while True:

            params = self.config.pagination.get_params(response) if self.config.pagination else {}
            response = httpx.get(self.config.url, params = params)
            response.raise_for_status()

            pagination = self.config.pagination
            if not pagination or not pagination.is_empty or not pagination.is_empty(response):
                yield Artifact(
                    content=response.content,
                    metadata={
                        "source": "http",
                        "url": self.config.url,
                        "status_code": response.status_code,
                    },
                )

            if not self.config.pagination or not self.config.pagination.has_more(response):
                break
