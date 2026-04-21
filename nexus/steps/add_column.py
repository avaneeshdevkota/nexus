from typing import Any, Callable

from nexus.artifact import Artifact
from nexus.steps.base import Step

class AddColumn(Step):

    def __init__(self, name: str, fn: Callable[[dict], Any]) -> None:

        self.name = name
        self.fn = fn

    def transform(self, artifact: Artifact) -> Artifact:

        rows = [
            {**row, self.name: self.fn(row)} 
            for row in artifact.content
        ]

        return artifact.with_content(rows).with_metadata({"step": "AddColumn"})
