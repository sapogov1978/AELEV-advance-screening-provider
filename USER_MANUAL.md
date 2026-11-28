# Operator manual

## Secret

Copy `.env.local.example` to `.env.local` and replace the placeholder locally.
Never paste the key into chat or commit the file. Runtime mounts that file
read-only at `/run/secrets/provider/credential.env`; it must contain exactly one
`OPENAI_API_KEY=...` assignment.

The key is exclusive to this provider. It must not be shared with the Deep
Screening or Translation providers.

## Runtime

The image listens on port `18485`. Its read-only TLS root is
`/run/secrets/compute-provider`. Supply `identity.json` with exactly:

```json
{
  "schema_version": 1,
  "environment": "production",
  "delivery": "pem-files-v1",
  "server_spiffe_id": "spiffe://identity.example/advance-screening/compute/installation",
  "client_spiffe_id": "spiffe://identity.example/advance-screening/control/installation"
}
```

Replace both exact identities with approved owner values. Supply your own
`server.crt`, `server.key` (mode0600) and `client-ca.crt` in the minimal read-only
TLS directory. Neither issuer keys nor another role's private key belongs here.
Use a directory mount so atomic leaf replacement becomes visible.

Set `AELEV_PROVIDER_CERTIFICATE_LIFECYCLE_CONFIG` to the absolute path of a
trusted read-only settings file with exactly this existing schema. These paths
and IDs are example installation declarations, not defaults:

```json
{
  "consumer_owner": "advance-screening-provider",
  "report": "/run/secrets/compute-provider/declared-maintenance-report.json",
  "certificates": {"serving-leaf": "/run/secrets/compute-provider/server.crt"}
}
```

The owner supplies the actual report path and complete certificate ID map. The
map must include this receiver's own leaf. Settings and identity policy are
immutable while running. The existing automatic owner renewal task supplies
schema1 `telemetry-certificate-renewal` reports; checked_at must be<=180 seconds
old, last_success_at finite/nonfuture, all declared IDs healthy and exact leaf
hashes/expiry matching. Leaf and CA require >30 days runway. Missing/stale/negative
reports block use; an unchanged PEM file is not evidence of automation.
Local/test uses the existing owner operator; production requires an approved
external issuer and deployment admission. No production local-CA or LaunchAgent
admission is implied. `AELEV_PROVIDER_INSECURE_HTTP=1` remains an explicit local
test override, forbidden by the production image/admission profile.

Leaf/CA material reloads without restarting the provider. A connection
established with replaced material cannot dispatch another request; the worker
must establish a fresh authenticated connection. This does not cancel an
inference that was dispatched before the change. The image initializes its
empty private TLS mount as UID/GID 10001, mode 0700; no root initializer or
shared worker volume is required. Changing policy
or expected identities requires a controlled deployment and renewed owner
admission. The healthcheck requires a live readiness observer, initialized
inference and current identity. See the complete
[identity lifecycle contract](docs/adr/0003-owner-managed-mtls-lifecycle.md).

`python -m aelev_advance_screening_provider verify-config` validates the lock,
prompt and release descriptor without reading a key or using the network.
`print-release-digest` prints the exact digest to place in the owner connection
configuration.

## Admission

A current request uses [semantic contract 2](contracts/site-relevance-evidence-v2.json)
and the exact new descriptor digest. Supply actual `policy_ref` separately from
any derived thematic profile digest, collection `observed_at` with timezone and
`semantic_profile=site-relevance-evidence-v2`. Documents remain `{url,text}`.
The output's activity gate rejects confirmed closed sites, reviews unknown
activity and permits ACCEPT only for ACTIVE/thematically matching material.
An older document date alone is not a shutdown notice. Activity quotations must
come from those current documents; feedback examples are not sources.

To use quality feedback, the owner selects only approved, non-revoked records
for the exact current policy and sends the bounded optional object from the
schema. Do not rewrite all prior human rejections into a single model label.
Multiple `correct_labels` can describe the approved acceptable set. Examples
guide a new inference; they never force a current result or trigger retrieval.
The owner persists approval/revocation and actual inference/evaluation records;
this provider does not gain an operator database or API.

A healthy process proves only local configuration. Run representative
site-relevance evals with the exact image/model/prompt, review failures and
record the approved scope in the functional owner's admission record.
The published descriptor is immutable; editing its `NOT_ADMITTED` field is
not an admission mechanism. The bounded v0.1.4 transport review and its
unchanged-inference comparison to the four-case v0.1.3 baseline are recorded
in the [exact-release report](docs/audit/provider-release-v0.1.4-20261111.md).
Changing the model, prompt or execution profile requires a new provider
release and evaluation. Rollback replaces only the provider image and release
digest; it never clears the Advance Screening queue or implies `RESUME`.

The exact [v0.1.5 component report](docs/audit/provider-release-v0.1.5-20261113.md)
records current-session trust admission, both native security gates and one
selected real-material inference. It retains the limited replay scope, prior
corpus availability and remaining owner/identity/physical deployment gates.
