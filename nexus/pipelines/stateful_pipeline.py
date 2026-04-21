from typing import Any, Callable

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

    def run(self) -> None:

        state = self.get_state()
        pipeline = self.build_pipeline(state)
        pipeline.run()
        new_state = self.advance_state()
        self.save_state(new_state)
