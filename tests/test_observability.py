import json
import logging
import sys
from collections.abc import Iterator

import pytest

from nexus.artifact import Artifact
from nexus.observability import (
    PrettyFormatter,
    RunResult,
    StructuredFormatter,
    configure_logging,
    make_run_logger,
)
from nexus.pipelines.pipeline import Pipeline
from nexus.sinks.base import Sink
from nexus.sources.base import Source
from nexus.steps.base import Step


# ---------------------------------------------------------------------------
# Helpers shared across test classes
# ---------------------------------------------------------------------------

def _make_record(
    msg: str,
    level: int = logging.INFO,
    fields: dict | None = None,
    exc_info=None,
) -> logging.LogRecord:
    record = logging.LogRecord(
        name="nexus.pipeline",
        level=level,
        pathname="",
        lineno=0,
        msg=msg,
        args=(),
        exc_info=exc_info,
    )
    if fields:
        record.fields = fields
    return record


class _CapturingHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


@pytest.fixture
def captured_logs():
    """Attach a capturing handler directly to nexus.pipeline, bypassing propagate=False."""
    handler = _CapturingHandler()
    logger = logging.getLogger("nexus.pipeline")
    prev_level = logger.level
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)
    yield handler
    logger.removeHandler(handler)
    logger.setLevel(prev_level)


class ListSource(Source):
    def __init__(self, items: list):
        self._items = items

    def produce(self) -> Iterator[Artifact]:
        for item in self._items:
            yield Artifact(content=item)


class IdentityStep(Step):
    def transform(self, artifact: Artifact) -> Artifact:
        return artifact


class DevNullSink(Sink):
    def consume(self, artifact: Artifact) -> None:
        pass


# ---------------------------------------------------------------------------
# StructuredFormatter
# ---------------------------------------------------------------------------

class TestStructuredFormatter:

    def test_output_is_valid_json(self):
        output = StructuredFormatter().format(_make_record("test"))
        json.loads(output)  # raises if invalid

    def test_required_keys_present(self):
        data = json.loads(StructuredFormatter().format(_make_record("e")))
        assert {"ts", "level", "logger", "event"} <= data.keys()

    def test_event_matches_message(self):
        data = json.loads(StructuredFormatter().format(_make_record("pipeline.start")))
        assert data["event"] == "pipeline.start"

    def test_level_matches_record(self):
        data = json.loads(StructuredFormatter().format(_make_record("e", level=logging.ERROR)))
        assert data["level"] == "ERROR"

    def test_fields_merged_into_output(self):
        record = _make_record("e", fields={"run_id": "abc123", "source": "HTTPSource"})
        data = json.loads(StructuredFormatter().format(record))
        assert data["run_id"] == "abc123"
        assert data["source"] == "HTTPSource"

    def test_no_fields_key_when_none_set(self):
        data = json.loads(StructuredFormatter().format(_make_record("e")))
        assert "fields" not in data

    def test_exc_info_included_as_string(self):
        try:
            raise ValueError("oops")
        except ValueError:
            exc = sys.exc_info()
        record = _make_record("e", exc_info=exc)
        data = json.loads(StructuredFormatter().format(record))
        assert "exc" in data
        assert "ValueError" in data["exc"]
        assert "oops" in data["exc"]

    def test_no_exc_key_without_exc_info(self):
        data = json.loads(StructuredFormatter().format(_make_record("e")))
        assert "exc" not in data


# ---------------------------------------------------------------------------
# PrettyFormatter
# ---------------------------------------------------------------------------

class TestPrettyFormatter:

    def test_event_name_in_output(self):
        output = PrettyFormatter().format(_make_record("pipeline.start"))
        assert "pipeline.start" in output

    def test_field_values_in_output(self):
        record = _make_record("e", fields={"source": "HTTPSource", "run_id": "x"})
        output = PrettyFormatter().format(record)
        assert "source=HTTPSource" in output

    def test_run_id_in_output(self):
        record = _make_record("e", fields={"run_id": "deadbeef"})
        output = PrettyFormatter().format(record)
        assert "run_id=deadbeef" in output

    def test_list_field_formatted_without_quotes(self):
        record = _make_record("e", fields={"steps": ["BytesToCSV[0]", "SelectColumns[1]"]})
        output = PrettyFormatter().format(record)
        assert "BytesToCSV[0]" in output
        assert "SelectColumns[1]" in output

    def test_dict_field_formatted_inline(self):
        record = _make_record("e", fields={"avg_step_ms": {"TagStep[0]": 1.5}})
        output = PrettyFormatter().format(record)
        assert "TagStep[0]=1.5" in output

    def test_info_label_present(self):
        output = PrettyFormatter().format(_make_record("e", level=logging.INFO))
        assert "INFO" in output

    def test_debug_label_present(self):
        output = PrettyFormatter().format(_make_record("e", level=logging.DEBUG))
        assert "DEBUG" in output

    def test_warning_label_present(self):
        output = PrettyFormatter().format(_make_record("e", level=logging.WARNING))
        assert "WARN" in output

    def test_error_label_present(self):
        output = PrettyFormatter().format(_make_record("e", level=logging.ERROR))
        assert "ERROR" in output

    def test_exc_info_appended(self):
        try:
            raise RuntimeError("boom")
        except RuntimeError:
            exc = sys.exc_info()
        record = _make_record("e", exc_info=exc)
        output = PrettyFormatter().format(record)
        assert "RuntimeError" in output
        assert "boom" in output


# ---------------------------------------------------------------------------
# make_run_logger / _RunAdapter
# ---------------------------------------------------------------------------

class TestRunAdapter:

    def test_run_id_injected_into_every_record(self, captured_logs):
        make_run_logger("test123").info("something")
        assert captured_logs.records[0].fields["run_id"] == "test123"

    def test_run_id_added_alongside_caller_fields(self, captured_logs):
        make_run_logger("abc").info("msg", extra={"fields": {"source": "HTTPSource"}})
        fields = captured_logs.records[0].fields
        assert fields["run_id"] == "abc"
        assert fields["source"] == "HTTPSource"

    def test_different_run_ids_are_independent(self, captured_logs):
        make_run_logger("aaa").info("first")
        make_run_logger("bbb").info("second")
        assert captured_logs.records[0].fields["run_id"] == "aaa"
        assert captured_logs.records[1].fields["run_id"] == "bbb"

    def test_run_id_does_not_mutate_subsequent_calls(self, captured_logs):
        log = make_run_logger("xyz")
        log.info("one")
        log.info("two")
        assert all(r.fields["run_id"] == "xyz" for r in captured_logs.records)


# ---------------------------------------------------------------------------
# configure_logging
# ---------------------------------------------------------------------------

class TestConfigureLogging:

    @pytest.fixture(autouse=True)
    def restore_nexus_logger(self):
        logger = logging.getLogger("nexus")
        saved_handlers = logger.handlers[:]
        saved_level = logger.level
        saved_propagate = logger.propagate
        yield
        logger.handlers = saved_handlers
        logger.level = saved_level
        logger.propagate = saved_propagate

    def test_attaches_handler_to_nexus_logger(self):
        logger = logging.getLogger("nexus")
        logger.handlers = []
        configure_logging()
        assert len(logger.handlers) == 1

    def test_no_duplicate_handler_on_second_call(self):
        logger = logging.getLogger("nexus")
        logger.handlers = []
        configure_logging()
        configure_logging()
        assert len(logger.handlers) == 1

    def test_pretty_true_uses_pretty_formatter(self):
        logger = logging.getLogger("nexus")
        logger.handlers = []
        configure_logging(pretty=True)
        assert isinstance(logger.handlers[0].formatter, PrettyFormatter)

    def test_pretty_false_uses_structured_formatter(self):
        logger = logging.getLogger("nexus")
        logger.handlers = []
        configure_logging(pretty=False)
        assert isinstance(logger.handlers[0].formatter, StructuredFormatter)

    def test_sets_propagate_false(self):
        configure_logging()
        assert logging.getLogger("nexus").propagate is False

    def test_respects_level_argument(self):
        logger = logging.getLogger("nexus")
        logger.handlers = []
        configure_logging(level=logging.DEBUG)
        assert logger.level == logging.DEBUG


# ---------------------------------------------------------------------------
# Pipeline observability
# ---------------------------------------------------------------------------

class TestPipelineObservability:

    def _events(self, records: list[logging.LogRecord]) -> list[str]:
        return [r.getMessage() for r in records]

    def test_pipeline_start_is_logged(self, captured_logs):
        Pipeline(ListSource([]), [], DevNullSink()).run()
        assert "pipeline.start" in self._events(captured_logs.records)

    def test_pipeline_complete_is_logged(self, captured_logs):
        Pipeline(ListSource([]), [], DevNullSink()).run()
        assert "pipeline.complete" in self._events(captured_logs.records)

    def test_all_records_share_run_id(self, captured_logs):
        Pipeline(ListSource(["a", "b"]), [], DevNullSink()).run()
        run_ids = {r.fields["run_id"] for r in captured_logs.records}
        assert len(run_ids) == 1

    def test_run_id_is_8_hex_chars(self, captured_logs):
        Pipeline(ListSource([]), [], DevNullSink()).run()
        run_id = captured_logs.records[0].fields["run_id"]
        assert len(run_id) == 8
        assert all(c in "0123456789abcdef" for c in run_id)

    def test_start_log_contains_source_name(self, captured_logs):
        Pipeline(ListSource([]), [], DevNullSink()).run()
        start = next(r for r in captured_logs.records if r.getMessage() == "pipeline.start")
        assert start.fields["source"] == "ListSource"

    def test_start_log_contains_sink_name(self, captured_logs):
        Pipeline(ListSource([]), [], DevNullSink()).run()
        start = next(r for r in captured_logs.records if r.getMessage() == "pipeline.start")
        assert start.fields["sink"] == "DevNullSink"

    def test_start_log_contains_step_keys(self, captured_logs):
        Pipeline(ListSource([]), [IdentityStep(), IdentityStep()], DevNullSink()).run()
        start = next(r for r in captured_logs.records if r.getMessage() == "pipeline.start")
        assert start.fields["steps"] == ["IdentityStep[0]", "IdentityStep[1]"]

    def test_complete_log_contains_artifact_count(self, captured_logs):
        Pipeline(ListSource(["a", "b", "c"]), [], DevNullSink()).run()
        complete = next(r for r in captured_logs.records if r.getMessage() == "pipeline.complete")
        assert complete.fields["artifacts_processed"] == 3

    def test_complete_log_contains_step_timing_keys(self, captured_logs):
        Pipeline(ListSource(["x"]), [IdentityStep()], DevNullSink()).run()
        complete = next(r for r in captured_logs.records if r.getMessage() == "pipeline.complete")
        assert "IdentityStep[0]" in complete.fields["avg_step_ms"]

    def test_complete_log_contains_duration(self, captured_logs):
        Pipeline(ListSource(["x"]), [], DevNullSink()).run()
        complete = next(r for r in captured_logs.records if r.getMessage() == "pipeline.complete")
        assert complete.fields["total_duration_ms"] >= 0

    def test_debug_logs_emitted_per_artifact(self, captured_logs):
        Pipeline(ListSource(["a", "b"]), [IdentityStep()], DevNullSink()).run()
        events = self._events(captured_logs.records)
        assert events.count("artifact.produced") == 2
        assert events.count("step.complete") == 2
        assert events.count("artifact.consumed") == 2

    def test_step_complete_log_contains_step_key(self, captured_logs):
        Pipeline(ListSource(["x"]), [IdentityStep()], DevNullSink()).run()
        step_records = [r for r in captured_logs.records if r.getMessage() == "step.complete"]
        assert step_records[0].fields["step"] == "IdentityStep[0]"

    def test_failed_step_logs_error_at_error_level(self, captured_logs):
        class BombStep(Step):
            def transform(self, artifact: Artifact) -> Artifact:
                raise RuntimeError("kaboom")

        with pytest.raises(RuntimeError):
            Pipeline(ListSource(["x"]), [BombStep()], DevNullSink()).run()

        error_records = [r for r in captured_logs.records if r.levelno == logging.ERROR]
        assert len(error_records) == 1

    def test_failed_step_log_contains_stage(self, captured_logs):
        class BombStep(Step):
            def transform(self, artifact: Artifact) -> Artifact:
                raise RuntimeError("kaboom")

        with pytest.raises(RuntimeError):
            Pipeline(ListSource(["x"]), [BombStep()], DevNullSink()).run()

        error = next(r for r in captured_logs.records if r.levelno == logging.ERROR)
        assert error.fields["stage"] == "BombStep[0]"

    def test_failed_step_log_contains_error_type(self, captured_logs):
        class BombStep(Step):
            def transform(self, artifact: Artifact) -> Artifact:
                raise RuntimeError("kaboom")

        with pytest.raises(RuntimeError):
            Pipeline(ListSource(["x"]), [BombStep()], DevNullSink()).run()

        error = next(r for r in captured_logs.records if r.levelno == logging.ERROR)
        assert error.fields["error_type"] == "RuntimeError"
        assert "kaboom" in error.fields["error"]

    def test_failed_source_logs_stage_as_source(self, captured_logs):
        class BombSource(Source):
            def produce(self) -> Iterator[Artifact]:
                raise ConnectionError("no network")
                yield  # make it a generator

        with pytest.raises(ConnectionError):
            Pipeline(BombSource(), [], DevNullSink()).run()

        error = next(r for r in captured_logs.records if r.levelno == logging.ERROR)
        assert error.fields["stage"] == "source"

    def test_failed_sink_logs_stage_as_sink(self, captured_logs):
        class BombSink(Sink):
            def consume(self, artifact: Artifact) -> None:
                raise IOError("disk full")

        with pytest.raises(IOError):
            Pipeline(ListSource(["x"]), [], BombSink()).run()

        error = next(r for r in captured_logs.records if r.levelno == logging.ERROR)
        assert error.fields["stage"] == "BombSink"

    def test_no_logs_after_failure_reraise(self, captured_logs):
        class BombStep(Step):
            def transform(self, artifact: Artifact) -> Artifact:
                raise RuntimeError("stop")

        with pytest.raises(RuntimeError):
            Pipeline(ListSource(["x", "y"]), [BombStep()], DevNullSink()).run()

        # pipeline.complete must NOT appear — run was aborted
        assert "pipeline.complete" not in self._events(captured_logs.records)
