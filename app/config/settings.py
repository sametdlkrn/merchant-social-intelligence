"""
Central runtime configuration.

Loads environment variables (via python-dotenv) and exposes typed settings.
No secrets are ever logged or written to exports — see
app/content/publish_sanitizer.py and app/utils/logging_utils.py.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MI_API_BASE_URL = "http://127.0.0.1:8020"

# Load .env if present. Never raises if the file is missing — CI/tests use
# environment variables or fixtures instead.
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    api_base_url: str
    api_key: str
    timeout_seconds: float
    max_retries: int
    concurrency: int
    exports_dir: Path
    social_score_config: Path
    patterns_config: Path
    publishability_config: Path
    story_candidate_score_config: Path
    story_history_path: Path

    @property
    def api_key_present(self) -> bool:
        return bool(self.api_key)


def load_settings() -> Settings:
    return Settings(
        api_base_url=os.getenv("MI_API_BASE_URL") or DEFAULT_MI_API_BASE_URL,
        api_key=os.getenv("MI_API_KEY", ""),
        timeout_seconds=float(os.getenv("MI_API_TIMEOUT_SECONDS", "15")),
        max_retries=int(os.getenv("MI_API_MAX_RETRIES", "2")),
        concurrency=int(os.getenv("MI_API_CONCURRENCY", "2")),
        exports_dir=PROJECT_ROOT / "exports",
        social_score_config=PROJECT_ROOT / "app" / "config" / "social_score.yaml",
        patterns_config=PROJECT_ROOT / "app" / "config" / "patterns.yaml",
        publishability_config=PROJECT_ROOT / "app" / "config" / "publishability.yaml",
        story_candidate_score_config=PROJECT_ROOT / "app" / "config" / "story_candidate_score.yaml",
        # Lightweight local history for the Novelty Engine (V4 spec section
        # 6) -- a flat JSON file, never a new database. Used only to reduce
        # repeated story shapes across runs; deleting it just resets
        # novelty tracking, it holds no sensitive data.
        story_history_path=PROJECT_ROOT / "data" / "story_history.json",
    )
