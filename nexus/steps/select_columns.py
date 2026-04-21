from nexus.artifact import Artifact
from nexus.steps.base import Step

class SelectColumns(Step):

    columns: list[str]

    def __init__(self, columns: list[str]) -> None:

        self.columns = columns

    def transform(self, artifact: Artifact) -> Artifact:

        rows = [{col: row[col] for col in self.columns if col in row} for row in artifact.content]
        return artifact.with_content(rows).with_metadata({"step": "SelectColumns"})
