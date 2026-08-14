"""
V5 spec section 34: the public evidence list must never repeat the same
(source, field, normalized value, supports) fact twice, even if it was
promoted into more than one internal candidate along the way.
"""
from __future__ import annotations

from tests.fixtures.sample_bundles import cgawatches_com_bundle, dromedairy_us_bundle
from tests.pipeline_helper import run_pipeline


def _dedup_key(item):
    value = item["value"]
    normalized = str(value).strip().lower() if isinstance(value, str) else value
    return (item["source"], item["field"], normalized, item.get("supports"))


def test_no_duplicate_evidence_entries_in_public_output():
    for bundle in (cgawatches_com_bundle(), dromedairy_us_bundle()):
        result = run_pipeline(bundle)
        keys = [_dedup_key(e) for e in result.sanitized["evidence"]]
        assert len(keys) == len(set(keys))


def test_no_duplicate_evidence_entries_in_content_output():
    result = run_pipeline(dromedairy_us_bundle())
    keys = [_dedup_key(e.model_dump()) for e in result.content.evidence]
    assert len(keys) == len(set(keys))


def test_evidence_still_present_after_dedup_not_accidentally_emptied():
    result = run_pipeline(dromedairy_us_bundle())
    assert len(result.sanitized["evidence"]) > 0
