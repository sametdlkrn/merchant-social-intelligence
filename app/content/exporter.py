"""
Writes sanitized content to exports/store_<slug>.json and .md.

Only sanitized dicts (from publish_sanitizer.sanitize_for_publish) are
ever written here — this module does not accept raw ContentOutput or
NormalizedStore objects, to make it structurally hard to leak internal
fields into exports/.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.content.markdown_renderer import render_markdown


def _slugify(domain: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", domain).strip("_").lower()
    return slug or "store"


def export_store_content(sanitized: dict[str, Any], exports_dir: Path) -> tuple[Path, Path]:
    exports_dir.mkdir(parents=True, exist_ok=True)
    slug = _slugify(sanitized["store"])

    json_path = exports_dir / f"store_{slug}.json"
    md_path = exports_dir / f"store_{slug}.md"

    json_path.write_text(json.dumps(sanitized, indent=2, ensure_ascii=False), encoding="utf-8")
    md_path.write_text(render_markdown(sanitized), encoding="utf-8")

    return json_path, md_path
