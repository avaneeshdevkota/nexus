from abc import ABC, abstractmethod

from nexus.artifact import Artifact

class Step(ABC):

    @abstractmethod
    def transform(self, artifact: Artifact) -> Artifact:
        ...
