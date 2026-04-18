from abc import ABC, abstractmethod

from artifact import Artifact

class Step(ABC):

    @abstractmethod
    def transform(self, artifact: Artifact) -> Artifact:
        ...
