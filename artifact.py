from typing import Any

class Artifact:

    content: Any
    metadata: dict[str, Any]

    def __init__(self, content: Any, metadata: dict[str, Any] | None = None):

        self.content = content
        self.metadata = metadata if metadata is not None else {}

    def with_content(self, content: Any):

        return Artifact(content, self.metadata)
    
    def with_metadata(self, metadata: dict[str, Any]):

        return Artifact(self.content, {**self.metadata, **metadata})

