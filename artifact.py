from __future__ import annotations
from typing import Any

class Artifact:

    content: Any
    metadata: dict[str, Any]

    def __init__(self, content: Any, metadata: dict[str, Any] | None = None) -> None:

        self.content = content
        self.metadata = metadata if metadata is not None else {}

    def with_content(self, content: Any) -> Artifact:

        return Artifact(content, {**self.metadata})
    
    def with_metadata(self, metadata: dict[str, Any]) -> Artifact:

        return Artifact(self.content, {**self.metadata, **metadata})
