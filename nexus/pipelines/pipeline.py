import time
import uuid
from collections.abc import Sequence

from nexus.observability import RunResult, make_run_logger
from nexus.sinks.base import Sink
from nexus.sources.base import Source
from nexus.steps.base import Step

class Pipeline:

    source: Source
    steps: Sequence[Step]
    sink: Sink

    def __init__(self, source: Source, steps: Sequence[Step], sink: Sink) -> None:

        self.source = source
        self.steps = steps
        self.sink = sink

    def run(self) -> RunResult:

        run_id = uuid.uuid4().hex[:8]
        log = make_run_logger(run_id)

        source_name = type(self.source).__name__
        step_keys = [f"{type(s).__name__}[{i}]" for i, s in enumerate(self.steps)]
        sink_name = type(self.sink).__name__

        log.info("pipeline.start", extra={"fields": {
            "source": source_name,
            "steps": step_keys,
            "sink": sink_name,
        }})

        t_start = time.monotonic()
        artifacts_processed = 0
        step_timings: dict[str, list[float]] = {key: [] for key in step_keys}
        stage = "source"

        try:

            for artifact in self.source.produce():
                
                artifacts_processed += 1

                log.debug("artifact.produced", extra = {"fields": {
                    "n": artifacts_processed,
                    "metadata": artifact.metadata,
                }})

                for i, step in enumerate(self.steps):

                    step_key = step_keys[i]
                    stage = step_key
                    t0 = time.monotonic()
                    artifact = step.transform(artifact)
                    elapsed_ms = round((time.monotonic() - t0) * 1000, 2)
                    step_timings[step_key].append(elapsed_ms)

                    log.debug("step.complete", extra = {"fields": {
                        "step": step_key,
                        "n": artifacts_processed,
                        "elapsed_ms": elapsed_ms,
                        "metadata": artifact.metadata,
                    }})

                stage = sink_name
                self.sink.consume(artifact)

                log.debug("artifact.consumed", extra = {"fields": {
                    "n": artifacts_processed,
                    "sink": sink_name,
                }})

                stage = "source"

        except Exception as exc:

            total_ms = round((time.monotonic() - t_start) * 1000, 2)

            log.error("pipeline.failed", extra={"fields": {
                "stage": stage,
                "artifacts_processed": artifacts_processed,
                "total_duration_ms": total_ms,
                "error_type": type(exc).__name__,
                "error": str(exc),
            }}, exc_info=True)
            raise

        total_ms = round((time.monotonic() - t_start) * 1000, 2)

        avg_step_ms = {
            key: round(sum(times) / len(times), 2) if times else 0.0
            for key, times in step_timings.items()
        }

        log.info("pipeline.complete", extra = {"fields": {
            "artifacts_processed": artifacts_processed,
            "total_duration_ms": total_ms,
            "avg_step_ms": avg_step_ms,
        }})

        return RunResult(
            run_id = run_id,
            artifacts_processed = artifacts_processed,
            step_timings = step_timings,
            total_duration_ms = total_ms,
        )
