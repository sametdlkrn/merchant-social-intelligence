"""
V5 spec sections 14-15: publishability_reason is now a structured
{"code", "summary", "factors"} object internally, drawn from a fixed
PUBLISHABILITY_REASON_CODES enum -- a bare generic slug like
"high_evidence_and_story_value" is no longer enough on its own. Public
output may keep only {code, summary} (factors stay internal/debug).
"""
from __future__ import annotations

from app.scoring.publishability import PUBLISHABILITY_REASON_CODES, describe_publishability_reason
from tests.fixtures.sample_bundles import cgawatches_com_bundle, dromedairy_us_bundle
from tests.pipeline_helper import run_pipeline


def test_describe_reason_has_code_summary_factors():
    detail = describe_publishability_reason("LOW_GRAPH_QUALITY", {"graph_quality_score": 40.0})
    assert set(detail.keys()) == {"code", "summary", "factors"}
    assert detail["code"] == "LOW_GRAPH_QUALITY"
    assert detail["summary"]
    assert detail["factors"] == {"graph_quality_score": 40.0}


def test_every_code_has_a_human_summary():
    for code in PUBLISHABILITY_REASON_CODES:
        detail = describe_publishability_reason(code, {})
        assert detail["summary"] and detail["summary"] != code


def test_content_output_carries_the_full_detail_object():
    result = run_pipeline(dromedairy_us_bundle())
    detail = result.content.publishability_reason_detail
    assert detail["code"] == result.publishability_reason
    assert "factors" in detail
    assert "story_candidate_score" in detail["factors"]


def test_sanitized_public_output_keeps_only_code_and_summary():
    result = run_pipeline(cgawatches_com_bundle())
    sanitized_reason = result.sanitized["publishability_reason"]
    assert set(sanitized_reason.keys()) == {"code", "summary"}
    assert sanitized_reason["code"] in PUBLISHABILITY_REASON_CODES
