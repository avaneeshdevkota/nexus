import csv
import io

from nexus.artifact import Artifact
from nexus.steps.base import Step

class BytesToCSV(Step):
 
    def transform(self, artifact: Artifact) -> Artifact:

        reader = csv.DictReader(io.StringIO(artifact.content.decode("utf-8")))
        rows = [dict(row) for row in reader]

        artifact = artifact.with_content(rows).with_metadata({"step": "BytesToCSV"})
        return artifact
