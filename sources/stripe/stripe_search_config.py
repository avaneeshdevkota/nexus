from dataclasses import dataclass, field
from typing import Any, Literal

@dataclass
class StripeSearchSourceConfig:

    api_key: str
    resource: str
    query: str | list[str]
    operator: Literal["AND", "OR"] = "AND"
    params: dict[str, Any] = field(default_factory = dict)
