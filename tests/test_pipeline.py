import pytest
from collections.abc import Iterator
from nexus.artifact import Artifact
from nexus.sources.base import Source
from nexus.steps.base import Step
from nexus.sinks.base import Sink
from nexus.pipelines.pipeline import Pipeline

class ListSource(Source):
    def __init__(self, contents: list):
        self._contents = contents

    def produce(self) -> Iterator[Artifact]:
        for item in self._contents:
            yield Artifact(content=item)

class CaptureSink(Sink):
    def __init__(self):
        self.received: list[Artifact] = []

    def consume(self, artifact: Artifact) -> None:
        self.received.append(artifact)

class IdentityStep(Step):
    def transform(self, artifact: Artifact) -> Artifact:
        return artifact

class AppendStep(Step):
    def __init__(self, suffix: str):
        self._suffix = suffix

    def transform(self, artifact: Artifact) -> Artifact:
        return artifact.with_content(artifact.content + self._suffix)

class MetadataStep(Step):
    def __init__(self, key: str, value):
        self._key = key
        self._value = value

    def transform(self, artifact: Artifact) -> Artifact:
        return artifact.with_metadata({self._key: self._value})

class TestPipelineConstruction:

    def test_stores_source(self):
        source = ListSource(["a"])
        sink = CaptureSink()
        p = Pipeline(source=source, steps=[], sink=sink)
        assert p.source is source

    def test_stores_steps(self):
        source = ListSource(["a"])
        sink = CaptureSink()
        steps = [IdentityStep()]
        p = Pipeline(source=source, steps=steps, sink=sink)
        assert p.steps is steps

    def test_stores_sink(self):
        source = ListSource(["a"])
        sink = CaptureSink()
        p = Pipeline(source=source, steps=[], sink=sink)
        assert p.sink is sink

class TestPipelineRun:

    def test_empty_source_produces_nothing(self):
        sink = CaptureSink()
        Pipeline(source=ListSource([]), steps=[], sink=sink).run()
        assert sink.received == []

    def test_single_artifact_no_steps_reaches_sink(self):
        sink = CaptureSink()
        Pipeline(source=ListSource(["hello"]), steps=[], sink=sink).run()
        assert len(sink.received) == 1
        assert sink.received[0].content == "hello"

    def test_multiple_artifacts_all_reach_sink(self):
        sink = CaptureSink()
        Pipeline(source=ListSource(["a", "b", "c"]), steps=[], sink=sink).run()
        assert [a.content for a in sink.received] == ["a", "b", "c"]

    def test_single_step_is_applied(self):
        sink = CaptureSink()
        Pipeline(
            source=ListSource(["hello"]),
            steps=[AppendStep("!")],
            sink=sink,
        ).run()
        assert sink.received[0].content == "hello!"

    def test_steps_are_applied_in_order(self):
        sink = CaptureSink()
        Pipeline(
            source=ListSource(["x"]),
            steps=[AppendStep("1"), AppendStep("2"), AppendStep("3")],
            sink=sink,
        ).run()
        assert sink.received[0].content == "x123"

    def test_each_artifact_passes_through_all_steps(self):
        sink = CaptureSink()
        Pipeline(
            source=ListSource(["a", "b"]),
            steps=[AppendStep("!")],
            sink=sink,
        ).run()
        assert sink.received[0].content == "a!"
        assert sink.received[1].content == "b!"

    def test_step_can_modify_metadata(self):
        sink = CaptureSink()
        Pipeline(
            source=ListSource(["x"]),
            steps=[MetadataStep("processed", True)],
            sink=sink,
        ).run()
        assert sink.received[0].metadata["processed"] is True

    def test_steps_accumulate_metadata(self):
        sink = CaptureSink()
        Pipeline(
            source=ListSource(["x"]),
            steps=[MetadataStep("a", 1), MetadataStep("b", 2)],
            sink=sink,
        ).run()
        assert sink.received[0].metadata == {"a": 1, "b": 2}

    def test_original_artifact_from_source_is_not_mutated(self):
        captured_from_source = []

        class TrackingSource(Source):
            def produce(self) -> Iterator[Artifact]:
                a = Artifact(content="original")
                captured_from_source.append(a)
                yield a

        sink = CaptureSink()
        Pipeline(
            source=TrackingSource(),
            steps=[AppendStep("!")],
            sink=sink,
        ).run()

        assert captured_from_source[0].content == "original"
        assert sink.received[0].content == "original!"

    def test_run_returns_none(self):
        sink = CaptureSink()
        result = Pipeline(source=ListSource([]), steps=[], sink=sink).run()
        assert result is None

    def test_sink_receives_artifacts_in_source_order(self):
        sink = CaptureSink()
        Pipeline(source=ListSource([1, 2, 3, 4, 5]), steps=[], sink=sink).run()
        assert [a.content for a in sink.received] == [1, 2, 3, 4, 5]

    def test_identity_step_does_not_alter_artifact(self):
        sink = CaptureSink()
        Pipeline(
            source=ListSource(["unchanged"]),
            steps=[IdentityStep()],
            sink=sink,
        ).run()
        assert sink.received[0].content == "unchanged"
        assert sink.received[0].metadata == {}
