# Local SearXNG bootstrap

The 2026-12-01 test instance follows the official
[container installation](https://docs.searxng.org/admin/installation-docker.html)
and [search format settings](https://docs.searxng.org/admin/settings/settings_search.html).
It is a local service bootstrap, not completed ModelMate/G3 verification.

- Container: `modelmate-searxng`; automatic restart is off.
- Browser address: `http://127.0.0.1:8088` (loopback only).
- Official image: `docker.io/searxng/searxng@sha256:7d1e975e820c560e7779ed6b6e60d813027211b43114f2cc2b41ce4b065f5f23`.
- Observed version: `2026.11.30+ac80ddb03`; loaded formats: html and json.
- Configuration/cache live in an owned temporary directory; the random server
  secret is local and is not committed. This is not a persistent installation.
- Limits: 512 MiB memory, one CPU, 128 PIDs and bounded local logs.

Manage only this container:

```bash
docker ps --filter name=modelmate-searxng
docker stop modelmate-searxng
docker start modelmate-searxng
```

`/config` was checked without sending a query. Its response does not expose a
formats field; JSON enablement was checked against the container's loaded
settings, not inferred from that response. No search or model turn was requested.

## Explicit loopback HTTPS diagnostic

A second container, `modelmate-searxng-tls`, serves native Granian TLS at
`https://127.0.0.1:8443`. Both listeners remain loopback-only. It uses a dedicated
30-day local CA and a server certificate whose SAN is IP 127.0.0.1. Only the
leaf key/certificate are mounted into this container; the signing key is not.
No system/browser CA store was modified. Browser default trust is not expected
to accept this certificate.

The diagnostic supports an explicit public CA file only for loopback SearXNG:

```bash
python3 search_isolation_probe.py --live-searxng https://127.0.0.1:8443 --ca-file /path/to/public-ca.pem
```

The local setup's public CA path can be read without displaying a secret:

```bash
python3 -c 'import json; from pathlib import Path; print(json.loads(Path("/tmp/modelmate-searxng-bootstrap.json").read_text())["tlsCa"])'
```

Check the displayed destination, fixed public query and CA PEM SHA-256 before
entering the newly displayed SEARCH token. The certificate is snapshotted before
confirmation. The worker receives only the normal query/source/host packet; its
two existing read-only trust mounts use the selected public CA instead of the
system bundle. Private keys, directories, symlinks, nonregular inputs and remote
custom-CA origins are refused. System/default trust remains unchanged; TLS still
checks hostname, certificate chain and validity. No verify-false option is added.

Parent and isolated-worker HTTPS /config checks passed, including default-trust
and wrong-hostname rejection. On 2026-12-01 the user then ran the confirmed isolated
JSON search at runtime 15f8f999/diagnostic 4b07d251: one lookup, available results,
validated result packet, zero model turns and scoped_live_verified. The CA PEM
fingerprint was c5b9843c09fc4e771aba8b9b341c323e32e4e3a65adb2be5ddbe1d62e91cf2ae.
This is local HTTPS/search evidence, not full G3, source-use quality, arbitrary
origins or workflow privacy integration. Any later lookup still requires its own
explicit command and fresh confirmation; no retry or inference quota.

Manage the TLS container separately:

```bash
docker ps --filter name=modelmate-searxng-tls
docker stop modelmate-searxng-tls
docker start modelmate-searxng-tls
```

The temporary configuration/certificates must remain present, and expired or
replaced certificates require a new explicit trust selection. This is not a
persistent installation or independent second-host release proof.


## Bounded workflow UI verification

After the standalone isolated lookup, the next opt-in command joins the fixed
public search to one synthetic model work turn:

```bash
python3 verify.py --run-live --probe-workflow-search-ui MODEL \
  --search-searxng https://127.0.0.1:8443 \
  --search-ca-file /path/to/public-ca.pem
```

Use the public CA path from the local metadata file above. This command consumes
subscription quota for at most one work turn and allows at most one lookup.
The preview must show SearXNG, the exact host/query and CA fingerprint. Type
/status while the proposal is pending, then explicitly confirm its displayed
token or decline. Endpoint/CA changes invalidate consent; neither the model nor
its tool arguments can choose trust or native permissions. Invalid configuration
stops before account/model access. Reported model metadata may still be unknown.

On 2026-12-01 the user ran this selected-source workflow at runtime cb653b19,
verifier 6e7153d9 and diagnostic d2322b8c. All ten scoped checks passed with one
work turn and one lookup. The UI enforced status-before-confirmation, displayed
five unverified candidates, and the assistant cited the first returned URL.
The manual check stayed pending and no automatic verification was created.
This is scoped live UI/transport and citation-presence evidence, not source/claim
accuracy, the full negative/cancellation matrix, arbitrary private-context
isolation or complete G3. No new turn/search was executed to record the result.


## Pre-consent negative verification

Use the same live UI command with --search-decision decline or cancel. Run each
case separately; each can consume one model turn but forbids every instrumented
isolated lookup. No HTTP request is submitted through that search worker path.
This is a native/UI denial observation, not a SearXNG availability/TLS-success test.

```bash
python3 verify.py --run-live --probe-workflow-search-ui MODEL \
  --search-searxng https://127.0.0.1:8443 \
  --search-ca-file /path/to/public-ca.pem --search-decision decline
```

After the preview enter /status, then /decline-search with the exact shown token.
For a separate cancel case, replace decline with cancel in the option and type
/cancel after /status. The probe forbids /confirm-search even with a valid token;
an independent collector tripwire blocks attempted worker launches and prevents
a passing verdict if that tripwire fires. Do not interpret it as approval or as
proof covering every native tool path. Extra observed tool activity cannot pass.

The negative report requires zero searchLaunches, zero blockedLookupAttempts,
queryConfirmed false and all ten negative checks passed. Decline needs a sent
failure reply and completed terminal; cancel needs native interrupted. No pending
consent remains at exit; the verifier does not replay the nonce to prove this.
EOF/wrong action/timeout cannot stand in for the requested explicit choice.
Scratch/native thread remain retained, actual model metadata may be unknown,
and g3Passed remains false. On 2026-12-01 the user-run decline case passed all ten
negative checks at runtime c2c9e970/verifier 15699fb3: one work turn, one proposal,
zero launches/blocked attempts, queryConfirmed false and completed terminal.
The separate user-run cancel case subsequently passed all ten negative checks
at the same runtime/verifier hashes with native interrupted terminal, one work
turn, zero launches/blocked attempts and queryConfirmed false. In-flight HTTP
cancellation and broader failure/lifecycle gates remain open.
