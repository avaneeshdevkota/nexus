from collections.abc import Iterator

from nexus.artifact import Artifact
from nexus.sources.base import Source
from nexus.sources.file.file_config import FileSourceConfig

class FileSource(Source):

    def __init__(self, config: FileSourceConfig):

        self.config = config

    def produce(self) -> Iterator[Artifact]:

        with open(self.config.file_path, "rb") as file:
            file_bytes = file.read()

        yield Artifact(
            content=file_bytes,
            metadata={
                "source": "file",
                "file_path": self.config.file_path,
            }
        )
