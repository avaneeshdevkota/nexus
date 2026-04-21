from collections.abc import Iterator

import stripe

from nexus.artifact import Artifact
from nexus.sources.base import Source
from nexus.sources.stripe.stripe_config import StripeSourceConfig

class StripeSource(Source):

    def __init__(self, config: StripeSourceConfig) -> None:

        self.config = config
        self.client = stripe.StripeClient(config.api_key)

    def produce(self) -> Iterator[Artifact]:

        resource = getattr(self.client.v1, self.config.resource.lower() + "s")
        rows = [obj.to_dict() for obj in resource.list(self.config.params).auto_paging_iter()]

        yield Artifact(
            content = rows,
            metadata = {
                "source": "stripe",
                "resource": self.config.resource,
            },
        )
