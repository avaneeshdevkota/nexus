import csv
import json

from nexus.artifact import Artifact
from nexus.sinks.base import Sink
from nexus.sinks.file.file_config import FileSinkConfig

class FileSink(Sink):

    def __init__(self, config: FileSinkConfig) -> None:

        self.config = config

    def _write_csv(self, rows: list[dict]) -> None:

        fieldnames = list(rows[0].keys())

        with open(self.config.file_path, "w", newline = "") as f:

            writer = csv.DictWriter(f, fieldnames = fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    def _write_json(self, rows: list[dict]) -> None:

        with open(self.config.file_path, "w") as f:
            json.dump(rows, f, indent=2)

    def consume(self, artifact: Artifact) -> None:

        if (
            not isinstance(artifact.content, list) or
            not all(isinstance(row, dict) for row in artifact.content)
        ):
            raise TypeError(
                f"FileSink expects artifact content: list of dicts, got {type(artifact.content).__name__}"
            )

        rows = artifact.content

        if not rows:
            return

        if self.config.format == "csv":
            self._write_csv(rows)

        else:
            self._write_json(rows)
