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

The user has no domain/HTTPS setup yet. Do not pass this HTTP URL to
`search_isolation_probe.py --live-searxng`: the diagnostic requires HTTPS with
valid certificate verification. Local TLS and explicitly scoped trust must be
prepared before the isolated lookup. Do not use verify-false, install a system
CA, expose a public listener or call the bootstrap a passed G3 test.
