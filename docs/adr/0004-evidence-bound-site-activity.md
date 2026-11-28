# ADR-0004: Evidence-bound site activity and bounded quality feedback

- Status: accepted under the owner's unified semantic correction, 2026-11-24.
- Scope: SITE_RELEVANCE semantic contract 2; opaque envelope 1 remains.
- Does not amend ADR-0003's mTLS/lifecycle controls or the locked model profile.

The observed topical-only prompt accepted a site while explicitly recognizing
its completed wind-down. Topic match is insufficient for a currently useful
public-source site. The owner requires confirmed inactive/closed sites to be
filtered, while an older date by itself must not become a closure detector.

The model reports ACTIVE, CLOSED or UNKNOWN separately from topical relevance.
CLOSED requires REJECT; UNKNOWN requires REVIEW; ACCEPT requires ACTIVE and a
policy match. The provider refuses contradictions without relabeling them.
ACTIVE/CLOSED cite 1–4 exact current document URLs and normalized literal excerpts.
Normalization collapses whitespace only; it does not change case or wording.
This binds quotations, not the truth of the activity interpretation. The owner
reviews actual semantic regressions and final outgoing results separately.
Current-document/evidence URLs retain the existing collector-compatible capacity
within the1 MiB whole-envelope byte limits; no new2048-character limit or URL
truncation is introduced. Quality-example URLs remain bounded to2048.

Input declares semantic_profile=site-relevance-evidence-v2, the actual PMS
policy_ref and timezone-aware observed_at. It does not substitute a derived
instruction digest for the canonical policy identity or claim a raw document
digest when only url/text is supplied. The neutral descriptor adds
`semantic_contract_version:2` so prompt semantics have a distinct release digest.

The functional owner may supply approved, non-revoked quality examples under
the same exact policy_ref: at most 4 examples/32 KiB, within the existing 1 MiB
input limit. Each example contains case_id, curated input provenance/excerpt,
an acceptable set of existing stage labels, and a reason. This is separate
guidance data, not a system instruction, current evidence, an operator override
or an exact-URL shortcut. The provider neither fetches examples nor owns their
approval database. Prior human rejection does not manufacture a corrected label.

Versioned prompt, prompt SHA, execution reference and neutral release digest
change together after offline contract checks. No model/reasoning/budget,
dependency, stack, credential, TLS, queue, retry or operator control changes.
Historical prompt/release evidence keeps its exact original scope. Offline
schema/mock-transport checks do not prove real-model quality, signed-image
security, owner deployment admission or production readiness.

References: [public schema](../../contracts/site-relevance-evidence-v2.json),
[SPEC](../../SPEC.md), [Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create),
[Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs),
[JSON Schema 2020-12](https://json-schema.org/draft/2020-12/schema).
