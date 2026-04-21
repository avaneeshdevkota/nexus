from nexus.artifact import Artifact
from nexus.steps.base import Step

class RenameColumns(Step):

    def __init__(self, mapping: dict[str, str]) -> None:

        self.mapping = mapping

    def transform(self, artifact: Artifact) -> Artifact:

        rows = [
            {self.mapping.get(k, k): v for k, v in row.items()}
            for row in artifact.content
        ]

        return artifact.with_content(rows).with_metadata({"step": "RenameColumns"})
