# Semantic contract 2: source review, 2026-11-24

This records the source author's finite review and offline contract checks.
Earlier independent review pins precede the long-URL correction below; that
correction requires refreshed review. It is not an image scan,
signature, real-model quality evaluation, site admission or production approval.
Earlier release and owner-PKI reports retain their original source/image scope.

The reviewed change adds typed site activity and binds each activity quotation
to an exact current document URL and a case-sensitive, whitespace-normalized
literal excerpt. CLOSED requires REJECT, UNKNOWN requires REVIEW, and ACCEPT
requires ACTIVE plus a policy match. Contradictions and unbound quotations fail
validation without changing the model's label. This verifies quote provenance;
it does not prove the model correctly interpreted current site activity.

Input now requires the versioned semantic profile, actual PMS policy_ref and
timezone-aware observed_at. The owner remains responsible for collecting and
preserving actual material; old publication dates alone are not closure proof.
Optional owner-approved feedback is scoped to the exact input policy_ref and
limited to four cases/32 KiB within the unchanged 1 MiB input limit. Feedback is
sent as separate user data, never as instructions or current evidence. Invalid
feedback is rejected before the upstream request. There is no forced-label or
exact-URL decision shortcut, fetching, example approval database or new retry.

The provider still performs one bounded Responses request through the existing
client. Model gpt-6.1-sol, medium reasoning, 8192 output tokens, store=false,
endpoint, direct HTTPS, deadlines, capacity and error handling are unchanged.
The Dockerfile, dependency lock, credential reader and all TLS implementation
files remain byte-identical to the reviewed baseline. No subprocess, dynamic
native-code surface, dependency, network destination or storage access is added.

The unreleased URL compatibility correction removes an arbitrary new2048-character
limit for current documents and evidence. The existing owner collector accepts
longer exact URLs; they are not truncated or omitted. Feedback URLs remain2048.
Compact UTF-8 whole input/output envelopes remain limited to1 MiB, including
output envelope metadata. Tests retain foreign-URL refusal, literal quote binding
and total byte limits. There is no new fetch, destination or authority.

Current changed-source bindings:

- contract.py: `fdcafe4136346d69f81cf705af250549e9408df8cc804bcc81e96f11d7b7fc9e`
- engine.py: `084754699e0284312e28af211637e2d04664ad00da1ea77ac90054eff0b318b4`
- provider.lock.json: `78697c4c125a92362382beec60b02f38e570bd81db092f939ded86254e4652c0`
- site-relevance-v2.txt: `88ce6466263fae5de9818abd0aaaabd2ecf135141197f173c5151d173dcbe6d4`
- neutral release digest: `sha256:8ed36f0b3e3feccd016a12451ab879c9603dfea318c5a092cff3cd7b8c398c63`

The neutral descriptor remains semantic contract2 and its8ed36f digest is
unchanged because this version is not yet released. That digest alone does not
identify the corrected source or image. The earlier0f5163/950ec0 source review
and the first built v2 image cannot qualify these new bytes; rebuild/review the
actual new immutable artifact. Prompt, execution reference and provider lock
remain unchanged by this compatibility correction.

Validation in the existing Python 3.13 environment:

- Focused semantic/provider/capacity/security tests: 62 passed. These use public
  fixtures and mocked transport, with no runtime container or provider call.
- Ruff check/format: passed; strict Pyright: zero errors and warnings.
- Normal verify-config and JSON parsing: passed; git diff --check: passed.
- Public output schema exactly matches the strict model output schema.
- Locked prompt/execution/release hashes and unchanged TLS/dependency/model
  bindings were checked against actual source bytes.

The runtime security profile pins current application and lock bytes without
reusing an old image result. Normal security gates still require exact current
image/runtime proofs and raw scans. Owner admission requires a new semantic
evaluation with real material and human review; confidence remains uncalibrated.
No build, Docker, credential access, model inference, release or production
issuer action was performed for these offline checks.
