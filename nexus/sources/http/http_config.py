from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx

@dataclass
class PaginationConfig:

    get_params: Callable[[httpx.Response | None], dict[str, Any]]
    has_more: Callable[[httpx.Response], bool]
    is_empty: Callable[[httpx.Response], bool] | None = None

@dataclass
class HTTPSourceConfig:

    url: str
    headers: dict[str, str] | None = None
    params: dict[str, Any] | None = None
    pagination: PaginationConfig | None = None
