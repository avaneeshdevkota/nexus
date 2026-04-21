from abc import ABC, abstractmethod

from nexus.artifact import Artifact

class Sink(ABC):

    @abstractmethod
    def consume(self, artifact: Artifact) -> None:
        ...
