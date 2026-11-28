"""Exact owner-visible compute contract and provider-owned output validation."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, cast

OWNER = "advance-screening"
TASK = "SITE_RELEVANCE"
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
MAX_BODY_BYTES = 1024 * 1024
SEMANTIC_PROFILE = "site-relevance-evidence-v2"
OUTCOMES = frozenset({"ACCEPT", "REJECT", "REVIEW"})
MAX_FEEDBACK_BYTES = 32 * 1024


class RequestInvalid(ValueError):
    """Opaque request did not match the exact owner contract."""


@dataclass(frozen=True, slots=True)
class InferenceRequest:
    request_id: str
    input: dict[str, Any]


def normalized_text(value: str) -> str:
    """Collapse whitespace only; preserve literal characters and letter case."""
    return " ".join(value.split())


def _text(value: object, limit: int) -> bool:
    return (
        isinstance(value, str)
        and 0 < len(value) <= limit
        and bool(normalized_text(value))
    )


def _digest(value: object) -> bool:
    return isinstance(value, str) and DIGEST.fullmatch(value) is not None


def _outcome(value: object) -> bool:
    return isinstance(value, str) and value in OUTCOMES


def validate_feedback(value: object, policy_ref: str) -> None:
    if not isinstance(value, dict):
        raise RequestInvalid("ASC_PROVIDER_QUALITY_FEEDBACK_INVALID")
    feedback = cast(dict[str, object], value)
    examples = feedback.get("examples")
    if (
        set(feedback) != {"schema_version", "policy_ref", "examples"}
        or type(feedback.get("schema_version")) is not int
        or feedback["schema_version"] != 1
        or feedback.get("policy_ref") != policy_ref
        or not isinstance(examples, list)
        or len(cast(list[object], examples)) > 4
        or len(json.dumps(feedback, ensure_ascii=False, separators=(",", ":")).encode())
        > MAX_FEEDBACK_BYTES
    ):
        raise RequestInvalid("ASC_PROVIDER_QUALITY_FEEDBACK_INVALID")
    seen: set[str] = set()
    for raw in cast(list[object], examples):
        if not isinstance(raw, dict):
            raise RequestInvalid("ASC_PROVIDER_QUALITY_FEEDBACK_INVALID")
        example = cast(dict[str, object], raw)
        identifier, material = example.get("case_id"), example.get("input")
        labels = example.get("correct_labels")
        if (
            set(example) != {"case_id", "input", "correct_labels", "reason"}
            or not isinstance(identifier, str)
            or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", identifier) is None
            or identifier in seen
            or not isinstance(material, dict)
            or not isinstance(labels, list)
            or not 1 <= len(cast(list[object], labels)) <= 3
            or any(not _outcome(label) for label in cast(list[object], labels))
            or len(set(cast(list[str], labels))) != len(cast(list[object], labels))
            or not _text(example.get("reason"), 2000)
        ):
            raise RequestInvalid("ASC_PROVIDER_QUALITY_FEEDBACK_INVALID")
        source = cast(dict[str, object], material)
        if (
            set(source) != {"url", "material_digest", "excerpt"}
            or not _text(source.get("url"), 2048)
            or not _digest(source.get("material_digest"))
            or not _text(source.get("excerpt"), 8192)
        ):
            raise RequestInvalid("ASC_PROVIDER_QUALITY_FEEDBACK_INVALID")
        seen.add(identifier)


def validate_input(model_input: dict[str, Any]) -> None:
    observed = model_input.get("observed_at")
    documents = model_input.get("documents")
    if (
        model_input.get("unit") != "SITE"
        or model_input.get("semantic_profile") != SEMANTIC_PROFILE
        or not _digest(model_input.get("policy_ref"))
        or not _text(observed, 128)
        or not isinstance(documents, list)
        or len(json.dumps(model_input, ensure_ascii=False).encode()) > MAX_BODY_BYTES
    ):
        raise RequestInvalid("ASC_PROVIDER_INPUT_V2_INVALID")
    try:
        timestamp = datetime.fromisoformat(cast(str, observed))
    except ValueError as error:
        raise RequestInvalid("ASC_PROVIDER_INPUT_V2_INVALID") from error
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise RequestInvalid("ASC_PROVIDER_INPUT_V2_INVALID")
    for raw in cast(list[object], documents):
        if not isinstance(raw, dict):
            raise RequestInvalid("ASC_PROVIDER_INPUT_V2_INVALID")
        document = cast(dict[str, object], raw)
        if (
            set(document) != {"url", "text"}
            or not _text(document.get("url"), MAX_BODY_BYTES)
            or not isinstance(document.get("text"), str)
        ):
            raise RequestInvalid("ASC_PROVIDER_INPUT_V2_INVALID")
    if "quality_feedback" in model_input:
        validate_feedback(model_input["quality_feedback"], model_input["policy_ref"])


def parse_request(value: object, release_digest: str) -> InferenceRequest:
    if not isinstance(value, dict):
        raise RequestInvalid("ASC_PROVIDER_REQUEST_INVALID")
    payload = cast(dict[str, object], value)
    request_id = payload.get("request_id")
    model_input = payload.get("input")
    if (
        set(payload)
        != {"schema_version", "owner", "task", "request_id", "release_digest", "input"}
        or payload.get("schema_version") != 1
        or payload.get("owner") != OWNER
        or payload.get("task") != TASK
        or payload.get("release_digest") != release_digest
        or not isinstance(request_id, str)
        or not 0 < len(request_id) <= 240
        or not isinstance(model_input, dict)
        or len(json.dumps(model_input, ensure_ascii=False).encode()) > MAX_BODY_BYTES
        or len(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode())
        > MAX_BODY_BYTES
    ):
        raise RequestInvalid("ASC_PROVIDER_REQUEST_INVALID")
    validated = cast(dict[str, Any], model_input)
    validate_input(validated)
    return InferenceRequest(request_id, validated)


def validate_output(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise RuntimeError("PROVIDER_RUNTIME_RESPONSE_INVALID")
    output = cast(dict[str, object], value)
    if (
        len(json.dumps(output, ensure_ascii=False, separators=(",", ":")).encode())
        > MAX_BODY_BYTES
    ):
        raise RuntimeError("PROVIDER_RUNTIME_RESPONSE_INVALID")
    raw_response = output.get("model_response")
    response = (
        cast(dict[str, object], raw_response)
        if isinstance(raw_response, dict)
        else None
    )
    raw_reasons = output.get("reason_codes")
    reasons = cast(list[object], raw_reasons) if isinstance(raw_reasons, list) else None
    confidence = output.get("confidence")
    if (
        set(output) != {"outcome", "model_response", "reason_codes", "confidence"}
        or not _outcome(output.get("outcome"))
        or response is None
        or set(response)
        != {
            "matches_policy",
            "relevance_score",
            "rationale",
            "site_state",
            "activity_evidence",
        }
        or not (
            response.get("matches_policy") is None
            or type(response.get("matches_policy")) is bool
        )
        or not (
            response.get("relevance_score") is None
            or type(response.get("relevance_score")) is int
            and 0 <= cast(int, response["relevance_score"]) <= 100
        )
        or not _text(response.get("rationale"), 2000)
        or not isinstance(response.get("site_state"), str)
        or response["site_state"] not in {"ACTIVE", "CLOSED", "UNKNOWN"}
        or not isinstance(response.get("activity_evidence"), list)
        or len(cast(list[object], response["activity_evidence"])) > 4
        or reasons is None
        or not 0 < len(reasons) <= 16
        or any(
            not isinstance(item, str)
            or re.fullmatch(r"[A-Z][A-Z0-9_]{1,63}", item) is None
            for item in reasons
        )
        or not (
            confidence is None or type(confidence) is int and 0 <= confidence <= 100
        )
    ):
        raise RuntimeError("PROVIDER_RUNTIME_RESPONSE_INVALID")
    evidence = cast(list[object], response["activity_evidence"])
    if (
        response["site_state"] == "CLOSED"
        and output["outcome"] != "REJECT"
        or response["site_state"] == "UNKNOWN"
        and output["outcome"] != "REVIEW"
        or output["outcome"] == "ACCEPT"
        and (
            response["site_state"] != "ACTIVE" or response["matches_policy"] is not True
        )
        or response["site_state"] in {"ACTIVE", "CLOSED"}
        and not evidence
    ):
        raise RuntimeError("PROVIDER_RUNTIME_RESPONSE_INVALID")
    for raw in evidence:
        if not isinstance(raw, dict):
            raise RuntimeError("PROVIDER_RUNTIME_RESPONSE_INVALID")
        item = cast(dict[str, object], raw)
        if (
            set(item) != {"evidence_url", "excerpt"}
            or not _text(item.get("evidence_url"), MAX_BODY_BYTES)
            or not _text(item.get("excerpt"), 2000)
        ):
            raise RuntimeError("PROVIDER_RUNTIME_RESPONSE_INVALID")
    return output


def validate_activity_evidence(
    output: dict[str, object], model_input: dict[str, Any]
) -> None:
    """Bind the model's evidence to current documents, not approved examples."""
    current = cast(list[dict[str, str]], model_input["documents"])
    result = cast(dict[str, object], output["model_response"])
    for item in cast(list[dict[str, str]], result["activity_evidence"]):
        excerpt = normalized_text(item["excerpt"])
        if not any(
            item["evidence_url"] == document["url"]
            and excerpt in normalized_text(document["text"])
            for document in current
        ):
            raise RuntimeError("PROVIDER_RUNTIME_RESPONSE_INVALID")


def response(
    request: InferenceRequest, release_digest: str, output: dict[str, object]
) -> dict[str, object]:
    envelope: dict[str, object] = {
        "schema_version": 1,
        "owner": OWNER,
        "task": TASK,
        "request_id": request.request_id,
        "release_digest": release_digest,
        "output": output,
    }
    if (
        len(json.dumps(envelope, ensure_ascii=False, separators=(",", ":")).encode())
        > MAX_BODY_BYTES
    ):
        raise RuntimeError("PROVIDER_RUNTIME_RESPONSE_INVALID")
    return envelope
