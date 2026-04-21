from typing import Any

from nexus.artifact import Artifact
from nexus.steps.base import Step

class CastTypes(Step):

    schema: dict[str, type]

    def __init__(self, schema: dict[str, type]) -> None:

        self.schema = schema

    def _cast(self, value: Any, to_type: type) -> Any:

        try:
            return to_type(value)

        except (ValueError, TypeError):
            return value

    def _cast_row(self, row: dict[str, Any]) -> dict[str, Any]:

        return {
            key: self._cast(value, self.schema[key]) if key in self.schema else value
            for key, value in row.items()
        }

    def transform(self, artifact: Artifact) -> Artifact:

        rows = [self._cast_row(row) for row in artifact.content]
        return artifact.with_content(rows).with_metadata({"step": "CastTypes"})
