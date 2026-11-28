# Changelog

- 2026-11-28: закреплён CI audit runner `ubuntu-24.04`, для которого actions/python-versions публикует закреплённый Python `3.13.7`. Версия Python, продуктовая ОС, модель, prompts, locks и зависимости сохранены. Локальные YAML/diff-проверки выполнены; GitHub CI имеет статус `DEFERRED_BY_USER` до восстановления недельного лимита, новый remote green не заявляется.

- 2026-11-28: добавлены ссылка README на карточку Advance Provider в энциклопедии AELEV, локальная карта DOCUMENTATION.md и постоянное правило в AGENTS.md. Собственные документы выпуска остаются нормативным и эксплуатационным источником; зеркало привязано к исходному commit и не является зависимостью сборки или работы. SPEC, руководства, ADR, схемы и locks сохранены. Оценка до правки — 3–5 минут на навигацию и проверку ссылок.

- 2026-11-28: keep generated Graphify graphs, query memory and caches local
  under ignored `graphify-out/`; no runtime, model or contract change.

- 2026-11-24: removed the new semantic-v2 2048-character restriction from
  current-document and activity-evidence URLs so existing owner-collected URLs
  remain accepted. The existing 1 MiB input/output envelope budgets still apply;
  feedback URLs remain bounded to 2048. No URL truncation, document omission,
  model/lock, TLS or dependency change. This unreleased correction retains the
  neutral semantic-v2 descriptor digest; previous source/image review pins do
  not qualify the corrected image.

- 2026-11-24: site-relevance semantic contract v2 distinguishes ACTIVE, CLOSED
  and UNKNOWN site activity from thematic relevance. Confirmed CLOSED requires
  REJECT, UNKNOWN requires REVIEW, and ACCEPT requires ACTIVE plus a policy
  match; contradictory outputs are rejected, never relabeled. Literal activity
  evidence binds only current owner documents. Optional owner-approved feedback
  is scoped to the exact PMS policy ref and bounded to four cases/32 KiB;
  examples never become evidence or override a current decision. The opaque
  envelope remains version1 and model, reasoning, dependencies, TLS and queue
  ownership are unchanged. Offline contract checks are separate from real-model
  quality, new-image security and owner admission. Current source/lock security
  pins and a separate source-review record follow this change; historical image
  evidence remains unchanged and independent semantic peer review is pending.

- 2026-11-24: replaced the identity-agent delivery receiver with explicit owner-managed `pem-files-v1` and the existing ADR-0166 full-set lifecycle report. Exact peer mTLS, key/chain/purpose checks, hot reload and session trust remain. Owner settings/report IDs are explicit, with no global filename, issuer access, new dependency, model/prompt or opaque contract change. Real-TLS fixtures cover lifecycle failures and rotation; new source/image security admission remains separate.

## Unreleased

- Verified signed v0.1.5: exact tag identity, per-platform SLSA/SPDX, both
  native security profiles and one actual real-material mTLS request. Recorded
  source/output hashes, unchanged inference baseline, unavailable historical
  raw paths, limited replay scope and open owner/identity/physical gates.

- Candidate 0.1.5 binds every HTTP dispatch to the actual current handshake
  context. Replacing CA/SVID blocks old keep-alive sessions before inference,
  with fresh connections accepted without a listener restart. Regression tests
  reproduce the old failure and cover TLS 1.3 HRR/GC/renewal.
- Refresh exact source/gate security bindings and require compromised CA roots
  absent from system and certifi bundles; retain raw findings and existing
  CVE-specific conditions. Model, prompt, opaque descriptor and locks are unchanged.
- Initialize the private TLS mount as UID/GID 10001, mode 0700, and verify the
  first empty volume can prepare its own material without root or capabilities.
  New signed-image, semantic-quality and owner-deployment admission remain open.

- Verified signed v0.1.4: both native security profiles, Linux TLS tests and
  one selected real-material live request. Retained the staging/cleanup
  discrepancies and reconciled cleanup without repeating successful inference.
- Require exact client/server SPIFFE identities and fresh SPIRE delivery for
  production mTLS. Reload leaf and CA generations for new connections, block
  stale or withdrawn material and retain the existing model/dependency locks.
  Certificate inspection uses bounded in-memory OpenSSL handshakes, without
  network access, a new dependency or a private Python certificate parser.
- Verified signed v0.1.3 on both native architectures against the reviewed
  runtime profile, and reviewed four actual mTLS inference responses from the
  frozen real-queue corpus. Raw CVEs remain recorded; functional-owner scope,
  permanent identities and deployed worker admission remain separate.
- Added source/lock/gate-bound CVE applicability evidence for the restricted
  provider entrypoint. Raw findings remain visible; unknown HIGH/CRITICAL,
  changed reviewed code/dependencies and missing controls block admission.
- Release signing now requires the exact main source audit and a native amd64
  scan of the published digest followed by the scoped security gate. Runtime
  profile evidence is retained as a release-workflow artifact.
- Added an immutable-image runtime probe and CI receipt for both Python
  environments, absent build tools/SQLite, MiniZip and systemd-homed. It runs
  without network or credentials and does not claim complete CVE admission.
- Removed the unused distribution SQLite library from runtime after a dry-run
  proved it has no dependent package removals. The provider exposes no SQL;
  functional-owner storage, queues and application locks are unaffected.
- Release builds refresh the OS-update stage instead of reusing its cache;
  image builds assert build tools are absent from both Python environments.
- Isolated the runtime from the Poetry builder after exact-image scanning
  found vulnerable build-only tools in the published image. The Python/OS and
  application dependency locks are unchanged; global and virtualenv installers
  are removed from the runtime. Distribution vulnerability admission remains open.
- Recorded the exact v0.1.2 image's native mTLS replay of the frozen four-case
  real-queue corpus after the bounded-capacity correction. Source, signature,
  platform attestations and raw request/response hashes are bound in the report;
  image security scanning and functional-owner admission remain separate gates.
- Return bounded HTTP 503 `PROVIDER_BUSY` for overlapping inference rather than
  queueing behind the active upstream call. HTTP and timeout tests prove a busy
  request makes no second API call and failures release provider capacity.
- Recorded exact v0.1.1 signature, SBOM/provenance and native arm64 mTLS replay
  of four real-queue cases: ACCEPT, two REJECT and withheld-evidence REVIEW.
- Fixed false-positive Docker health: a placeholder credential could previously
  return HTTP 503 while its listening TCP port made the image healthy. The
  non-billable health CLI now checks serving-process inference readiness.
- CI runs the runtime image without a network or real key and requires Docker
  unhealthy together with HTTP 503 for the repository placeholder.
- Recorded exact v0.1.0 signature, native arm64 mTLS and real-queue evaluation
  evidence, including a preserved conservative REVIEW fixture discrepancy.
  Owner production admission remains a separate deployment gate.
- Recomputed prompt, execution and neutral release digests after canonical
  single-newline file normalization.
- Created an independent OpenAI Responses API provider for the opaque Advance
  Screening `SITE_RELEVANCE` contract.
- Added an immutable provider lock, digest-pinned prompt, neutral release
  descriptor, strict structured output and bounded failures.
- Added a separate ignored API-key placeholder, mutual-TLS server defaults,
  offline tests and a non-root multi-stage image.
