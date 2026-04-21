from collections.abc import Iterator

import stripe

from nexus.artifact import Artifact
from nexus.sources.base import Source
from nexus.sources.stripe.stripe_search_config import StripeSearchSourceConfig

class StripeSearchSource(Source):

    def __init__(self, config: StripeSearchSourceConfig) -> None:

        self.config = config
        self.client = stripe.StripeClient(config.api_key)

    def _resolve_query(self) -> str:

        if isinstance(self.config.query, list):
            return f" {self.config.operator} ".join(self.config.query)

        return self.config.query

    def produce(self) -> Iterator[Artifact]:

        query = self._resolve_query()
        resource = getattr(self.client.v1, self.config.resource.lower() + "s")
        rows = [
            obj.to_dict()
            for obj in resource.search({"query": query, **self.config.params}).auto_paging_iter()
        ]

        yield Artifact(
            content = rows,
            metadata = {
                "source": "stripe",
                "resource": self.config.resource,
                "query": query,
            },
        )
