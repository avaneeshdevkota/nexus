from dataclasses import dataclass, field
from typing import Any

@dataclass
class StripeSourceConfig:

    api_key: str
    resource: str
    params: dict[str, Any] = field(default_factory = dict)
