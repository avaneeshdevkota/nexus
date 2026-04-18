from abc import ABC, abstractmethod

from artifact import Artifact

class Sink(ABC):

    @abstractmethod
    def consume(self, artifact: Artifact) -> None:
        ...
