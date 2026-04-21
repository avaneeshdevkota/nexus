import pytest
from collections.abc import Iterator
from nexus.artifact import Artifact
from nexus.sources.base import Source
from nexus.steps.base import Step
from nexus.sinks.base import Sink

class TestSourceABC:

    def test_cannot_instantiate_source_directly(self):
        with pytest.raises(TypeError):
            Source()  # type: ignore

    def test_subclass_without_produce_cannot_be_instantiated(self):
        class IncompleteSource(Source):
            pass
        with pytest.raises(TypeError):
            IncompleteSource()

    def test_subclass_with_produce_can_be_instantiated(self):
        class ConcreteSource(Source):
            def produce(self) -> Iterator[Artifact]:
                yield Artifact(content="x")
        source = ConcreteSource()
        assert source is not None

    def test_produce_returns_iterator(self):
        class ConcreteSource(Source):
            def produce(self) -> Iterator[Artifact]:
                yield Artifact(content="x")
        source = ConcreteSource()
        result = source.produce()
        assert hasattr(result, "__iter__")
        assert hasattr(result, "__next__")

    def test_produce_yields_artifacts(self):
        class ConcreteSource(Source):
            def produce(self) -> Iterator[Artifact]:
                yield Artifact(content="a")
                yield Artifact(content="b")
        artifacts = list(ConcreteSource().produce())
        assert len(artifacts) == 2
        assert artifacts[0].content == "a"
        assert artifacts[1].content == "b"

    def test_produce_can_yield_nothing(self):
        class EmptySource(Source):
            def produce(self) -> Iterator[Artifact]:
                return
                yield
        artifacts = list(EmptySource().produce())
        assert artifacts == []

class TestStepABC:

    def test_cannot_instantiate_step_directly(self):
        with pytest.raises(TypeError):
            Step()  # type: ignore

    def test_subclass_without_transform_cannot_be_instantiated(self):
        class IncompleteStep(Step):
            pass
        with pytest.raises(TypeError):
            IncompleteStep()

    def test_subclass_with_transform_can_be_instantiated(self):
        class ConcreteStep(Step):
            def transform(self, artifact: Artifact) -> Artifact:
                return artifact
        step = ConcreteStep()
        assert step is not None

    def test_transform_receives_artifact_and_returns_artifact(self):
        class IdentityStep(Step):
            def transform(self, artifact: Artifact) -> Artifact:
                return artifact
        a = Artifact(content="x")
        result = IdentityStep().transform(a)
        assert result is a

    def test_transform_can_return_new_artifact(self):
        class UpperStep(Step):
            def transform(self, artifact: Artifact) -> Artifact:
                return artifact.with_content(artifact.content.upper())
        a = Artifact(content="hello")
        result = UpperStep().transform(a)
        assert result.content == "HELLO"
        assert a.content == "hello"

class TestSinkABC:

    def test_cannot_instantiate_sink_directly(self):
        with pytest.raises(TypeError):
            Sink()  # type: ignore

    def test_subclass_without_consume_cannot_be_instantiated(self):
        class IncompleteSink(Sink):
            pass
        with pytest.raises(TypeError):
            IncompleteSink()

    def test_subclass_with_consume_can_be_instantiated(self):
        class ConcreteSink(Sink):
            def consume(self, artifact: Artifact) -> None:
                pass
        sink = ConcreteSink()
        assert sink is not None

    def test_consume_receives_artifact(self):
        received = []
        class CaptureSink(Sink):
            def consume(self, artifact: Artifact) -> None:
                received.append(artifact)
        a = Artifact(content="x")
        CaptureSink().consume(a)
        assert received == [a]

    def test_consume_returns_none(self):
        class ConcreteSink(Sink):
            def consume(self, artifact: Artifact) -> None:
                pass
        result = ConcreteSink().consume(Artifact(content="x"))
        assert result is None
