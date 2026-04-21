from typing import Any, Callable

from nexus.observability import RunResult, make_run_logger
from nexus.pipelines.pipeline import Pipeline


class StatefulPipeline:

    def __init__(
        self,
        build_pipeline: Callable[[Any], Pipeline],
        get_state: Callable[[], Any],
        save_state: Callable[[Any], None],
        advance_state: Callable[[], Any],
    ) -> None:
        self.build_pipeline = build_pipeline
        self.get_state = get_state
        self.save_state = save_state
        self.advance_state = advance_state

    def run(self) -> RunResult:
        state = self.get_state()
        pipeline = self.build_pipeline(state)

        # pipeline.run() raises on failure, so state is only advanced on success
        result = pipeline.run()

        log = make_run_logger(result.run_id)
        log.info("state.advancing", extra={"fields": {"from_state": repr(state)}})

        new_state = self.advance_state()
        self.save_state(new_state)

        log.info("state.saved", extra={"fields": {
            "from_state": repr(state),
            "to_state": repr(new_state),
        }})

        return result
