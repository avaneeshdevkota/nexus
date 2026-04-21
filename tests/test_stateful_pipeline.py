import pytest
from collections.abc import Iterator
from unittest.mock import MagicMock, call

from nexus.artifact import Artifact
from nexus.pipelines.pipeline import Pipeline
from nexus.pipelines.stateful_pipeline import StatefulPipeline
from nexus.sources.base import Source
from nexus.sinks.base import Sink


class ListSource(Source):
    def __init__(self, rows: list, since=None):
        self._rows = [r for r in rows if since is None or r["created"] > since]

    def produce(self) -> Iterator[Artifact]:
        yield Artifact(content=self._rows)


class CaptureSink(Sink):
    def __init__(self):
        self.received: list[Artifact] = []

    def consume(self, artifact: Artifact) -> None:
        self.received.append(artifact)


class TestStatefulPipelineOrchestration:

    def test_get_state_called_on_run(self):
        get_state = MagicMock(return_value=None)
        sink = CaptureSink()

        StatefulPipeline(
            build_pipeline=lambda since: Pipeline(source=ListSource([]), steps=[], sink=sink),
            get_state=get_state,
            save_state=MagicMock(),
            advance_state=lambda: None,
        ).run()

        get_state.assert_called_once()

    def test_checkpoint_passed_to_build_pipeline(self):
        build_pipeline = MagicMock(return_value=Pipeline(source=ListSource([]), steps=[], sink=CaptureSink()))
        get_state = MagicMock(return_value=42)

        StatefulPipeline(
            build_pipeline=build_pipeline,
            get_state=get_state,
            save_state=MagicMock(),
            advance_state=lambda: None,
        ).run()

        build_pipeline.assert_called_once_with(42)

    def test_none_checkpoint_on_first_run(self):
        build_pipeline = MagicMock(return_value=Pipeline(source=ListSource([]), steps=[], sink=CaptureSink()))

        StatefulPipeline(
            build_pipeline=build_pipeline,
            get_state=lambda: None,
            save_state=MagicMock(),
            advance_state=lambda: None,
        ).run()

        build_pipeline.assert_called_once_with(None)

    def test_advance_state_called_after_pipeline_run(self):
        run_order = []

        sink = CaptureSink()

        class TrackingSource(Source):
            def produce(self) -> Iterator[Artifact]:
                run_order.append("pipeline")
                yield Artifact(content=[])

        advance_state = MagicMock(side_effect=lambda: run_order.append("advance") or 99)

        StatefulPipeline(
            build_pipeline=lambda since: Pipeline(source=TrackingSource(), steps=[], sink=sink),
            get_state=lambda: None,
            save_state=MagicMock(),
            advance_state=advance_state,
        ).run()

        assert run_order == ["pipeline", "advance"]

    def test_save_state_called_with_advance_state_result(self):
        save_state = MagicMock()

        StatefulPipeline(
            build_pipeline=lambda since: Pipeline(source=ListSource([]), steps=[], sink=CaptureSink()),
            get_state=lambda: None,
            save_state=save_state,
            advance_state=lambda: 1234567890,
        ).run()

        save_state.assert_called_once_with(1234567890)

    def test_second_run_uses_saved_checkpoint(self):
        saved = {}
        build_pipeline = MagicMock(return_value=Pipeline(source=ListSource([]), steps=[], sink=CaptureSink()))

        sp = StatefulPipeline(
            build_pipeline=build_pipeline,
            get_state=lambda: saved.get("cursor"),
            save_state=lambda v: saved.update({"cursor": v}),
            advance_state=lambda: 999,
        )

        sp.run()
        build_pipeline.return_value = Pipeline(source=ListSource([]), steps=[], sink=CaptureSink())
        sp.run()

        assert build_pipeline.call_args_list == [call(None), call(999)]


class TestStatefulPipelineE2E:

    def test_incremental_load_skips_old_rows(self, tmp_path):
        all_rows = [
            {"id": 1, "created": 100},
            {"id": 2, "created": 200},
            {"id": 3, "created": 300},
        ]
        state_file = tmp_path / "state.json"
        sink = CaptureSink()

        def get_state():
            import json
            if not state_file.exists():
                return None
            return json.loads(state_file.read_text()).get("cursor")

        def save_state(value):
            import json
            state_file.write_text(json.dumps({"cursor": value}))

        def make_pipeline(since):
            return Pipeline(
                source=ListSource(all_rows, since=since),
                steps=[],
                sink=sink,
            )

        sp = StatefulPipeline(
            build_pipeline=make_pipeline,
            get_state=get_state,
            save_state=save_state,
            advance_state=lambda: max((r["created"] for r in sink.received[-1].content), default=None) if sink.received else None,
        )

        sp.run()
        assert sink.received[-1].content == all_rows

        sp.run()
        assert sink.received[-1].content == []

    def test_incremental_load_picks_up_new_rows(self, tmp_path):
        batches = [
            [{"id": 1, "created": 100}, {"id": 2, "created": 200}],
            [{"id": 3, "created": 300}],
        ]
        state_file = tmp_path / "state.json"
        sink = CaptureSink()
        batch_iter = iter(batches)

        def get_state():
            import json
            if not state_file.exists():
                return None
            return json.loads(state_file.read_text()).get("cursor")

        def save_state(value):
            import json
            state_file.write_text(json.dumps({"cursor": value}))

        class BatchSource(Source):
            def __init__(self, rows):
                self._rows = rows
            def produce(self) -> Iterator[Artifact]:
                yield Artifact(content=self._rows)

        sp = StatefulPipeline(
            build_pipeline=lambda since: Pipeline(source=BatchSource(next(batch_iter)), steps=[], sink=sink),
            get_state=get_state,
            save_state=save_state,
            advance_state=lambda: max(r["created"] for r in sink.received[-1].content),
        )

        sp.run()
        assert sink.received[-1].content == [{"id": 1, "created": 100}, {"id": 2, "created": 200}]

        sp.run()
        assert sink.received[-1].content == [{"id": 3, "created": 300}]
