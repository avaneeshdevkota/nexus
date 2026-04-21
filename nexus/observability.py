from __future__ import annotations
import json
import logging
import sys
from collections.abc import MutableMapping
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

class StructuredFormatter(logging.Formatter):

    def format(self, record: logging.LogRecord) -> str:

        fields = getattr(record, "fields", {})
        output: dict = {
            "ts": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": record.getMessage(),
            **fields,
        }

        if record.exc_info:
            output["exc"] = self.formatException(record.exc_info)

        return json.dumps(output)

def _fmt(v: object) -> str:
    if isinstance(v, list):
        return "[" + ", ".join(_fmt(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}={_fmt(vv)}" for k, vv in v.items()) + "}"
    return str(v)

class PrettyFormatter(logging.Formatter):

    _LEVEL_STYLE: dict[str, tuple[str, str]] = {
        "DEBUG":    ("\033[36m", "DEBUG"),
        "INFO":     ("\033[32m", "INFO "),
        "WARNING":  ("\033[33m", "WARN "),
        "ERROR":    ("\033[31m", "ERROR"),
        "CRITICAL": ("\033[1;31m", "CRIT "),
    }
    _R    = "\033[0m"
    _DIM  = "\033[2m"
    _BOLD = "\033[1m"

    def format(self, record: logging.LogRecord) -> str:
        fields = dict(getattr(record, "fields", {}))
        run_id = fields.pop("run_id", None)

        ts = datetime.fromtimestamp(record.created, tz=timezone.utc).strftime("%H:%M:%S")
        color, label = self._LEVEL_STYLE.get(record.levelname, ("", record.levelname))

        kvs = "  ".join(f"{k}={_fmt(v)}" for k, v in fields.items())
        tail = f"  {self._DIM}run_id={run_id}{self._R}" if run_id else ""

        line = (
            f"{self._DIM}{ts}{self._R}"
            f"  {color}{label}{self._R}"
            f"  {self._BOLD}{record.getMessage():<20}{self._R}"
            + (f"  {kvs}" if kvs else "")
            + tail
        )

        if record.exc_info:
            line += f"\n{self.formatException(record.exc_info)}"

        return line

class _RunAdapter(logging.LoggerAdapter):

    def process(self, msg: str, kwargs: MutableMapping[str, Any]) -> tuple[str, MutableMapping[str, Any]]:

        extra = kwargs.get("extra") or {}
        extra.setdefault("fields", {})["run_id"] = (self.extra or {})["run_id"]
        kwargs["extra"] = extra

        return msg, kwargs

def make_run_logger(run_id: str) -> _RunAdapter:

    return _RunAdapter(logging.getLogger("nexus.pipeline"), {"run_id": run_id})

def configure_logging(level: int = logging.INFO, pretty: bool | None = None) -> None:

    """Wire up logging on the nexus logger.

    pretty = None (default) auto-detects: PrettyFormatter when stderr is a TTY,
    StructuredFormatter (JSON) otherwise. Pass True/False to override.

    Call this once at application startup. If your app already configures the
    root logger you don't need this, but output won't be structured unless you
    attach StructuredFormatter yourself.
    """

    if pretty is None:
        pretty = sys.stderr.isatty()

    handler = logging.StreamHandler()
    handler.setFormatter(PrettyFormatter() if pretty else StructuredFormatter())

    logger = logging.getLogger("nexus")
    logger.setLevel(level)

    if not logger.handlers:
        logger.addHandler(handler)

    logger.propagate = False

@dataclass
class RunResult:

    run_id: str
    artifacts_processed: int
    step_timings: dict[str, list[float]]
    total_duration_ms: float
