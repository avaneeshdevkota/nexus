from abc import ABC, abstractmethod
from collections.abc import Iterator

from nexus.artifact import Artifact

class Source(ABC):

    @abstractmethod
    def produce(self) -> Iterator[Artifact]:
        ...
