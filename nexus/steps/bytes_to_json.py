import json

from nexus.artifact import Artifact
from nexus.steps.base import Step

class BytesToJSON(Step):
 
    def transform(self, artifact: Artifact) -> Artifact:

        json_object = json.loads(artifact.content.decode("utf-8"))
        artifact = artifact.with_content(json_object).with_metadata({"step": "BytesToJSON"})
        return artifact
