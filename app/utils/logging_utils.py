"""
Structured run logging.

Every `main.py` run emits one JSON log line per run summarizing:
run_id, stores_fetched, stores_eligible, stores_processed, stores_skipped,
graph_stories_created, errors, duration.

Never logs the API key or full Authorization headers (the client already
redacts these — see app/clients/merchant_intelligence.py).
"""
from __future__ import annotations

import json
import logging
import sys
import time
import uuid
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field


def configure_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )


@dataclass
class RunReport:
    run_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    stores_fetched: int = 0
    stores_eligible: int = 0
    stores_processed: int = 0
    stores_skipped: int = 0
    graph_stories_created: int = 0
    errors: list[str] = field(default_factory=list)
    duration_seconds: float = 0.0

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)


@contextmanager
def timed_run():
    report = RunReport()
    start = time.monotonic()
    try:
        yield report
    finally:
        report.duration_seconds = round(time.monotonic() - start, 3)
