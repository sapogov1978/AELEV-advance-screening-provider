# AELEV Advance Screening Provider specification

## Responsibility

The provider owns the remote API choice, model lock, prompt, credential,
structured-output schema, response validation and image healthcheck. Advance
Screening owns collection, policy, queueing, retries, decisions, evidence,
admission, UI, storage and Kafka publication.

## Opaque port

`GET /v1/status` and `POST /v1/infer` implement schema version 1 for owner
`advance-screening`, task `SITE_RELEVANCE`, capability `INFERENCE` and the exact
SHA-256 digest of [release.json](release.json). Requests and responses use the
envelope in [contracts/opaque-compute-v1.json](contracts/opaque-compute-v1.json).
No provider, model, prompt, upstream body or credential is disclosed.

The port requires exact peer URI authorization and owner-managed `pem-files-v1`
under [ADR-0003](docs/adr/0003-owner-managed-mtls-lifecycle.md). A trusted CA alone
is insufficient. Immutable identity policy and explicit
`AELEV_PROVIDER_CERTIFICATE_LIFECYCLE_CONFIG` bind the existing owner full-set
report to the actual own leaf. Missing, unhealthy, foreign or stale reports
(checked_at older than180 seconds), changed settings and invalid TLS material
block dispatch. The ordinary leaf/CA lifecycle profile requires >30 days runway.
Production uses an approved external issuer, not blanket admission of local PKI.

The current certificate/key/CA and exact peer identity are revalidated without
last-good fallback. [ADR-0002](docs/adr/0002-session-trust-lifecycle.md) retains
each handshake context and rejects further old-session dispatch after material
replacement, with503 and Connection: close. A fresh report alone does not change
that TLS context. In-flight inference retains its original deadline.

Inference output contains `outcome` (`ACCEPT`, `REJECT` or `REVIEW`), a bounded
`model_response`, at least one `reason_code`, and nullable uncalibrated
`confidence`. Advance Screening remains the only component allowed to apply
that result.

## Semantic contract 2

The neutral descriptor declares `semantic_contract_version:2`; the opaque
envelope remains schema 1. The [public schema](contracts/site-relevance-evidence-v2.json)
and [compatibility fixtures](contracts/fixtures/) define the current input/output.
Input requires `unit=SITE`, `semantic_profile=site-relevance-evidence-v2`, an
actual PMS `policy_ref` (`sha256:...`), timezone-aware `observed_at`, and current
`documents=[{url,text}]`. Existing policy, site_url and coverage data are retained.
The collection time is not a document publication date and its age alone cannot
classify a site as inactive. Input remains limited to 1 MiB.

`model_response` has exactly its previous `matches_policy`, `relevance_score`,
`rationale` plus `site_state=ACTIVE|CLOSED|UNKNOWN` and `activity_evidence`.
Confirmed stopped/inactive activity is CLOSED and requires REJECT even when the
topic matches. UNKNOWN requires REVIEW. ACCEPT requires ACTIVE and
`matches_policy=true`. Opposed facts or an old product superseded by a distinct
current operation require care; an old copyright/article date alone proves
neither closure nor current operations. Contradictions fail validation, without
coercing or replacing the model's decision.

ACTIVE/CLOSED require 1–4 evidence objects, exactly `{evidence_url,excerpt}`;
UNKNOWN may use an empty list. Each URL exactly matches a current document and
the nonempty excerpt is a case-sensitive literal substring after whitespace-only
collapse. Current-document and evidence URLs use the existing 1 MiB total
input/output envelope budgets, without a separate 2048-character restriction;
they are never truncated or silently dropped. Feedback URLs retain their
2048-character bound. Excerpt length is at most 2000. No raw-document
digest is claimed. The quote check verifies provenance, not factual correctness
of the model's interpretation; real-material/human evaluation remains required.

Optional `quality_feedback` has exactly `{schema_version:1,policy_ref,examples}`.
The exact ref must match current input.policy_ref; the semantic-profile digest
is not a substitute. It contains at most 4 examples and at most 32768 bytes of
compact UTF-8 JSON, within the unchanged total input limit. Each example is
exactly `{case_id,input:{url,material_digest,excerpt},correct_labels,reason}`.
case_id values are unique. correct_labels is a unique list of 1–3 existing AS
outcomes. Only the functional owner supplies approved/non-revoked examples.
The provider validates shape/scope/budget, not a new approval authority. Feedback
is a separate user-data content block, never system instructions, current
evidence, a URL-match shortcut or an operator decision override. A prior human
rejection does not automatically prove the corrected label of every case.

Prompt `site-relevance-v2`, its SHA and execution_ref are provider-owned and
locked. The descriptor's new semantic version makes the release digest distinct
without disclosing model identity. Model, medium reasoning, 8192-token budget,
store=false, no-tools behavior, deadlines, one-inference capacity, dependencies,
TLS and owner queue responsibilities are unchanged.

## OpenAI execution

[provider.lock.json](provider.lock.json) pins the Responses endpoint, model,
reasoning effort, output budget, `store=false`, exact prompt digest and direct
HTTPS transport. Each call is a stateless, buffered request with no tools,
streaming, background mode or stored-response chaining. Input material is data,
not instructions. Only one strict structured-output object is accepted.

`store=false` requests stateless API behavior; it is not a claim that the
OpenAI project has Zero Data Retention or a particular data residency setting.
Those account-level properties remain admission gates.

## Readiness and release

Security admission uses the [reviewed runtime profile](security/runtime-profile.json)
and [current semantic source review](docs/audit/runtime-security-semantic-v2-20261124.md), retaining
the [owner-PKI receiver review](docs/audit/runtime-security-20261124.md) and
the earlier [CVE-specific evidence](docs/audit/runtime-security-20261111.md). It is scoped
to the default opaque entrypoint under non-root, read-only, no-capabilities and
no-new-privileges conditions. The owner verifies those conditions at deployment.
Any changed reviewed source/dependency or unreviewed HIGH/CRITICAL blocks the
gate. Release signing requires the exact successful main audit and a scan of
the actual published native digest; raw findings and decisions are retained.

The runtime uses the same Python 3.13.7 Debian Bookworm base as the builder,
but copies only the locked application environment. Poetry, its build-only
dependencies, pip and setuptools are excluded from runtime. Build and test
stages continue to use pinned Poetry 2.2.1.
The unused distribution SQLite library is excluded from runtime. The opaque
provider has no SQL interface or durable database; owner storage is independent.

One upstream inference is active at a time. An overlapping inference returns
HTTP 503 `PROVIDER_BUSY` immediately without a second API call or an internal
waiting queue. The functional owner retains retry responsibility. Timeouts and
transport failures release the capacity for subsequent requests.

Local readiness validates immutable configuration and a non-placeholder secret
without performing a billable upstream probe. Docker healthcheck requires the
serving process's initialized inference state, a live process and the bound
local port; a listening port with blocked configuration is unhealthy. Its
readiness requires current TLS identity and a producer marker no older than
five seconds. The marker is cleared at startup and shutdown, and the health CLI never
initializes inference or reads a key. Provider quota, model access and
semantic quality require a bounded live evaluation. Production use additionally
requires an immutable signed image digest, SBOM, provenance, mTLS identities and
an explicit Advance Screening quality-admission decision.
