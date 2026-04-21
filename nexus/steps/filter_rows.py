from typing import Any, Callable

from nexus.artifact import Artifact
from nexus.steps.base import Step

class FilterRows(Step):

    predicate: Callable[[dict[str, Any]], bool]

    def __init__(self, predicate: Callable[[dict[str, Any]], bool]) -> None:

        self.predicate = predicate

    def transform(self, artifact: Artifact) -> Artifact:

        rows = [row for row in artifact.content if self.predicate(row)]
        return artifact.with_content(rows).with_metadata({"step": "FilterRows"})
