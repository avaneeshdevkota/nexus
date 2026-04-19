from collections.abc import Sequence

from sources.base import Source
from steps.base import Step
from sinks.base import Sink

class Pipeline:

    source: Source
    steps: Sequence[Step]
    sink: Sink

    def __init__(self, source: Source, steps: Sequence[Step], sink: Sink) -> None:

        self.source = source
        self.steps = steps
        self.sink = sink

    def run(self) -> None:

        artifacts = self.source.produce()

        for artifact in artifacts:

            for step in self.steps:
                artifact = step.transform(artifact)

            self.sink.consume(artifact)
