"""Offline contract/evidence checks, not model-quality evaluation."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from test_provider import OUTPUT, api_response, settings

from aelev_advance_screening_provider.contract import (
    MAX_BODY_BYTES,
    RequestInvalid,
    parse_request,
    response,
    validate_activity_evidence,
    validate_feedback,
    validate_input,
    validate_output,
)
from aelev_advance_screening_provider.engine import (
    OUTPUT_FORMAT,
    Engine,
    ProviderUnavailable,
)

ROOT = Path(__file__).resolve().parents[1]
POLICY = "sha256:" + "1" * 64
RELEASE = "sha256:" + "2" * 64


def fixture(name: str = "closed") -> dict[str, Any]:
    return json.loads(
        (ROOT / f"contracts/fixtures/site-relevance-v2-{name}.json").read_text()
    )


def feedback() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "policy_ref": POLICY,
        "examples": [
            {
                "case_id": "approved-closure-example",
                "input": {
                    "url": "https://another.example/",
                    "material_digest": "sha256:" + "3" * 64,
                    "excerpt": "This separate project has ceased operations.",
                },
                "correct_labels": ["REJECT", "REVIEW"],
                "reason": "A prior positive was rejected; assess current evidence.",
            }
        ],
    }


def envelope(model_input: dict[str, Any]) -> dict[str, object]:
    return {
        "schema_version": 1,
        "owner": "advance-screening",
        "task": "SITE_RELEVANCE",
        "request_id": "decision-v2",
        "release_digest": RELEASE,
        "input": model_input,
    }


def test_public_closed_and_unknown_fixtures_are_bound_without_relabeling() -> None:
    for name in ("closed", "unknown", "active-old-date"):
        case = fixture(name)
        before = copy.deepcopy(case)
        request = parse_request(envelope(case["input"]), RELEASE)
        output = validate_output(case["output"])
        validate_activity_evidence(output, request.input)
        assert output is case["output"]
        assert case == before


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("semantic_profile", "site-relevance-v1"),
        ("policy_ref", "sha256:wrong"),
        ("observed_at", "2026-11-24"),
        ("observed_at", "not-a-time"),
        ("unit", "PAGE"),
        ("documents", [{"url": "https://source.example/", "text": None}]),
        ("documents", [{"url": "https://source.example/", "text": "", "extra": 1}]),
    ],
)
def test_v2_input_requires_exact_profile_policy_time_and_document_shape(
    field: str, value: object
) -> None:
    model_input = fixture()["input"]
    model_input[field] = value
    with pytest.raises(RequestInvalid):
        parse_request(envelope(model_input), RELEASE)


@pytest.mark.parametrize("field", ["semantic_profile", "policy_ref", "observed_at"])
def test_v2_metadata_is_required(field: str) -> None:
    model_input = fixture()["input"]
    del model_input[field]
    with pytest.raises(RequestInvalid):
        validate_input(model_input)


def test_old_collection_time_does_not_itself_trigger_closed_classification() -> None:
    model_input = fixture()["input"]
    model_input["observed_at"] = "2001-01-01T00:00:00Z"
    validate_input(model_input)


def test_feedback_is_optional_bounded_and_same_policy_only() -> None:
    model_input = fixture()["input"]
    validate_input(model_input)
    model_input["quality_feedback"] = feedback()
    model_input["quality_feedback"]["examples"][0]["input"]["url"] = model_input[
        "documents"
    ][0]["url"]
    validate_input(model_input)
    model_input["quality_feedback"]["policy_ref"] = "sha256:" + "4" * 64
    with pytest.raises(RequestInvalid):
        parse_request(envelope(model_input), RELEASE)


@pytest.mark.parametrize(
    "mutation", ["version", "extra", "duplicate", "labels", "five"]
)
def test_feedback_rejects_wrong_shape_and_unbounded_cases(mutation: str) -> None:
    value = feedback()
    if mutation == "version":
        value["schema_version"] = True
    elif mutation == "extra":
        value["force_decision"] = "REJECT"
    elif mutation == "duplicate":
        value["examples"] *= 2
    elif mutation == "labels":
        value["examples"][0]["correct_labels"] = ["REJECT", "REJECT"]
    else:
        value["examples"] = [
            {**value["examples"][0], "case_id": f"example-{index}"}
            for index in range(5)
        ]
    with pytest.raises(RequestInvalid):
        validate_feedback(value, POLICY)


def test_feedback_budget_counts_utf8_bytes_not_characters() -> None:
    value = feedback()
    value["examples"] = [
        {
            **value["examples"][0],
            "case_id": f"example-{index}",
            "input": {**value["examples"][0]["input"], "excerpt": "界" * 3000},
        }
        for index in range(4)
    ]
    assert len(json.dumps(value, ensure_ascii=False)) < 32768
    with pytest.raises(RequestInvalid):
        validate_feedback(value, POLICY)


@pytest.mark.parametrize(
    ("state", "outcome", "match"),
    [
        ("CLOSED", "ACCEPT", True),
        ("CLOSED", "REVIEW", True),
        ("UNKNOWN", "ACCEPT", True),
        ("UNKNOWN", "REJECT", False),
        ("ACTIVE", "ACCEPT", False),
        ("ACTIVE", "ACCEPT", None),
    ],
)
def test_activity_contradictions_fail_without_relabeling(
    state: str, outcome: str, match: bool | None
) -> None:
    output = fixture()["output"]
    output["outcome"] = outcome
    output["model_response"].update(site_state=state, matches_policy=match)
    before = copy.deepcopy(output)
    with pytest.raises(RuntimeError, match="PROVIDER_RUNTIME_RESPONSE_INVALID"):
        validate_output(output)
    assert output == before


@pytest.mark.parametrize("state", ["ACTIVE", "CLOSED"])
def test_activity_claim_needs_evidence(state: str) -> None:
    output = fixture()["output"]
    output["model_response"].update(site_state=state, activity_evidence=[])
    with pytest.raises(RuntimeError):
        validate_output(output)


def test_evidence_allows_only_literal_whitespace_normalization() -> None:
    case = fixture()
    case["input"]["documents"][0]["text"] = (
        "This project\n  ceased all\toperations in 2025."
    )
    validate_activity_evidence(validate_output(case["output"]), case["input"])
    case["output"]["model_response"]["activity_evidence"][0]["excerpt"] = (
        "This project CEASED all operations in 2025."
    )
    with pytest.raises(RuntimeError):
        validate_activity_evidence(validate_output(case["output"]), case["input"])


@pytest.mark.parametrize("wrong", ["url", "quote", "feedback-only", "empty"])
def test_evidence_cannot_borrow_or_invent_current_material(wrong: str) -> None:
    case = fixture()
    evidence = case["output"]["model_response"]["activity_evidence"][0]
    if wrong == "url":
        evidence["evidence_url"] = "https://foreign.example/"
    elif wrong == "quote":
        evidence["excerpt"] = "All operations are currently available."
    elif wrong == "feedback-only":
        case["input"]["quality_feedback"] = feedback()
        example = case["input"]["quality_feedback"]["examples"][0]["input"]
        evidence.update(evidence_url=example["url"], excerpt=example["excerpt"])
    else:
        evidence["excerpt"] = " \n\t"
    with pytest.raises(RuntimeError):
        validate_activity_evidence(validate_output(case["output"]), case["input"])


def test_active_relevant_result_can_pass_with_current_activity_evidence() -> None:
    case = fixture()
    case["input"]["documents"][0]["text"] = (
        "Current operations remain available. Last article update: 2018."
    )
    output = case["output"]
    output["outcome"] = "ACCEPT"
    output["model_response"]["site_state"] = "ACTIVE"
    output["model_response"]["activity_evidence"][0]["excerpt"] = (
        "Current operations remain available."
    )
    validate_activity_evidence(validate_output(output), case["input"])


def test_public_output_schema_matches_strict_model_schema() -> None:
    schema = json.loads(
        (ROOT / "contracts/site-relevance-evidence-v2.json").read_text()
    )["$defs"]["output"]
    del schema["$comment"]
    assert schema == OUTPUT_FORMAT["schema"]


def test_collector_long_url_roundtrips_without_truncation_or_foreign_evidence() -> None:
    case = fixture()
    url = "https://example.gov/" + "a" * 2040
    assert len(url) == 2060
    case["input"]["documents"][0]["url"] = url
    proof = case["output"]["model_response"]["activity_evidence"][0]
    proof["evidence_url"] = url
    before = copy.deepcopy(case)
    request = parse_request(envelope(case["input"]), RELEASE)
    engine = Engine(
        settings(), httpx.MockTransport(lambda _request: api_response(case["output"]))
    )
    try:
        answer = response(request, RELEASE, engine.infer(request.input))
    finally:
        engine.close()
    assert json.loads(json.dumps(answer))["output"] == case["output"]
    assert case == before
    proof["evidence_url"] += "/foreign"
    with pytest.raises(RuntimeError, match="RESPONSE_INVALID"):
        validate_activity_evidence(validate_output(case["output"]), case["input"])
    examples = feedback()
    examples["examples"][0]["input"]["url"] = url
    with pytest.raises(RequestInvalid, match="QUALITY_FEEDBACK_INVALID"):
        validate_feedback(examples, POLICY)


def test_long_urls_use_total_input_and_output_budgets() -> None:
    case = fixture()
    url = "https://example.gov/" + "a" * (MAX_BODY_BYTES - 4096)
    case["input"]["documents"][0]["url"] = url
    evidence = case["output"]["model_response"]["activity_evidence"]
    evidence[0]["evidence_url"] = url
    request = parse_request(envelope(case["input"]), RELEASE)
    validate_activity_evidence(validate_output(case["output"]), request.input)
    assert response(request, RELEASE, case["output"])["output"] is case["output"]
    case["output"]["model_response"]["activity_evidence"] = evidence * 4
    with pytest.raises(RuntimeError, match="RESPONSE_INVALID"):
        validate_output(case["output"])
    case["input"]["documents"][0]["url"] += "界" * 4096
    with pytest.raises(RequestInvalid):
        parse_request(envelope(case["input"]), RELEASE)


def test_complete_output_envelope_cannot_exceed_existing_byte_budget() -> None:
    case = fixture()
    compact = json.dumps(case["output"], ensure_ascii=False, separators=(",", ":"))
    case["output"]["model_response"]["activity_evidence"][0]["evidence_url"] += "a" * (
        MAX_BODY_BYTES - len(compact.encode()) - 64
    )
    validate_output(case["output"])  # The output alone still fits.
    request = parse_request(envelope(case["input"]), RELEASE)
    with pytest.raises(RuntimeError, match="RESPONSE_INVALID"):
        response(request, RELEASE, case["output"])


def test_engine_keeps_feedback_separate_and_does_not_apply_its_labels() -> None:
    model_input = fixture()["input"]
    model_input["quality_feedback"] = feedback()
    model_input["quality_feedback"]["examples"][0]["correct_labels"] = ["ACCEPT"]
    before = copy.deepcopy(model_input)

    def respond(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        assert payload["instructions"] == settings().prompt
        content = payload["input"][0]["content"]
        current = json.loads(content[0]["text"])["current_input"]
        examples = json.loads(content[1]["text"])["approved_quality_feedback"]
        assert "quality_feedback" not in current
        assert current["documents"] == before["documents"]
        assert examples == before["quality_feedback"]
        assert payload["model"] == "gpt-6.1-sol"
        assert payload["reasoning"] == {"effort": "medium"}
        assert payload["store"] is False and payload["max_output_tokens"] == 8192
        return api_response(OUTPUT)

    engine = Engine(settings(), httpx.MockTransport(respond))
    try:
        assert engine.infer(model_input) == OUTPUT  # REVIEW, not the example's ACCEPT.
        assert model_input == before
    finally:
        engine.close()


def test_engine_refuses_foreign_feedback_before_any_upstream_call() -> None:
    calls = 0

    def respond(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return api_response(OUTPUT)

    model_input = fixture()["input"]
    model_input["quality_feedback"] = feedback()
    model_input["quality_feedback"]["policy_ref"] = "sha256:" + "9" * 64
    engine = Engine(settings(), httpx.MockTransport(respond))
    try:
        with pytest.raises(RequestInvalid):
            engine.infer(model_input)
        assert calls == 0
    finally:
        engine.close()


@pytest.mark.parametrize("invalid", ["contradiction", "foreign-quote"])
def test_engine_refuses_inconsistent_or_unbound_upstream_evidence(invalid: str) -> None:
    case = fixture()
    if invalid == "contradiction":
        case["output"]["outcome"] = "ACCEPT"
    else:
        case["output"]["model_response"]["activity_evidence"][0]["excerpt"] = (
            "Unobserved material invented by the response."
        )
    before = copy.deepcopy(case)
    engine = Engine(
        settings(), httpx.MockTransport(lambda _request: api_response(case["output"]))
    )
    try:
        with pytest.raises(
            ProviderUnavailable, match="PROVIDER_RUNTIME_RESPONSE_INVALID"
        ):
            engine.infer(case["input"])
        assert case == before
    finally:
        engine.close()
