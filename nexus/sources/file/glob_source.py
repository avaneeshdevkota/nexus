from collections.abc import Iterator
from pathlib import Path

from nexus.artifact import Artifact
from nexus.sources.base import Source
from nexus.sources.file.glob_config import GlobSourceConfig

class GlobSource(Source):

    def __init__(self, config: GlobSourceConfig):

        self.config = config

    def produce(self) -> Iterator[Artifact]:

        directory = Path(self.config.directory)
        if not directory.is_dir():
            raise FileNotFoundError(f"Directory not found: {self.config.directory}")

        paths = sorted(directory.glob(self.config.pattern))

        for path in paths:

            yield Artifact(
                content = path.read_bytes(),
                metadata = {
                    "source": "file",
                    "file_path": str(path),
                },
            )
