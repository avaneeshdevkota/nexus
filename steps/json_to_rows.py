import json

from artifact import Artifact
from steps.base import Step

class JSONToRows(Step):

    column: str

    def __init__(self, column: str = "response"):

        self.column = column

    def transform(self, artifact: Artifact) -> Artifact:

        json_object = artifact.content
        rows = [{self.column: json.dumps(json_object)}]

        return artifact.with_content(rows).with_metadata({"step": "JSONToRow"})
