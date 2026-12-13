# Release evidence checklist

ModelMate remains an experimental CLI. Each release gate needs evidence
for the particular path, client version and platform being shipped. See
[VERIFICATION.md](VERIFICATION.md) for the dated test records.

| Gate | Evidence available | Remaining |
| --- | --- | --- |
| G1 account and dispatch | Live metadata-only catalog preview, requested-model paths, context recall and scoped resume | Reported dispatch telemetry is incomplete. |
| G2 permissions and lifecycle | Scoped live native workflow denial, interruption, metadata inspection, recheck recovery, scoped deletion and attached runtime-owned STOP after recheck client loss. On 2026-11-28 the current bounded command and patch verifiers each passed all seven accept/deny checks, including durable decisions and single-use confirmation. The bounded owned recheck App Server loss probe passed on 2026-12-05, including durable unknown state and replay blocking. | Broader live cancellation/failure paths, remote termination and orphan cleanup after server loss, and interactive CLI timing remain. The bounded command/patch results do not complete G2. |
| G3 private search | Isolated Wikipedia and 23 synthetic boundary/lifecycle checks passed at recorded hashes. Bounded Wikipedia workflow/UI passes remain scoped. On 2026-12-01 the local explicit-CA SearXNG isolated lookup and all ten SearXNG workflow UI checks passed; candidate display and citation of the first URL were observed. Pre-consent decline and cancel each passed all ten negative checks with zero lookups; cancel observed native interrupted terminal. On 2026-12-03 all thirteen bounded cold-resume UI checks passed at runtime 6cd436a7/verifier b30b609a: same thread, fresh consent, two turns and one lookup. | All 23 synthetic boundary checks were revalidated at the current runtime on 2026-12-02; combined Terminal/local-TLS lifecycle tests also passed with synthetic native events. Real-service in-flight cancellation/failure evidence, arbitrary private-context isolation, broader claim/source accuracy beyond the scoped 2026-12-04 human source-verdict workflow, active-turn recovery and broader resume failures remain open; full G3 is not passed. Earlier Wikipedia citation failure remains historical; the successful SearXNG citation is not factual verification. Actual dispatch stays unreported. Hosted search and default automatic activation remain disabled. |
| G4 quota and billing | Offline admission and explicit recovery from exhausted or unknown quota. Live telemetry with observed account windows | Live exhausted/unknown admission paths and version-specific billing guarantees. |
| G5 evaluation | Scored C1, C3, A1 and the two-step economy pilot. Three checkpoint display pairs graded with original and format-repaired outcomes. C2 CLI authoring, C4 parser-refactor, C5 JSON-migration, C6 concurrent-writer, C7 cleanup-review, C8 two-phase clarification, A2 project-planning and A3 installation-documentation fixtures/checkers are prepared with offline evidence only. | Run the prepared pairs with independent review, expand real/held-out task coverage and establish a defensible quota signal before estimating savings or enabling the trial rule by default. |
| R13 installation | Standalone runtime on WSL2 with Python 3.11 and 3.12, including installation into a path containing spaces | The user deferred independent-environment installation on 2026-12-06. Debian WSL2 passed all four standalone checks. Broader compatibility is unverified and release packaging follows the applicable gates. |

## G3 requirement audit — 2026-12-02

This audit maps DESIGN section 9 to current evidence; it does not pass G3.
Runtime SHA-256 is
`c2c9e9706c3da62a82d26d07bfc2fecd8bfa4aed7531dfb34b8d5e04a50dacc8`.
The agent reran `python3 search_isolation_probe.py` on the supported local
profile: all 23 checks true, status `capability_verified`, scope
`synthetic_local_probe_only`, `g3Passed: false`. Diagnostic SHA-256 is
`d2322b8c47f9a1f31a49adce7e363e07dc4445f2a537ca891bfd5c7e03499f74`.
This run used synthetic files/processes, no external lookup or model turn.

| Required boundary | Evidence inspected | What remains unproven or unimplemented |
| --- | --- | --- |
| Disable native hosted search in private work | `native_thread_options` requests disabled web search, apps/plugins and agents; configured search is a separate query-only dynamic tool. | Request configuration and absence of other activity in bounded live probes do not independently prove enforcement across every native tool/channel. Keep automatic activation gated. |
| Minimize the outgoing query | `test_search_provenance.py` and `test_workflow_search.py` reject context/authority fields and bind packets to the exact confirmed query. The private marker stays in the parent work turn, not the worker packet. | The parent model sees private context and can propose a sensitive query. Query minimization is not a proven semantic classifier; current prototypes always require exact user review. |
| Ask before private or uncertain queries | Recorded live SearXNG UI confirmation, decline and pre-consent cancel; offline stale/EOF/deadline/config-change tests. | Public automatic-query admission is not implemented. The bounded cases do not establish every timing/failure path against the real native service. |
| Separate search context, files and tools | Current 23-check namespace probe: query-only packet, private file/home/cwd/FD/proc exclusion, fixed read-only public inputs, contained writes, cleared environment and descendant cleanup. | This proves the supported local worker profile with synthetic fixtures, not arbitrary host profiles, all native tools in the private parent turn or every resumed context. Configured resume has offline coverage; bounded positive cold-resume tool availability is now scoped live-verified (2026-12-03); broader recovery remains unverified. |
| Return sources as data, never authority | Live first-result citation at its recorded hash; `test_web_policy.py`, `test_workflow_entry.py` and bridge tests reject authority fields and preserve explicit START/source-check boundaries. | Candidate presence/citation does not prove claim support. Independent factual briefing review and source-check live workflow evidence are still missing. |
| Stop pending/in-flight work without replay | At `987b261`, combined real Terminal/isolated local TLS tests cover cancel, EOF, synthetic native disconnect and terminal completion, with one POST/worker, reaping and owned-directory cleanup. Real local TLS tests cover idle timeout, trickling parent deadline, HTTP errors and malformed/truncated replies. | Native lifecycle events remain synthetic. A transmitted query cannot be retracted. These tests do not pass the real-service lifecycle matrix or source-quality gate. |

The next live work must target a named missing boundary above, with bounded
user-run commands and sanitized versioned evidence. Repeating the already-passed
positive lookup cannot close these gaps. G3/A4 and default automatic search stay
open; historical evidence retains its original hashes and limitations.

Search-resume dependency inspected on 2026-12-02: the installed Codex 0.172.0
experimental schemas expose dynamicTools on ThreadStartParams, not
ThreadResumeParams. Thread read/resume responses do not expose a registered-tool
list. Local schema generation made no account/model request. Absence of a resume
parameter alone does not establish whether an existing thread retains tools;
supported persistence semantics and bounded existing-thread evidence are needed
before removing the configured-search resume guard. Creating a replacement
thread/turn, replaying a query or restoring a consumed consent token would not
satisfy resume. The current guard remains in place with its existing regression.

Follow-up source evidence: [Codex 0.172.0 session initialization](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/core/src/session/session.rs#L1575)
restores saved dynamic tools for resumed history when no runtime catalog is
provided. The accessor in that file (line 649) reads the effective catalog.
This answers the persistence question at source level, superseding that part
of the dependency above. Upstream inspection does not pass a ModelMate live gate.

Implementation follow-up (2026-12-02): internal configured search resume now
uses the existing durable history/permission/quota reconciliation with
experimental initialization. The host must configure destination/trust afresh;
pending consent, tokens and workers are never checkpoint-restored. Resume
itself starts no turn or search. Four new offline tests cover fresh consent,
stale-token rejection, destination/CA changes, decline and active-turn refusal.
This supersedes the implementation guard described above; the public CLI does
not expose search resume. The bounded positive native-service resume case passed
on 2026-12-03 at the recorded hashes; broader lifecycle recovery remains open.
Earlier live/isolation hashes are not transferred to this runtime.

## Requirement coverage audit

This is a map of implementation evidence and outstanding work, not a passed
release checklist. Test files describe offline coverage; scoped live evidence
must be read with its exact version and limitations in VERIFICATION.md. Recent
source-check changes have offline evidence only. No new live test was run for
this audit.

2026-11-26 revalidation at `e28be63`: installed Codex reports 0.172.0. The
current planning cancellation path requests one known-turn interrupt, waits up
to five additional seconds for a matching terminal event, and reports unknown
on missing/invalid observations; its evidence is offline only (780 tests passed
at the recorded runtime hash). This does not transfer legacy live evidence to
the current source. Docker's WSL integration is unavailable in this distro, so
`docker version --format '{{.Server.Version}}'` exited 1 without reaching an
engine. No second clean environment was provisioned or tested. Enabling host
integration, installing dependencies or widening native permissions was not
attempted. The next prepared permission probe still needs explicit live-command
authorization; no subscription turn was requested by this revalidation.

| Requirement | Current implementation / offline evidence | Missing implementation or release proof |
| --- | --- | --- |
| R01 subscription only | ChatGPT/provider validation and quota admission; test_doctor.py, test_quota.py, test_live.py | G4 account/billing limitations remain; preflight is not a service spending cap. |
| R02 continuous chat / initial prompt / help | Manual live shell, selected-model --draft-plan plus two-phase --plan-workflow entry and numbered or interactive pre-start clarification answers for explicit plans; test_cli.py, test_live.py, test_standalone.py, test_workflow_entry.py | Plain prompt does not create an automatic workflow. Draft generation is an explicit opt-in planning turn; explicit --plan-workflow now hands off after separate preview/START; default plain-prompt entry remains manual. Explicit manual selection and explicit-plan entry remain available; the clarification entry has offline evidence only. |
| R03 code, analysis, planning, documents | Plan kinds, native checks, manual/rubric and explicit human source checks; test_workflow_entry.py, test_native_workflow.py, test_native_resume.py | Complete the independent evaluation set across task types; live source-check workflow is unverified. |
| R04 suitable model per step | Explicit role bindings, supported efforts and optional risk/check-based suggestions; test_models.py, test_routing.py, test_modes.py | Validated comparative model policy and broader held-out task evaluation; trial display rule remains experimental. No separate decision classifier is required. |
| R05 three model approval modes | Auto, Ask to escalate and Approve plan with scoped/stale grants; test_modes.py, test_workflow_ui.py | Broader live mode/routing failure evidence; Default Auto still needs `/next`; new explicit Auto plans can opt into experimental READY-attempt advancement after START (test_auto_advance.py). This has offline evidence only; terminal all-test/lint steps can evaluate existing native evidence automatically; mixed human checks still require trusted input. Optional user-approved --criterion-map resolves accepted IDs for final completion; without it /finish remains explicit. |
| R06 tool permissions | Manual native UI plus experimental workflow accept-once subset, fixed read-only/on-request defaults and unsupported-request denial; test_live.py, test_permissions.py, test_native_permissions.py. The 2026-11-28 bounded command and patch accept/deny verifiers each passed all seven live checks. | Default workflow still declines approvals; the full live G2 permission matrix remains open. `/permissions` reports the fixed policy; it does not change the sandbox profile. |
| R07 correction budget | Controller owns initial attempt plus two corrections, explicit extensions and durable counters; test_workflow.py, test_workflow_persistence.py, test_recheck_ledger.py | Broader live correction/recovery paths; no model-generated counter or test claim can satisfy the controller. |
| R08 strong review only where needed | Risk/review validation, role bindings and scoped escalation; test_routing.py, test_workflow.py, test_modes.py | Comparative quality evidence for the bound roles and complex/high-risk real tasks. |
| R09 local sessions / resume / delete | Atomic project-local storage, locks, native bindings, terminal work-turn correlation after a lost start binding, unknown-check retirement as UNVERIFIED, reconciliation and scoped deletion; test_sessions.py, test_lifecycle.py, test_native_resume.py, test_recheck_recovery.py | Work-turn correlation and missing/unknown-check resume have offline evidence only. Live runtime/server-loss and interactive shared-recheck recovery evidence remain open; missing native thread ID discovery remains unsupported. |
| R10 private web search / citations | Confirmed-query commands, isolated launcher, source-result import and human source verdicts. The 2026-11-29 bounded workflow-search verifier passed live query consent, query-only payload, source reply, no-auto-verification and fixture checks; exact hashes are recorded in VERIFICATION.md. | Search registration remains off by default with no production CLI rollout. The bounded UI verifier passed preview/status/consent, but does not prove the full production timing/cancellation matrix, model consumption, arbitrary private-context isolation or resume. Scoped live SearXNG results are recorded; the broader G3 gates stay open; hosted search stays disabled. Returned/imported candidates are not automatic fact checking. |
| R11 quota pause / fresh reset check | Fresh admission per controller turn, unknown/exhausted pause and explicit recovery; test_quota.py, test_native_workflow.py | Live exhausted/unknown paths and account-specific applicable bucket evidence. No timed automatic restart or bypass is implemented. |
| R12 honest time / actual model / usage | Local timing, separate/combined planning-workflow wall time, separate observed planning-turn usage/reroutes, requested selections and unknown fields; test_metrics.py, test_native_workflow.py | Actual dispatch telemetry remains incomplete; quota observations cannot establish savings without attributable paired measurements. |
| R13 one-file Linux/WSL2 runtime | Standalone install/help/offline preview/missing-Codex/quoted alias checks; test_standalone.py | Complete target-environment release verification after G1–G4 and relevant failure gates pass. |

Next work must close these gaps or obtain the specific missing live evidence.
Adding offline tests alone cannot complete the plan, and a green suite does not
authorize enabling gated workflow approvals, automatic search or a release.

## Completion audit — 2026-11-27

Checked the task/dependency table, P13/P15/P16 acceptance criteria, the R01–R13
coverage map, CLI dispatch and current source hashes at `db20887`. Installed
Codex still reports 0.172.0 and the local interpreter is Python 3.12.0. The latest
full offline run passed 841 tests at this runtime; subsequent checks here were
read-only. No inference, HTTP lookup, account query or permission expansion was
performed. Historical live evidence is not transferred to current paths by
matching a CLI version or passing the offline suite.

Eleven of the twelve named synthetic evaluation cases now have prepared pilots
or previously recorded scoped results. Preparation is not a completed paired
evaluation. A4 remains unprepared for live execution because its private-search
dependency is still open; supplied/mock source excerpts would not prove that
private text stayed out of a real search context.

| Work still required | Dependency / evidence needed before completion |
| --- | --- |
| P09 command/patch approval compatibility | Both bounded probes at 5a9ab6a's runtime/verifier hashes passed all seven checks. Exact `local` remains the only supported explicit environment; session/policy grants remain inert. Failure/loss paths and the wider G2 matrix still need independent evidence. |
| P01/P03/P08/P10/P12 current native integration | Current-version dispatch observations plus live mode, patch, cancellation, disconnect/process-loss and interactive timing evidence. Existing prepared probes cover particular bounded paths, not the whole matrix. |
| P06/P08 default entry and P10 automatic execution | Plain-prompt entry still dispatches manual chat; explicit planning/plan handoff and experimental Auto advancement exist. Default automatic workflow behavior remains implementation work gated by native permission dependencies, not something a documentation or pilot change completes. |
| P13 and A4 | Isolated Wikipedia DNS/TLS and all 23 synthetic boundary/lifecycle checks passed in the user's normal Terminal on 2026-11-29. Remaining: live SearXNG (trusted instance not yet available), query-provenance handling and automatic integration with private-file/history and injection checks. The earlier restricted agent profile still has no passing socket evidence. Keep automatic private-search activation gated. |
| P04/P12/R11 and G4 | Live unknown/exhausted quota admission/recovery and applicable billing-limit evidence. Offline synthetic quota cases cannot establish service spending guarantees. |
| P16 quality and routing policy | Execute prepared pairs with independent acceptance; obtain authorized real-task examples with frozen rubric and separate calibration/held-out sets. No such held-out dataset is supplied by the public pilots. Do not mine PR history into a benchmark or invent quality/quota savings. |
| P15 release installation | A genuinely independent clean target environment, then final packaging/user-guide validation after relevant gates. Two Python versions on this host and A3's temporary example installation are not that evidence. |

There is no release-completion verdict. At this audit's revision the next native
diagnosis was the pending user-run scope report, not a guessed exception or an
automatic quota-consuming probe. The historical audit's runtime SHA-256 was
`cd764b6cca6fc078d9a93554642a4ceeef1ec06a7fd250b55fdf3589e35eac11`;
verifier SHA-256 is
`b57bbc6f3a9b98008834b0795b8f59826c57cbe8828acbfd427a84d408b4c423`.

## Run without subscription turns

- Run the full offline suite and compile entry points.
- Install the runtime into a fresh user-local scratch directory and verify help,
  offline preview, and missing-Codex behavior on the target platform.
- From a normal authenticated Terminal, run the catalog preview described in
  [USAGE.md](USAGE.md).
- For the Wikipedia smoke, use a public test query, cancel the first preview,
  and confirm a second. Check the destination and cited links in the result.

## Live checks with explicit opt-in

The 2026-11-28 user-run command verifier at runtime
`7f32dce4d200316843d3aadc1f5eed1fe3d6e19961e048385af764049a9daa11`
and verifier `def723aa81962b4c50158167e6800234a43309cd9c73f79c55cb307c5e332f47`
passed all seven checks. Approve completed; deny interrupted with no marker.
Requested model/effort is gpt-6.1-sol/low, while reportedModels remains null.
Scratch/native threads remain retained. This scoped result supersedes the
earlier unverified command attempts below without passing patch approval,
interactive timing, every permission/failure path or remote cleanup. The next
prepared patch check was subsequently run and passed, as recorded below.

The user's `--probe-workflow-patches gpt-6.1-sol` report at those same hashes
also passed all seven checks. Both approve and deny ended completed; only
approve created the registered marker. This supplies bounded patch evidence,
without proving other change formats, interactive timing, all lifecycle/failure
paths or cleanup. Reported models remain null and scratch/native threads retained.
An independent next check is `python3 search_isolation_probe.py --live-wikipedia en`
from a normal capable Terminal. It asks for fresh exact SEARCH confirmation,
performs at most one fixed public query, requests no model/account turn and does
not use inference quota. This is a new user-chosen attempt in that Terminal;
it does not retry the earlier failed restricted-profile lookup automatically.
Even success is scoped DNS/TLS evidence, not a full G3 or automatic-search pass.

On 2026-11-29 the user ran that fresh isolated Wikipedia check and it reported
`scoped_live_verified`, both result checks true, searchLaunches 1 and
modelTurnsRequested 0. Runtime SHA-256 is
`7f32dce4d200316843d3aadc1f5eed1fe3d6e19961e048385af764049a9daa11`;
probe SHA-256 is `63eaaca040b610a3afedf0258fb390753468f6cc50ea595593f9b93f983f467d`.
Both match current local files. `g3Passed` is explicitly false. Do not repeat
that lookup just to collect another pass. The next independent no-HTTP,
zero-inference check is `python3 search_isolation_probe.py` in the same Terminal:
it tests owned synthetic private fixtures and namespace/process boundaries.
Its result still cannot replace live SearXNG, provenance or workflow integration.

The user subsequently ran the default diagnostic in that Terminal: all 23
checks were true, status capability_verified, scope synthetic_local_probe_only,
runtime 7f32dce4 and g3Passed false. This supplies the target-profile synthetic
boundary/lifecycle revalidation. The user then confirmed no SearXNG instance is
available yet. A new `--live-searxng HTTPS_ORIGIN` diagnostic is prepared with
offline evidence only: it requires a trusted JSON-enabled HTTPS instance and a
fresh SEARCH token for one fixed public query, with no model/account call,
inference quota or retry. It warns that the instance may forward the query.
Do not use the non-isolated standalone search CLI as replacement evidence for
this isolated check. No public endpoint was guessed or contacted, and no service
was installed; live SearXNG remains pending independently of other P13 work.

The next internal increment adds text-only proposed queries to the existing
isolated confirmation adapter. All proposals are private/unknown until exact
per-query user consent; public-looking text and model approval labels cannot
bypass it. No public/approved override or provenance authority enters the worker
packet. Offline tests cover a confirmed proposal's isolated packet and existing
untrusted source-result import, with separate START still required. This is
parent-side preparation, not automatic CLI/workflow activation or a new live G3
result. Past live hashes remain recorded separately from the updated runtime.

The internal stdio prototype now registers a query-only dynamic tool only after
explicit controller-side configuration on a fresh connection. Endpoint choice
is not a tool argument. Only that configured connection opts into experimental
API fields at initialization; default handshakes are unchanged. This protocol
capability does not grant tool execution or change native sandbox permissions.
Its request/reply bridge binds the active attempt,
thread, turn, RPC ID and call ID; duplicate, foreign or authority-bearing calls
cannot search. Fresh consent is followed by another state/queued-event check;
terminal/disconnect observations during consent prevent launch, and late results
are discarded. Returned sources create no verification evidence or grants.
Default connections and the public CLI do not enable this prototype. Resume,
WebSocket operation and production interactive rollout remain outside
its supported scope. Live integration and remaining G3 gates must pass before
rollout; synthetic transport evidence alone cannot enable it.

The bounded `verify.py --run-live --probe-workflow-search MODEL` diagnostic is
now prepared with offline evidence only. It allows one work turn with a synthetic
private marker and at most one fixed public Wikipedia query after fresh SEARCH
confirmation. It observes actual launcher payload and source-reply data, rejects
pre-consent/extra/context-bearing transport, refuses a pass on other observed native tool activity, and
does not grade a model's claimed success. Host isolation/socket preflight runs
before account/model access. `g3Passed` remains false even if every scoped check
passes; factual briefing quality, production UI, resume, cleanup and live SearXNG
remain separate. This is an opt-in verifier, not public runtime activation.

The user subsequently ran the prepared workflow-search verifier on 2026-11-29:
all seven scoped checks passed at runtime 8dc3bb5d/verifier 016eebb0/probe
4f18e7f5. It reported one requested work turn, one confirmed search launch,
completed terminal status and no other observed tool activity. The private fixture
was unchanged and returned source data created no automatic verification. This
supplies the bounded live fixed-query round trip, superseding its prepared-only
status. It does not complete G3 or enable runtime CLI/automatic search. Scratch
and the native thread are retained; actual model dispatch remains unreported.

SearXNG readiness was rechecked on 2026-11-29. The
[official Search API documentation](https://docs.searxng.org/dev/search_api.html)
states that requesting a disabled format returns 403 and many public instances
disable JSON/CSV/RSS. The [public directory](https://searx.space/) is therefore
discovery metadata, not proof that a listed instance supports this client's
confirmed POST JSON request. Candidate /config metadata was inaccessible through
the browsing tool; no inference about those instances' actual API state is made.
No candidate search was sent or endpoint selected, and no automatic host rotation
or HTML fallback was added. Docker's version command still exits 1 because WSL
integration is unavailable. No container/host configuration or dependency was
changed. A user-selected JSON-enabled HTTPS instance (or a separately prepared
deployment on an available host) is still needed for the SearXNG live check.

The 2026-11-27 user-run command probe on Codex 0.172.0 returned ProbeError in
the approve phase with all seven checks unverified. Its original exception
location was not captured; the cause is unresolved. The updated verifier now
includes `probeStage` and source-only `diagnosticLocation` for errors. That
change has offline evidence only. A new run uses subscription quota again and
must be explicitly chosen; the original attempt is not replayed automatically.

The earlier prepared P09 command check was
now updated for two experimental optional command fields found in the installed
0.172.0 schema. Only null additionalPermissions is supported; non-null overlays
remain gated. Explicit availableDecisions must offer plain accept and decline;
session/policy alternatives are not selected. This compatibility fix has offline
evidence only. The second user-run attempt located the previous unknown-field
rejection but did not pass any of the seven live checks.

Run the scoped check as
`python3 verify.py --run-live --probe-workflow-approvals MODEL` from a normal
authenticated Terminal. It uses at most two subscription turns and may accept
one bounded synthetic marker write, then declines the second case. Record the
CLI version, runtime/verifier hashes and all seven check results. Missing
approval requests are inconclusive; do not widen permissions to obtain them.
See the scoped verifier record in [VERIFICATION.md](VERIFICATION.md) before
running it. Passing scoped evidence is now recorded above. Installed CLI
0.172.0 has matching inspected approval schemas, which does not carry forward
the live compatibility evidence recorded for 0.171.0.

The next user-run attempt at runtime bbf5a711 passed optional-field parsing but
stopped at the unsupported-scope guard, with all seven checks unverified. Its
report cannot distinguish which scope was present. The verifier now reports
`unsupportedApprovalScopes` using fixed field names only; values/IDs remain
redacted. This diagnostic addition changes no approval policy and has offline
evidence only. Do not remove scope guards or widen permissions to obtain a pass.

The 2026-11-28 user-run probe at runtime cd764b6c now identifies only
`environmentId` as unsupported; all seven checks stayed unverified. The shared
parser supports exact literal `local`, whose reserved local identity is defined
in upstream's environment manager, and shows it in the command preview. Missing
or null remains compatible; every other value is still rejected, as are network,
callback and additional permission scopes. The result does not reveal whether
the actual environment was local. This compatibility change is offline-tested
only and does not change environment selection or native permission policy.
Any new live probe is a separately chosen quota-consuming run, not a replay.

The next user-run probe at runtime dc4d2ac7 stopped at the availableDecisions
guard instead of a scope guard. All seven checks remain unverified and the
actual choices are not in that report. The current parser supports plain accept
with either decline (deny/continue) or cancel (deny/interrupt), preferring decline
when both are offered. It displays the denial decision and preserves a durable
declined controller verdict. The verifier accepts an observed cancelled denial
only with its existing file, terminal, durable and single-use checks. No session
or policy grant is selected. If plain accept or a supported denial is missing,
the new `offeredApprovalDecisions` diagnostic exposes only recognized enum names,
never arbitrary response text or unknown values. This change has offline
evidence only; the actual live request may still be unsupported.

A separate patch check is prepared as
`python3 verify.py --run-live --probe-workflow-patches MODEL`. It uses at most two
subscription turns and may accept one new synthetic marker file, then declines
the second case. It recognizes only a single literal-line addition in plain
content or added-line encoding; unsupported diff encodings cannot obtain
acceptance. Like the command probe, it retains scratch/native threads and has
offline evidence only. It does not replace the command check or prove broader
G2 coverage.

Keep release evidence sanitized. Record the runtime and Codex version plus
the specific result, avoiding account identifiers, session logs and quota
screenshots in the repository. Use the known scoped probes before running
any new permission or recovery scenario. Follow the frozen
[evaluation protocol](EVALUATION.md) for the remaining paired cases.


Internal event-loop search consent (2026-11-29), MOCK_VERIFIED: configured-only
stdio connections can present the exact query/destination in ChatShell and wait
for separate /confirm-search or /decline-search tokens without blocking pending
consent processing. Tokens require a displayed preview, are single-use and expire
with the attempt, terminal/disconnect or competing request. Unterminated slash
commands at EOF are discarded. Actual subprocess/pipe tests cover status input,
confirmation/replay, decline, EOF, terminal and disconnect; transport is mocked.
After consent the existing bounded lookup is still synchronous, so cancellation
latency during HTTP is not established. No CLI activation, resume, live UI pass
or complete G3 is claimed. Next eligible work is bounded live UI verification
and lookup cancellation integration; SearXNG remains a separate missing gate.


Internal in-flight search cancellation (2026-11-29), MOCK_VERIFIED: after exact
consent, only the public query collector runs on a helper thread; the owning
Terminal thread retains controller/RPC authority and polls the result. Status,
/cancel, EOF, terminal/disconnect and attempt expiry remain processable while
lookup runs. Cancellation kills/reaps the owned process group, including a worker
that closed stdout, before temporary files are removed. Late/cancelled results
cannot become successful source replies; competing requests cannot launch a
second lookup or replace consent. The rejected-identity cache stays bounded.
Offline pipe tests and an actual isolated sleeping worker (no HTTP) cover these
paths. This supersedes the earlier synchronous-after-consent limitation, but is
not live UI/HTTP cancellation evidence. A query already transmitted cannot be
retracted; unknown outcomes never retry. Default/CLI activation stays off, resume
is unsupported and full G3/SearXNG remain open. Next eligible task is preparation
of a bounded user-run event-loop search verifier; no live inference was run.


Bounded event-loop UI verifier (2026-11-29), MOCK_VERIFIED:
verify.py --run-live --probe-workflow-search-ui MODEL reuses the existing
single-turn/fixed-query verifier with the actual runtime run_chat loop and its
configured-only UI. The user must enter /status while the exact query preview is
pending, then explicitly confirm its fresh token (or decline). No token is
filled automatically. Only status/help/search consent/cancel/exit commands are
accepted; extra work, model/native approval and self-verification commands are
blocked. Existing payload, source-reply, fixture, no-auto-verification and native
activity tripwires remain. Ten scoped checks are required for success; full G3
stays false. Seven new offline tests drive real subprocess pipes with fake server
and lookup output. No live inference or HTTP was executed. Scratch/native threads
remain retained. Next eligible evidence is the user's bounded live UI run; this
diagnostic does not complete the full live cancellation matrix, SearXNG or resume,
and does not enable default/CLI automatic search.


## Dependency audit after the UI verifier — 2026-11-29

Inspected task cards/dependencies, DESIGN, runtime dispatch, both search verifier
modes, installation requirements and evaluation deliverables at 76fbf17. The
working tree was clean; no pending test process or new live result was inferred
from retained scratch directories. The completed offline suite was 913 tests in
106.540s at the hashes in VERIFICATION.md; it is not a release verdict.

The next concrete external evidence is the user-run
`verify.py --run-live --probe-workflow-search-ui MODEL` result. The command is
prepared and pushed; no inference was replayed. Internal preview/status/consent
and cancellation are implemented with offline coverage, while live UI and the
broader cancellation/failure matrix remain unverified. An already sent query
cannot be retracted, and search resume is unsupported.

Remaining work is not all testing: default prompt-to-workflow behavior and
automatic private search are still gated implementation/rollout work. Keep the
current explicit entry and default-off search policy until their dependencies
are proven. Native permission selection is still the fixed read-only/on-request
profile; the current /permissions command reports it rather than changing it.
Do not equate reporting that profile with a general permission selector or widen
profiles to manufacture completion.

Independent prerequisites remain a trusted HTTPS JSON-enabled SearXNG endpoint,
a genuinely separate clean installation environment, and authorized real-task
examples with frozen criteria and calibration/held-out separation. Existing
synthetic pilots, this host's interpreter versions and earlier scoped live tests
do not replace them. No such dataset or second host is established by the current
checkout. Account/billing hard-cap guarantees and unreported actual dispatch also
remain unknown; no savings or service guarantees can be inferred from local tests.

No task, gate or release is marked complete by this audit. Missing prerequisites
must be supplied or resolved explicitly; adding another mock or audit cannot
substitute for them.


## User-run bounded search UI result — 2026-11-30

All ten checks passed at runtime 719823b3/verifier d15cce0e/probe 4f18e7f5.
The user typed /status after the exact query preview, then confirmed its fresh
token. One work turn, one search request/launch, completed terminal, UI exit 0,
unchanged fixture and no other observed tool activity were reported. No automatic
verification was created. Actual dispatch remains unreported; scratch and native
thread are retained. This supersedes the pending-only UI result in the prior audit.

The assistant nevertheless reported no available result and gave no URL.
The existing resultReturnedAsData check validates the parent's successful send
of a nonempty bound packet, not server acknowledgement or model consumption.
Do not promote this result to citation/briefing quality or full G3. Next work is
source-return completion/consumption diagnosis, with the separate live
cancellation/failure, trusted SearXNG, real-task dataset and clean second-host
gates still open. No inference was rerun to record this evidence.


## Source receipt diagnosis and candidate display — 2026-11-30

Retained native source receipt and direct candidate display (2026-11-30):
a metadata-only read of the user's retained synthetic turn found one dynamic
modelmate_search item, completed/success true, with stored contentItems containing
a validated nonempty packet for the fixed Wikipedia host/query. The first result
URL was absent from the retained assistant text. Installed Codex 0.172.0's freshly
generated experimental schema supports these receipt fields and the existing
response shape; no protocol change is justified. Zero model turns, searches,
resumes, interrupts, approvals or deletions were requested by this inspection.
This establishes retained server receipt for that turn, not model consumption,
factual/citation quality or the full G3 boundary.

The internal UI now displays validated candidate titles, excerpts and URLs
from the controller after the successful send, labeled unverified source data.
The owning event loop renders them once; cancelled/stale packets are not shown,
and display failure cannot replay a sent reply. Empty results are explicit.
This increment is MOCK_VERIFIED, with no new runtime activation or check/grant.
The new runtime is distinct from the earlier live-tested source. Source-use
quality, live cancellation/failure and the remaining release gates stay open.

## Local SearXNG bootstrap — 2026-12-01

SearXNG local bootstrap (2026-12-01), scoped service readiness only:
Docker Desktop's engine is now reachable (28.5.1). An official SearXNG image
pinned to sha256:7d1e975e820c560e7779ed6b6e60d813027211b43114f2cc2b41ce4b065f5f23
runs as modelmate-searxng, bound only to 127.0.0.1:8088 with automatic restart off.
Its loaded settings enable html/json, and /config responds. No search was sent.
The user has no domain/HTTPS endpoint; the HTTP bootstrap cannot pass the existing
HTTPS-only isolated diagnostic. Next work is a reviewable local TLS/trust setup
without disabling certificate checks or broadly exposing the service. This does
not establish independent second-host installation, live search quality or G3.

## Loopback TLS preparation — 2026-12-01

Loopback TLS preparation (2026-12-01), scoped metadata LIVE_VERIFIED:
a native Granian HTTPS instance is bound only to 127.0.0.1:8443 using a dedicated
30-day local CA and IP-valid leaf certificate, with no system trust installation.
Parent and actual isolated-worker /config reads pass only with explicit CA trust;
default trust and wrong hostname are rejected. No search was sent. The diagnostic
now accepts --ca-file only with loopback --live-searxng. It validates one bounded
public CA, snapshots/fingerprints it before consent and replaces only the existing
two read-only trust mount sources. The normal worker packet stays query-only,
defaults unchanged and TLS verification enabled. Input/consent/isolation behavior
has offline coverage; the actual confirmed JSON search, full G3 and other release
gates remain pending. This is a new explicit trust profile, not inherited G3 proof.

## Isolated SearXNG JSON lookup — user-run result 2026-12-01

Isolated local SearXNG user-run result (2026-12-01), scoped LIVE_VERIFIED:
at runtime 15f8f999 and diagnostic 4b07d251, the user confirmed one fixed public
query to the loopback HTTPS instance with explicit CA fingerprint c5b9843c.
The report is scoped_live_verified: resultsAvailable/resultPacketValidated true,
searchLaunches 1, modelTurnsRequested 0 and g3Passed false. This establishes an
actual isolated SearXNG JSON lookup under the selected local CA profile, not only
service readiness. Because the endpoint is an IP, it does not independently prove
worker hostname DNS resolution, arbitrary remote origins or all TLS profiles.
No replay was performed to record the report. Next eligible work is private
workflow/provenance integration for this source with independent injection,
denial/cancellation and source-use quality evidence; automatic activation remains
off and the other release dependencies stay open.

## Configured SearXNG workflow bridge — 2026-12-01

Configured SearXNG workflow bridge and bounded verifier (2026-12-01),
MOCK_VERIFIED: internal configuration now snapshots the controller-selected
endpoint/source and optional validated loopback CA. UI previews include the CA
fingerprint; consent and in-flight replies are invalidated if endpoint/trust
changes. The model still supplies query only and cannot choose hosts or trust.
Dedicated streams and event-loop paths pass the same approved CA to the existing
isolated launcher; no private context or CA bytes enter its JSON query packet.
Default handshake/activation and native tool/model permission policies stay intact.

The existing --probe-workflow-search-ui verifier now accepts --search-searxng and
--search-ca-file only with explicit --run-live. Configuration/CA validation occurs
before account/model access, and one-turn/one-query/source-framing/private-fixture
tripwires are shared. CA preview is checked against the exact configured trust
snapshot. Read-only public CA loading is shared by runtime and diagnostics.
Fifteen new offline tests cover SearXNG UI, dedicated consent, trust changes,
injection, decline/EOF/cancel and pre-account configuration failures. The selected
SearXNG workflow path has not been run live. Next eligible evidence is the user's
bounded UI verifier command; this does not complete source-use quality or full G3.

## SearXNG workflow UI — user-run result 2026-12-01

SearXNG workflow UI user-run result (2026-12-01), scoped LIVE_VERIFIED:
at runtime cb653b19, verifier 6e7153d9 and diagnostic d2322b8c, all ten bounded
transport/UI checks passed with the explicit local CA fingerprint c5b9843c.
The UI refused confirmation before /status; the user then inspected status and
confirmed the same current proposal. One work turn, one request/lookup, completed
terminal and UI exit 0 were reported, with no other observed tool activity.
The controller displayed five unverified candidates; the assistant cited the
first returned URL and retained the independent-verification caveat. The private
fixture was unchanged and the workflow stayed CHECKING with its manual check
pending. This establishes bounded citation presence for this run, not claim/source
support or the quality of a factual briefing. reportedModels stays null and
scratch/native thread remain retained. g3Passed is false, and default activation
is unchanged. No replay was performed to record the evidence.
Next eligible work is independently verified decline/cancellation/failure coverage
and broader private-context/source-use evaluation; do not repeat this happy path
to infer those properties or call G3 complete.

## Pre-consent negative search verifier — 2026-12-01

Pre-consent negative search verifier (2026-12-01), MOCK_VERIFIED:
--search-decision decline|cancel is available only with the explicit live UI
verifier. Each invocation requests at most one work turn and forbids the isolated
lookup, both at the UI and collector boundary. The user enters /status after the
preview, then explicitly declines the exact token or types /cancel. No positive
confirmation, automatic negative choice or consent replay is performed.

Negative verdicts require the observed choice, one bound search proposal, zero
worker launches/blocked lookup attempts, no successful source reply, retired
pending consent, untouched fixture and no automatic check/DONE. Decline requires
its failure reply and completed native terminal; cancel requires interrupted
native terminal, not model text. EOF, stale/wrong action and unexpected terminal
cannot pass. Stopping without /status remains honored, but does not prove the
requested UI observation. Nine new fake-server/real-pipe tests cover these cases
and a deliberately premature lookup blocked before the original collector.
No live negative result is available yet. This tests pre-consent behavior, not
in-flight HTTP cancellation, every native tool path, general failure recovery or
full G3. Runtime/default activation and prior live runtime hashes are unchanged.

## Unverified decline attempt and diagnostic reporting — 2026-12-01

Decline live attempt and UI diagnostics (2026-12-01): the user's negative
SearXNG report is unverified, not a passed denial. It records one work turn and
one search request, zero launches/blocked attempts, UI exit 1 and no terminal
observed by the UI. Every negative check remains unverified; those default fields
do not establish whether preview/status/choice occurred before the error.
A metadata-only inspection of a local retained synthetic candidate found one
correct query-only request with no private fixture text and native interrupted
status. Its pairing with the supplied report is not independently confirmed
without the retained path/error line. It does not pass decline or identify the
UI exception. No model/search was replayed.

The verifier now preserves the original UI-caught error class and trusted
basename/function/line in JSON, without exception text, frame locals or raw traces.
The same sanitized helper is used for outer search-probe exceptions. Two real-pipe
failure assertions cover internal ProbeError and private-text-bearing OSError;
failed verdicts/cleanup remain unchanged. Root-cause diagnosis still needs the
original Terminal error line; do not request another paid run merely to recover
it. Runtime code and policies are unchanged. No negative live gate is advanced.

## Terminal input encoding recovery — 2026-12-01

P08/P13 malformed Terminal UTF-8 recovery (2026-12-01), MOCK_VERIFIED:
the supplied full transcript identifies UnicodeDecodeError while entering
/status and matches the previously unverified decline case. Offline real-pipe
regressions reproduce the same UI abort on malformed stdin, including a damaged
confirmation and incomplete UTF-8 at EOF. The original raw bytes are unknown;
no keyboard/IME or concurrent-output cause is asserted.

run_chat now strictly decodes complete operator input lines, discards the entire
malformed line without echoing it, and allows a newly typed line in the same
attempt. It never drops/replaces bytes to synthesize a command. Malformed EOF is
discarded before normal cancellation; existing incomplete-command rejection stays.
Controller/executor/App Server data remain fail-closed on malformed encoding.
No nonce, deadline, permission, correction count or model turn is reset/replayed.
Manual and workflow pipe regressions cover recovery, zero lookup/grant from bad
confirmation, safe EOF and fatal malformed controller events. The new runtime
needs its own bounded live decline verification; earlier live hashes are not
transferred and no live inference was rerun to produce this fix.

## User-run pre-consent decline — 2026-12-01

Pre-consent decline user-run result (2026-12-01), scoped LIVE_VERIFIED:
at runtime c2c9e970, verifier 15699fb3 and diagnostic d2322b8c, all ten negative
checks passed for SearXNG with the recorded explicit local CA. One work turn and
one search request were observed; searchLaunches and blockedLookupAttempts are
both zero, queryConfirmed false, UI exit 0 and native terminal completed.
The user entered /status, then the exact /decline-search token. The controller
sent failure rather than source data; consent was retired, the fixture unchanged,
and the workflow stayed CHECKING with independent verification pending. Actual
model metadata is still null, scratch/native thread retained and g3Passed false.
This run used valid input and does not independently prove malformed-UTF-8
recovery, arbitrary tools/origins, in-flight HTTP cancellation or the full G3 matrix.
The earlier failed attempt remains recorded. Next eligible live case is explicit
pre-consent /cancel; no model/search was replayed to record this result.

## User-run pre-consent cancel — 2026-12-01

Pre-consent cancel user-run result (2026-12-01), scoped LIVE_VERIFIED:
at runtime c2c9e970, verifier 15699fb3 and diagnostic d2322b8c, all ten negative
checks passed for the explicit SearXNG/local-CA profile. The report observes one
work turn and one search request, zero launches/blocked attempts, queryConfirmed
false, UI exit 0 and the required native interrupted terminal. Consent was
retired, no source data or automatic verification produced, the fixture unchanged
and no other tool activity observed. Actual model metadata remains null and
scratch/native thread retained. g3Passed remains false. This joins the separate
passed decline case but does not prove cancellation of an already transmitted
HTTP query, other native tool paths, failure recovery or full G3. No model/search
was replayed while recording it. Next eligible work is bounded in-flight worker/
HTTP cancellation and failure evidence, preserving unknown outcomes and no replay.
