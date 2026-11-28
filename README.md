# AELEV Advance Screening Provider

Документация: [локальная карта выпуска](DOCUMENTATION.md) и [карточка провайдера в энциклопедии AELEV](https://github.com/sapogov1978/aelev/blob/main/docs/encyclopedia/advance-provider.md). Энциклопедия хранит снимки по исходным commit; документация конкретного выпуска остаётся в этом репозитории.

Independent black-box implementation of the Advance Screening
`SITE_RELEVANCE` compute contract. The image receives owner-collected site
material over mutually authenticated HTTPS and calls the OpenAI Responses API.
Model ID, prompt and credential remain provider-owned and never cross the
opaque port.

The active transport uses [owner-managed mTLS](docs/adr/0003-owner-managed-mtls-lifecycle.md)
with `pem-files-v1`, exact peer identities and the existing fresh owner
certificate-lifecycle report. Runtime has no identity-agent dependency.
The opaque envelope remains version 1; semantic contract 2 is described below.
Rebuilt-source/image admission remains a separate gate.

## Current semantic contract

[Site-relevance evidence v2](contracts/site-relevance-evidence-v2.json) requires
the actual owner `policy_ref`, `observed_at` and
`semantic_profile=site-relevance-evidence-v2`. The model distinguishes ACTIVE,
CLOSED and UNKNOWN activity separately from topical relevance. CLOSED requires
REJECT; UNKNOWN requires REVIEW; ACCEPT requires ACTIVE and a policy match.
An earlier date alone does not establish inactivity. Activity evidence must
quote the current supplied document at its exact URL. Contradictory or unbound
results fail validation; the provider never relabels them.

Optional approved feedback is limited to four examples/32 KiB and the same
actual PMS policy ref. It is separate guidance, never current-site evidence or
an operator override. The owner controls approval and revocation. Public
[fixtures](contracts/fixtures/) demonstrate schema compatibility only, not model
quality. Prompt v1 and historical release reports retain their original scope;
the new prompt/release needs fresh real-material and human review.

## Historical releases

Release [v0.1.5](docs/audit/provider-release-v0.1.5-20261113.md) closes
existing-session admission after CA/SVID replacement under ADR-0002. Signatures,
both native security profiles and one selected actual real-material replay are
verified. Permanent identities, owner/current-scope and physical E2E remain open.

Release [v0.1.4](docs/audit/provider-release-v0.1.4-20261111.md) adds exact client SPIFFE authorization and renewable TLS
generations under [ADR-0001](docs/adr/0001-tls-identity-lifecycle.md). Local
real-TLS tests cover wrong identities, buffered unauthorized requests,
renewal, replacement CA and withdrawal; they do not call OpenAI or grant
deployment admission. Model, prompt and dependency locks are unchanged.

The exact signed image also passed one selected live regression request
with retained real material, and rejected anonymous and same-CA foreign peers.
This bounded transport evidence is separate from current-policy owner admission.

Release [v0.1.3](docs/audit/provider-release-v0.1.3-20261111.md) has verified
signatures, source provenance, both native architecture security profiles and
four reviewed real-material inference cases. Its bounded component evaluation
does not grant functional-owner policy-scope or deployment admission.

The initial lock selects `gpt-6.1-sol`, medium reasoning, `store=false` and a
strict JSON schema. The neutral [release.json](release.json) intentionally
contains no provider identity. It is not quality-admitted until a representative
bounded evaluation is reviewed.

Offline verification requires no API key:

```sh
poetry install
poetry run ruff check .
poetry run ruff format --check .
poetry run pyright
poetry run pytest -q
PYTHONPATH=src poetry run python -m aelev_advance_screening_provider verify-config
docker build --target test .
docker build --target runtime .
```

Copy `.env.local.example` to the ignored `.env.local` only when an operator is
ready to supply this provider's own key. A placeholder starts no billable API
request and is reported as a blocked local readiness condition.
