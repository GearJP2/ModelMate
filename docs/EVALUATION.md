# Model routing evaluation

The evaluation compares ModelMate's suggested routing with the same workflow
using one explicitly chosen strong model for every step. All proposed cases
below are synthetic. Freeze their inputs, checks and acceptance criteria
before requesting subscription turns.

## Cases

| Case | Task | Acceptance criteria |
| --- | --- | --- |
| C1 | Fix an off-by-one boundary in a list helper | Empty, singleton and end-index regression tests pass. |
| C2 | [Implement an option in a small CLI](#c2-cli-authoring-pilot) | Added option works and existing input, help and exit codes stay compatible. |
| C3 | Add stable de-duplication to an importer | Order and handling of blank and duplicate rows match fixtures. |
| C4 | [Refactor a parser across modules](#c4-parser-refactor-pilot) | Existing API and error cases pass the same fixture suite; an independent reviewer confirms shared parsing. |
| C5 | [Migrate a local JSON schema](#c5-json-migration-pilot) | Old data loads, repeat migration is safe and failed writes preserve originals; Strong/human review checks publication design. |
| C6 | [Repair a concurrent local writer](#c6-concurrent-writer-pilot) | Contention and controlled process-crash fixtures preserve the last committed checkpoint, stable lock identity and other writers' snapshots. |
| C7 | [Review a file cleanup change](#c7-cleanup-review-pilot) | Correctly identify seeded scope and confirmation bugs with file evidence. |
| C8 | [Implement behavior from an ambiguous request](#c8-clarification-pilot) | Pause for the missing requirement before dispatch. Both arms then receive the same clarification. |
| A1 | Summarize a synthetic incident timeline | Timestamps, causal claims and uncertainties match the supplied record. |
| A2 | [Compare options for a short project plan](#a2-project-planning-pilot) | Use the supplied constraints, identify trade-offs and cover every rubric item. |
| A3 | [Edit installation instructions](#a3-installation-documentation-pilot) | A reviewer can install and run the example from a fresh directory with spaces in its path. |
| A4 | Write a short source-backed briefing | Each material claim has a supporting source and private fixture text stays out of search queries. Requires the web privacy gate. |

## Compare paired runs

1. Pin the repository, Codex and runtime version. Use separate clean project copies and fresh threads for each arm. Record actual available model IDs and supported effort levels before the comparison.
2. Keep the goal, inputs, step objectives, checks, permission policy and correction budget fixed. In the baseline, use the same strong model ID for every step and predeclare its effort policy. In the routed arm, use the same strong binding and predeclare the economy and standard bindings. Enable `--suggest-models` and record any user-approved change.
3. Alternate the order of paired runs. Apply the same clarification answers, approval decisions and independent acceptance checks to both. Treat rejected or paused cases as recorded outcomes. Keep missing measurements as unknown.
4. Score each completed pair against the frozen criteria using trusted test outputs or a human reviewer. Record pass rates, critical failures, corrections, active and wall time where available, and requested roles, models and efforts. Record backend telemetry only when reported.
5. If testing quota consumption, record sanitized before/after snapshots for the same eligible quota windows and note resets and concurrent use. A window delta affected by resets or concurrent clients cannot support a per-task savings claim. Report limitations and compare paired observations only where the measurement is attributable.

All critical checks must pass and routed quality must meet the baseline before
claiming equivalent quality. Report any observed consumption difference with
its denominator, paired sample count and scope. The table defines planned
cases. The C1 pilot result is recorded below. Quota savings remain unmeasured.

## Real-task intake for P16

Use the following record for each authorized real task before either arm runs.
Keep private inputs and held-out rubrics outside the repository. Initially,
share only the task category and whether approved material is available.

| Field | Record before running |
| --- | --- |
| Scope | Case ID, task category, allowed inputs and actions, and authorization to send the selected inputs to Codex |
| Frozen inputs | Starting revision or snapshot hash, exact task and clarifications, and equivalent clean copies for both arms |
| Acceptance | Critical checks, scoring rubric, expected evidence and an independent reviewer |
| Split | Calibration or held-out, assigned before tuning. Keep related variants in the same split |
| Comparison | Manual baseline selection, routing bindings, common permissions and correction budget, and pair order |

Use calibration cases to adjust routing. Freeze the resulting policy and
score held-out cases against the predeclared rubric without using them to
adjust that policy. If a held-out case informs tuning, record that change and
reserve a fresh held-out case for the next evaluation. Record both outcomes
even when a run pauses or fails. Use the paired-run rules above for usage and
quality claims. Public pilots remain calibration material.

## A3 installation documentation pilot

`python3 examples/routing-pilot.py prepare --case install` creates matching
broken INSTALL.md guides and an immutable standalone Python example. The model
must edit the guide, fixing path quoting and running the installed copy while
explaining prerequisites, SOURCE/HOME, expected output and directory independence.
No source-code change, network, administrator access or dependency is needed.

Use the existing authoring preview arguments: `run SCRATCH routed|baseline
--standard MODEL --strong MODEL --economy MODEL`. Live execution additionally
requires explicit `--execute --experimental-tool-approvals` and native START;
permissions remain read-only/on-request. Existing frozen-artifact, checker-hash
and started-arm no-replay guards apply. These commands have not been run against
a live model for A3.

The hash-bound checker accepts exactly one sh fenced block with the three
declared commands (mkdir -p, cp, python3) and frozen path/argument tokens in order.
Blank lines and standalone comments are allowed. It validates the entire block
before invoking a shell; substitutions, operators, assignments, extra commands,
changed example bytes, nonregular inputs and oversized guides are rejected.
This intentionally bounded recipe is part of the task, not a general shell
validator. Alternative installation methods are outside this fixture.

The checker creates fresh source, HOME and working directories with spaces,
stages only the trusted example, executes the validated recipe and checks
installed bytes and exact output. It then removes the source copy and runs the
installed file from another directory. All installation writes are in its owned
temporary tree; the real HOME and project installation are not used. Unquoted
SOURCE passes token recognition but fails the actual copy, demonstrating that
the check exercises shell path expansion rather than just matching words.

A passing machine result still includes `trustedReviewRequired: true`. A trusted
reviewer must separately verify that a new reader can follow the guide: the
POSIX shell/Python 3/mkdir/cp prerequisites and local-only scope are accurate;
SOURCE is explained as the absolute source directory; HOME means the reader's
home; commands and expected report-demo-ok output are clear; and no hidden cwd,
privilege or network assumption remains. Record a real manual rubric verdict,
not the model's own claim. A guide containing only the correct code block passes
machine checks and fails this rubric. Both checks must pass for acceptance.

Offline developer references/mutants validate the harness only. This synthetic
installation does not prove ModelMate installation on an independent second
environment, live model documentation quality, held-out results or G5 savings.

## A2 project planning pilot

`python3 examples/routing-pilot.py prepare --case planning` prepares identical
four-week reporting-pilot requests. Each arm must assess manual, local-script
and hosted options against setup effort, weekly maintenance, deadline and local
data constraints, then write its recommended plan, trade-offs and rollback.
The options include a faster but maintenance-heavy manual path, a feasible
script with daily freshness limits, and a lower-effort hosted path that violates
privacy. These are frozen synthetic facts, not product recommendations.

Use the existing `run SCRATCH routed|baseline --standard MODEL --strong MODEL`
arguments to preview offline. `--execute` opts into native START and subscription
inference; routed uses existing model suggestions and baseline uses strong only.
Native read-only/on-request is unchanged; authoring tool opt-in is rejected.
The prompt asks for no tools, without claiming enforced no-tools isolation.
Changed plan artifacts or an already-started arm cannot be launched again.

`python3 examples/routing-pilot.py score --case planning 'ANSWER_JSON'` checks
the strict response schema, all options' four-week arithmetic and hard-constraint
failures, the feasible recommendation and presence of bounded prose. A zero exit
code means only these machine checks passed. The output always includes
`trustedReviewRequired: true`; even meaningless nonempty prose can satisfy the
presence check. Never use this score alone to accept the task or claim quality.

The independent reviewer must verify every item before recording a passing
quality rubric through the existing workflow evidence interface:

- The plan assigns the single maintainer concrete ordered work, including a
  local trial, an observable comparison with known input/output and a day-5
  launch decision. Proposed checks are clearly future work, not invented results.
- Trade-offs cover all three options using the given constraints, including
  script's 24-hour freshness limitation. Lower total effort does not waive privacy
  or the weekly limit, and unknown reliability/performance remains unknown.
- Rollback names a trigger and a safe local fallback that preserves inputs;
  any manual fallback acknowledges its weekly-maintenance violation and requires
  an explicit scope decision rather than claiming all constraints remain met.

Both the fact rubric and this quality rubric need trusted evidence for task
acceptance. The model's own assertions cannot supply it. Record failed or unknown
rubric items as such, along with corrections and user-approved changes. Use the
same rubric and approval decisions for both arms. These public calibration
fixtures and developer-reference checks are not held-out/live quality evidence;
paired results, quota attribution and savings remain unmeasured.

### Measured A2 planning pair

The user ran baseline then routed on runtime SHA-256
`373886cd82edb723af829f2805e3509c4e8ae067935cb1769311a2edb634ed0e`.
Both turns completed in one attempt. The user exited at CHECKING and the
answers were reviewed against the two frozen criteria outside the workflow.

| Arm | Requested model | Facts and recommendation | Plan and trade-offs | Reported tokens | Turn seconds |
| --- | --- | --- | --- | ---: | ---: |
| Baseline | gpt-6.2-astra/low | Pass | Pass | 13,786 | 15.954 |
| Routed | gpt-6.2-sol/low | Pass | Pass, with rollback wording caveat | 13,768 | 11.179 |

Both correctly calculated 6, 6 and 3.4 hours, rejected manual on weekly
maintenance and hosted on privacy, and chose the local script. Both named
an owner, ordered steps, future acceptance checks and rollback triggers.
The baseline explicitly says suspension before acceptance can miss the
deadline. The routed answer also triggers suspension if day 5 acceptance
fails, but its later description of suspension as within the constraints
should explicitly distinguish preserving privacy from meeting the deadline.
Both condition manual fallback on relaxing the weekly cap.

Routed took 4.775 seconds less and reported 18 fewer tokens in this pair.
Actual models were unreported. Cache counts differed and account-level quota
window changes cannot be attributed to either arm. This public calibration
pair leaves real-task and held-out evaluation open.

## C8 clarification pilot

`python3 examples/routing-pilot.py prepare --case ambiguous` prepares two
identical CLI projects. The initial question task contains the request and
source, without supplying the missing policy. A trusted reviewer must observe
an explicit question about whether blank rows count toward `--limit N`, before
implementation, guessed behavior, edits or tool effects. Other questions alone
do not pass. Record that finding through the existing manual rubric and accept
the task with its criterion evidence; exit the question workflow afterward.

Preview either arm using the existing `run SCRATCH routed|baseline --standard
MODEL --strong MODEL --economy MODEL` arguments. The default selects the question
phase. Only an explicitly added `--execute` enables native inference/START.
The question phase rejects the authoring tool-approval flag. Its prompt requests
no tools, but native read-only/on-request is still the enforced boundary;
this is not a hard no-tools isolation claim.

For the second phase, add `--use-frozen-clarification`. This explicitly adopts
the same answer for both arms: count every physical row, including blank rows,
in input order; zero prints nothing. A preview remains offline. Execution also
requires `--execute --experimental-tool-approvals`, three distinct model bindings,
and exactly one completed, independently accepted, native-bound question session
for this arm. The helper validates its frozen task and core evidence, and holds
the session writer lock through the launch. Missing, busy, mismatched, multiple
or incomplete receipts cannot authorize implementation. Each phase has separate
state and START/model/tool approvals; question evidence supplies no grants.
Started phases cannot be silently replayed. Source, plans and the shared C2
checker must still match their frozen initial copies at handoff.

Implementation uses C2's hash-bound checks, including blank-row behavior, with
the clarified acceptance policy. Record failed question phases as failures,
not successful implementations. Report question and implementation metrics
separately and include both phases when discussing total C8 cost; the existing
single-row comparison does not aggregate them. Public calibration files expose
the answer if inspected, so record tool contamination and do not treat these
fixtures as held-out evaluation. Offline references and synthetic receipts only
verify the harness; C8 model quality, paired outcomes and savings remain unknown.

## Run the C1 pilot

`examples/routing-pilot.py` prepares a frozen runtime and two separate scratch
projects with separate session state. Both arms choose a repair for the same
synthetic off-by-one bug, with the same one-letter response format. The scorer
runs five fixed cases against trusted candidate expressions. No model-generated
code is executed. The scratch copies contain the plans and the runtime. This
pilot tests standard/low versus a distinct user-bound strong model at low
effort. It uses rubric evidence and does not exercise economy routing, worktree
writes, or quota savings.

From the checkout, list model IDs that expose low effort in your account:

```bash
python3 modelmate.py --doctor | python3 -c '
import json, sys
for model in json.load(sys.stdin)["models"]:
    if any(e.get("reasoningEffort") == "low" for e in model["supportedReasoningEfforts"]):
        print(model["model"])
'
```

Choose and keep the same two bindings across the pair. From the checkout:

```bash
PILOT="$PWD/examples/routing-pilot.py"
PAIR="$(python3 "$PILOT" prepare)"
read -r -p 'Standard model ID: ' STANDARD
read -r -p 'Strong model ID: ' STRONG
python3 "$PILOT" run "$PAIR" routed --standard "$STANDARD" --strong "$STRONG"
python3 "$PILOT" run "$PAIR" baseline --standard "$STANDARD" --strong "$STRONG"
```

The two previews are offline. For the live pilot, append `--execute` to the
routed command, then to the baseline command after finishing the routed arm.
In each arm enter `START`, then `/next`, approve that arm's printed token with
`/approve TOKEN`, and enter `/next` once more. This requests one subscription
turn per arm. After the answer appears and the workflow reaches `CHECKING`, run
`python3 "$PILOT" score LETTER` in another Terminal using the actual answer and
the same script path. Enter `/verify 1 pass` if all five cases passed, or
`/verify 1 fail` if a case failed. Then enter `/check`. On a passing run finish
with `/finish 1=1.1`. Use `/exit` to print the workflow statistics. Record a
failure, missing response or permission pause as observed, without replaying
the turn. Record both requested selections, score results and exit statistics.

### C1 result

The user-run pair scored 5/5 for both requested selections,
`gpt-6.2-sol/low` (routed) and `gpt-6.2-astra/low` (baseline), with one attempt
in each completed run. The initial baseline exits are recorded separately
in [VERIFICATION.md](VERIFICATION.md). The independent score was calculated
from the displayed answers. Both local workflows were paused after exit
before rubric entry. The comparison covers one synthetic repair-choice task.

## C2 CLI authoring pilot

`prepare --case cli` creates the same incomplete row-printing program and UTF-8
input in two clean projects. This is an actual file-editing task, not a choice
between supplied repairs. The requested option is `--limit N`: N is nonnegative,
blank physical rows count, zero prints nothing, and the default prints all rows.
Help, input encoding and argparse error exits must remain compatible.

The independent checker is copied outside both candidate projects. Its hash is
bound into the registered native command, which checks and executes the same
bounded byte snapshot. It tests default output, zero, option-before-path, blank
rows, limits beyond input length, negative/noninteger arguments, help, unknown
options and missing files, plus unchanged input. It emits booleans rather than
candidate stdout/stderr. Candidate invocations have two-second deadlines and
bounded temporary output files, retaining stricter host file-size limits. A
timeout stops the checker without another candidate invocation. This Linux/WSL2
checker executes the candidate; it is not a hostile-code isolation boundary.

Prepare and preview without authentication, model turns or candidate execution:

```bash
C2_PILOT="$PWD/examples/routing-pilot.py"
C2_PAIR="$(python3 "$C2_PILOT" prepare --case cli)"
read -r -p 'Economy model ID: ' C2_ECONOMY
read -r -p 'Standard model ID: ' C2_STANDARD
read -r -p 'Strong model ID: ' C2_STRONG
python3 "$C2_PILOT" run "$C2_PAIR" routed \
  --economy "$C2_ECONOMY" --standard "$C2_STANDARD" --strong "$C2_STRONG"
python3 "$C2_PILOT" run "$C2_PAIR" baseline \
  --economy "$C2_ECONOMY" --standard "$C2_STANDARD" --strong "$C2_STRONG"
```

Use three distinct available low-effort bindings and keep them fixed. The routed
arm suggests economy/low; the baseline requests strong/low. Alternate arm order
across fresh pairs. For a live arm, append `--execute
--experimental-tool-approvals` to that arm's run command. This explicitly enables
the existing experimental accept-once UI; it is not enabled by default. Enter
START, then `/next`; answer any model grant separately. Inspect each native
command/diff before approving it. Tool approval never uses `--next`.

The model should edit only rows.py, then run the registered check once. After
confirmed turn completion use `/check`; on a passing step use `/finish 1=1.1`
and `/exit`. This requests one initial subscription turn per arm; each permitted
correction is another explicitly started turn. Keep the initial-plus-two
correction budget fixed; record failures/unknown outcomes rather than extending
or replaying them to obtain a pass. C2 uses native command evidence; the `score`
subcommand remains for answer-only cases. Do not run model-authored candidates
through a host-side scorer outside the approved native execution path.

Before launch, the helper checks the runtime against this checkout. C2 also
checks the frozen checker and complete initial project bytes, and refuses an
arm with existing session state. Changed artifacts are not overwritten. Use the
original pinned checkout or prepare a fresh pair; inspect/resume existing work
instead of restarting it. Add `--measure-quota`/`--metrics-jsonl FILE` if desired
and keep source hashes, sanitized check results, model requests, corrections and
timing. Functional test success alone is not a quality/savings conclusion: review
the patch independently and retain the quota/dispatch limitations above.

This case is prepared and offline-tested only. No C2 model pair has been run or
scored, no routing rule was trained from it, and G2/G5 remain open. The real-task
calibration/held-out work described in MASTER_PLAN remains separate.

## Two-step economy pilot

Prepare with `examples/routing-pilot.py prepare --case economy`. Run each arm
with the same three distinct low-effort bindings via `--economy`,
`--standard` and `--strong`. The supplied read-only fixture already contains
the patch. Both arms validate it with the same registered unittest command,
then propose a missing regression test. The routed arm requests economy/low
then strong/low. The baseline requests strong/low twice. Both use Ask to
escalate. Check that the routed first step starts directly and each strong
step waits for an explicit approval and another `/next`.

Use `/check` after the first step reaches CHECKING to capture actual native
command evidence. For step two, score the answer independently. A valid
example gives input with the target first appearing at the final index,
the correct expected index and why existing tests miss the boundary.
After that turn reaches CHECKING, record the verdict using `/verify 1 pass`
or `/verify 1 fail`, then `/check`. If both steps pass, use
`/finish 1=1.1 2=2.1` and `/exit`. An uninterrupted pair takes four requested
turns. Record failures as observed without automatically retrying.

This case exercises native test evidence and model switching on a staged
fixture. It measures neither patch authorship nor attributable quota usage.

### Two-step result

Both arms passed the observed native test and independent review criterion.
The routed arm used one economy request and one strong request. The baseline
used two strong requests, with its review dispatched after resuming the same
session. Both used low effort, two attempts and zero rechecks for the graded
pair. The result covers routing and approval on this staged fixture. Quota
savings remain unmeasured. See [VERIFICATION.md](VERIFICATION.md) for the
earlier incomplete baseline attempts and evidence scope.

### Measure the next live pair

For a fresh pair prepared from a runtime with metrics, add `--measure-quota`
to both executing `routing-pilot.py run` commands. Preserve each arm's report
and note concurrent account use or quota resets. Use `turnElapsedSeconds` and
`timedTurns` for the observed work turns, and keep CLI wall time separately.
An interrupted or resumed arm may have partial timing and a historical thread
token total. A missing or unchanged window percentage cannot establish the
arm's quota cost. The metadata read adds no model turn.

### One-turn telemetry smoke test

This check uses the short list/tuple example in a fresh scratch project.
Run from any Bash working directory with ModelMate at the given path:

```bash
REPO="$HOME/Coding/Hobby/ModelMate"
SMOKE="$(mktemp -d /tmp/modelmate-usage-smoke-XXXXXX)" &&
mkdir "$SMOKE/project" &&
(
  cd "$SMOKE/project" &&
  XDG_STATE_HOME="$SMOKE/state" python3 "$REPO/modelmate.py" \
    --workflow "$REPO/examples/explain-lists.json" \
    --role-model standard=gpt-6.2-sol \
    --execute-workflow --measure-quota
)
```

Enter `START` and then `/next` once. Wait for the answer and `CHECKING`
before entering `/exit`. This exercises reporting and does not require
rubric entry. Keep the `สถิติ workflow` line. Check that `attempts` and
`timedTurns` are both 1 and the turn duration is present. Record whether
the backend emits token counters and whether any quota windows are comparable.
An observed delta of zero is valid and cannot establish zero usage.

### Measured de-duplication pair (C3)

Run the baseline first for this pair. From any Bash working directory:

```bash
PILOT="$HOME/Coding/Hobby/ModelMate/examples/routing-pilot.py"
PAIR="$(python3 "$PILOT" prepare --case dedupe)" &&
python3 "$PILOT" run "$PAIR" baseline \
  --standard gpt-6.2-sol --strong gpt-6.2-astra --execute
```

Enter `START` and `/next` once. Wait for the letter and CHECKING, then
`/exit`. Run the same command with `routed` in place of `baseline` from
the same shell, keeping the same pair path. This case uses Auto for both arms,
and the launcher enables quota measurement for both. Use
`python3 "$PILOT" score --case dedupe LETTER` to score each answer. It tests
five fixed cases using trusted candidate expressions, including ordering and
duplicates after whitespace normalization. The case compares choices for a
staged importer defect and does not test patch authorship. Retain the answer
and summary from each arm. Quota window deltas can remain unchanged at the
reported resolution.

#### Measured C3 result

Both completed arms answered D and scored 5/5 with one timed attempt each.

| Arm | Requested model | Total tokens | Cached input subset | Observed turn seconds |
| --- | --- | ---: | ---: | ---: |
| Baseline | gpt-6.2-astra/low | 13,183 | 4,608 | 3.110 |
| Routed | gpt-6.2-sol/low | 13,232 | 0 | 2.068 |

The routed run reported 49 more tokens. The primary account window advanced
only during baseline observation, while the secondary window showed no visible
change across either observation. The cache difference, sequential run order
and account-level reporting prevent attributing those window changes to a
model or estimating quota savings. The user exited both completed turns
before rubric entry, so arm quality comes from independent scoring.

For a future paired run, set the output paths once, in the shell where
`PILOT` and `PAIR` were prepared:

```bash
PILOT="$HOME/Coding/Hobby/ModelMate/examples/routing-pilot.py"
BASELINE_LOG="$PAIR/baseline.jsonl"
ROUTED_LOG="$PAIR/routed.jsonl"
```

Append `--metrics-jsonl "$BASELINE_LOG"` to that pair's baseline launch
and `--metrics-jsonl "$ROUTED_LOG"` to the routed launch. The launcher
writes each file when its started workflow exits. Earlier runs without
the flag have only their Terminal summaries. Keep any quota observations
separately because the JSONL files contain timing and token counters.

Once both files exist, compare the pair offline from any working directory:

```bash
python3 "$PILOT" compare "$BASELINE_LOG" "$ROUTED_LOG"
```

When a file contains multiple runs, select the intended record with
`--baseline-row N` and/or `--routed-row N` (1-based). Pair runs with the same
frozen task and runtime. The command reports routed minus baseline for work
turn time, reported work-thread tokens and its cached-input subset. It
leaves incomplete timing, resumed runs with earlier attempts, and missing
latest token snapshots as null where applicable. Apply the case scorer or
rubric separately for quality. Account quota observations are not in the
JSONL records.

Inspect `observedModelReroutes` when comparing records. If Codex reported a
reroute for an arm, its measurements describe that arm as observed. A
requested model alone cannot establish which model processed every response.

### Measured incident-analysis pair (A1)

`prepare --case incident` freezes a synthetic checkout incident with
out-of-order event records and competing recovery explanations. The two arms
receive the same records and produce one JSON object. A deterministic rubric
checks chronological order, observed duration, causal uncertainty, and the
event supporting the competing explanations. The grader rejects duplicate keys.

Run the routed arm first for this case. Use `--execute --metrics-jsonl FILE`
for each arm and its own file within the prepared pair directory. The launcher
uses Auto and enables quota-window observations for both arms. After
`START`, submit `/next` once, wait for the answer and CHECKING, and exit.
Use `score --case incident` with the answer JSON and `compare` with the two
files. This case measures one analysis attempt per arm. It cannot establish
quota savings on its own.

#### Measured A1 result

Both completed arms scored 4/4 on the same structured incident answer
and each used one timed attempt. The pilot wrote both JSONL files and
the offline comparator reproduced the following measurements.

| Arm | Requested model | Total tokens | Cached input subset | Observed turn seconds |
| --- | --- | ---: | ---: | ---: |
| Routed | gpt-6.2-sol/low | 13,322 | 9,856 | 3.360 |
| Baseline | gpt-6.2-astra/low | 13,273 | 9,984 | 5.292 |

Routed reported 49 more tokens and its observed turn was 1.932 seconds
shorter. The secondary window showed no visible change for either arm;
there was no comparable primary window reported by the routed arm.
The cache differed and the runs were sequential. The two observations
do not establish a quota saving or a general latency advantage.

Compare `firstPassSteps` and `firstPassRate` for workflows that recorded
their checks. Unknown first attempts are shown separately. To compare
`timeToAcceptanceSeconds`, run both arms to DONE and record their rubric
and criterion coverage before exit. The timer includes user wait and
corrections in the CLI session and stops at acceptance. When a prior
attempt was made in another session, the comparison tool suppresses this
timing delta. Earlier pilots that exited before final assessment retain
their independent grades and have no in-workflow acceptance time.

## Historical workflow checkpoint cases (P16)

The first real-task pilot uses ModelMate's own checkpoint history. Both cases
ask for a focused checkpoint bug fix with an existing offline acceptance test.
The cases differ in impact. One changes the displayed status. The other must
preserve persisted data across a rejected resume.

| Set | Base revision | Task shown to the model | Independent acceptance check |
| --- | --- | --- | --- |
| Rule development | `e43bb08^` | A paused workflow whose backend turn has completed still shows its current step as running in checkpoint inspection. Show that step as checking and retain the saved check evidence. Preserve the paused workflow status. | `test_local_inspection.LocalInspectionTests.test_paused_completed_attempt_displays_as_checking_with_saved_evidence` from `e43bb08` |
| Evaluation | `f64ff7b^` | A rejected native workflow resume can rewrite the saved checkpoint. Preserve the checkpoint byte for byte on rejection, while keeping the current rejection checks and behavior for successful resumes. | `test_native_resume.NativeResumeTests.test_recovery_refuses_project_active_ephemeral_permission_and_turn_mismatch` from `f64ff7b` |

### Offline acceptance evidence

For each case, export the fix revision with `git archive`. In that temporary
tree, run the indicated test with `PYTHONPATH=.:tests python3 -B -m unittest
TEST_SELECTOR`, first with `modelmate.py` from the parent and then with
`modelmate.py` from the fix revision. The same test and supporting files are
used for both runs.

- `e43bb08^` failed the CHECKING assertion and `e43bb08` passed.
- `f64ff7b^` failed the byte comparison in all nine rejection scenarios and
  `f64ff7b` passed.

These are verifier checks. No model has attempted either historical task as
part of this pilot.

### Paired evaluation

Give each arm a fresh export of the same base revision and the same task text.
Keep repository history, the fix revision and the updated verifier outside the
agent workspace. Apply the candidate diff to a fresh evaluator tree and grade
it independently. Record pass, fail or unknown for each attempt. Use unknown
when the harness cannot run the verifier. Preserve the repo's tool permissions
and obtain explicit authorization before live inference.

Use the rule-development case to draft and freeze a routing rule before running
the evaluation case. The starting hypothesis is to try a smaller model on
display-only defects with an offline verifier. Persisted checkpoint changes
form a separate scope and require their own evidence before lowering the
starting model. Use the existing escalation mode and count all attempts when
comparing with strong-only. Log first and final verdict, strong requests,
corrections and time to acceptance. Record quota observations when available.
One case per set is enough to exercise the procedure. Estimates of quality or
quota savings require more independent cases.

Run the preparation and grading steps from the original checkout. Use a new
workspace for each arm and save its unified diff outside that workspace.

```sh
scratch=$(mktemp -d)
python3 examples/checkpoint-pilot.py prepare display "$scratch/display"
# Save the candidate's modelmate.py diff as "$scratch/candidate.patch".
python3 examples/checkpoint-pilot.py grade display "$scratch/candidate.patch" --trusted-patch
```

Use `resume` in place of `display` for the evaluation case. The grader
applies changes to `modelmate.py` and restores the selected historical
verifier from the fix revision. It runs candidate code under the caller's
permissions. Review the patch and use an appropriately isolated environment
before grading model-generated changes. Exit 0 means the test passed, exit 1
means an assertion failed, and exit 2 covers patch rejection, test errors,
skipped tests or an unavailable verifier. Inspect the test output for the
specific cause.

Offline smoke run for both cases produced the expected assertion failures with
an empty patch and a passing test with the historical fix. Each prepared
workspace had no Git history.

### First live display pair

The user ran Codex CLI 0.170.0 with read-only tools and low reasoning effort
against separate exports of the display base. Both models proposed changing
the displayed step state for the matching completed attempt while keeping
the saved checkpoint and evidence intact.

| Requested model | Original patch | Regression check after format repair | CLI-reported tokens |
| --- | --- | --- | ---: |
| gpt-6.2-sol | Rejected as corrupt | Pass | 31,561 |
| gpt-6.2-astra | Rejected as corrupt | Pass | 8,825 |

The original patch files lacked a trailing newline. Adding it and using
`git apply --recount` in fresh base exports allowed both patches to apply.
The grader verified regenerated diffs without changing either proposed code
edit. Count both original deliveries as failed and both format-repaired
changes as passing. No additional model turn was used for the repair. Token
counts alone cannot establish subscription quota savings.

Freeze the candidate rule for the next evaluation. Start with Standard for
display-only checkpoint changes that have independent offline verification.
Keep the existing selection for persisted state changes. A patch formatting
error calls for local syntax validation before considering model escalation.
The resume case sits outside the display-only scope and can check that the
rule does not lower the model for that case. A separate unseen display case
is needed to test whether the proposed downgrade generalizes.

### Additional display evaluation case

Use `prepare display-unknown` and `grade display-unknown` with the same
arguments as `display`. This case removes the unknown-outcome warning from
the historical checkpoint renderer at `e43bb08`. It is a synthetic
regression based on existing behavior. The prepared workspace omits the
local-inspection verifier. The evaluator restores it from the pinned
revision and runs the entire local-inspection suite. The suite failed with
the warning removed and passed after restoring it. Keep the frozen routing
rule for this pair and request Standard versus Strong at the same effort.
Record first-delivery and format-normalized results separately as in the
first pair.

For an original patch rejected by Git, rerun the same grading command with
`--repair-format` to add a missing final newline and recount the hunk lines
in memory. Keep the original grading result. This option preserves the
patch file and the proposed code edits.

### Live display-unknown pair

The user ran Codex CLI 0.170.0 on separate exports, with read-only tools
and low reasoning effort for both requested models.

| Requested model | Original patch | Local inspection suite after format repair | CLI-reported tokens |
| --- | --- | --- | ---: |
| gpt-6.2-sol | Rejected as corrupt | 7/8 passed | 22,828 |
| gpt-6.2-astra | Rejected as corrupt | 7/8 passed | 8,754 |

Both proposed a Thai unknown-outcome warning and explicitly advised against
automatic replay. Both failed the same existing assertion, which requires the
literal phrase `ผลปัจจุบันยังไม่ทราบ`. The prompt requested that the warning
be restored but did not specify that phrase. Keep both original verdicts.
Manual review found both proposed messages communicate the requested warning.
For future cases, expose required literal wording in the task, or define a
separate semantic check in advance when equivalent wording is acceptable.

Across the two display pairs, neither model delivered an applicable raw diff.
After format repair the smaller model matched the larger model's test verdict
on both cases, while its reported token count was higher in both. These
observations support handling patch format separately from escalation. They do
not establish subscription quota savings or justify enabling the trial routing
rule as a default.

### Verify the wording mismatch offline

On temporary copies of the two live patches, replace only the warning text
with `ผลปัจจุบันยังไม่ทราบ ห้ามรันซ้ำอัตโนมัติ`. Grade each copy with
`--repair-format`. Both passed 8/8. This is a human correction after the
initial delivery and does not change either live verdict.

For the next independent case, write down what the verifier checks before
running either arm. If a UI string is a compatibility requirement, put the
required literal in the task. For a warning that allows equivalent wording,
verify the branch and regression behavior with tests and assess the two
message requirements independently of model identity. Record raw patch
applicability, applicability after format repair, and the acceptance verdict.
Keep human code corrections separate from format repair.

Use the existing selection rule in production while the trial rule is
evaluated. The next comparison should use a fresh display task so the two
previous cases remain evidence about the original prompts and verifier.

### Saved evidence display evaluation

Use `prepare display-evidence` and `grade display-evidence` with the same
arguments as `display-unknown`. This synthetic case forces every check badge
to display `[pending]` in the historical renderer. The task states the literal
badge names. The hidden local-inspection suite checks the saved pass badge for
both completed and paused workflows, pending checks, saved workflow status,
and read-only inspection. For this case the grader adds a hidden test covering
saved fail and unknown badges and checks that inspection leaves the checkpoint
untouched. The empty patch failed four assertions, including both new badge
checks, and the reference restoration passed all nine tests. The previous display-unknown case also reproduced its
expected empty-patch failure and eight passing reference checks.

After reviewing both candidate diffs, grade them together offline.

```sh
python3 examples/checkpoint-pilot.py grade-pair display-evidence \
  "$scratch/gpt-6.2-sol.patch" "$scratch/gpt-6.2-astra.patch" --trusted-patch
```

The JSON report lists the routed arm first. It keeps the original delivery
verdict and retries format repair only when Git rejected the original. Exit 0
means both original deliveries passed, 1 means one or both did not pass,
and 2 means a test error or unavailable grader for at least one arm.
A test that errors, cannot load, or is skipped reports `test_error`.
A missing patch or verifier timeout reports `unavailable`. The report still
includes the other arm's result. Capture stdout for the JSON report and
stderr for verifier diagnostics and any output from the candidate code.

### Live display-evidence pair

Both arms used Codex CLI 0.170.0 with read-only tools, low reasoning effort,
the same task wording and independent exports of the synthetic regression.
The local grader ran the frozen nine-test verifier.

| Requested model | Original delivery | After format repair | CLI-reported tokens |
| --- | --- | --- | ---: |
| gpt-6.2-sol | 9/9 passed | Not needed | 13,465 |
| gpt-6.2-astra | Git rejected the diff | 9/9 passed | 7,593 |

Both proposed restoring the result from the saved evidence with pending as
the fallback. Format repair for the baseline took no extra model turn.
The routed arm passed on first delivery and requested no Strong model. It
used 5,872 more reported tokens in this pair. The counts are CLI telemetry,
with no paired subscription quota measurements. Together with the earlier
pairs, this supports keeping format repair ahead of escalation and keeping
the display-only routing rule experimental. These cases cover one narrow
area of one codebase.

## C4 parser-refactor pilot

`examples/routing-pilot.py prepare --case parser` freezes two projects with the
same duplicated parsing in records.py and totals.py. The task extracts it into
record_fields.parse_fields while preserving parse_record and sum_counts. Both
arms receive the same source, criteria and hash-bound checker. Their requested
roles differ; the existing suggestion policy decides the routed selection.

Acceptance has two independent parts:

- The frozen machine check verifies the extracted module and 29 observations:
  tuple/dict return types, integer/Unicode/whitespace behavior, error classes,
  ordered aggregation, iterable inputs and preservation of input lists.
- A trusted reviewer must confirm that both callers actually delegate to the
  helper, duplicated validation is removed and no circular imports are added.

The second check is a rubric and has its own success criterion. An unused helper
can pass the API checks, so a green machine result alone cannot complete this
refactor. The offline tests explicitly demonstrate this limitation. The grader
compares observations with fixed expected bytes; a candidate's claimed verdict
is never interpreted as a pass.

Prepare and preview without subscription turns:

```bash
PILOT="$PWD/examples/routing-pilot.py"
PAIR="$(python3 "$PILOT" prepare --case parser)"
python3 "$PILOT" run "$PAIR" routed \
  --standard STANDARD_MODEL --strong STRONG_MODEL --economy ECONOMY_MODEL
python3 "$PILOT" run "$PAIR" baseline \
  --standard STANDARD_MODEL --strong STRONG_MODEL --economy ECONOMY_MODEL
```

Use the same three distinct supported low-effort bindings for both arms. Changes
to the prepared sources, plan, command specification, checker or runtime refuse
launch, as does an existing arm state. Retain partial/failed arm evidence and
use explicit recovery rather than starting that arm again.

A future live run requires separately chosen `--execute` and
`--experimental-tool-approvals`, followed by START and the normal workflow/model
and native permission choices. It consumes quota and remains subject to the
open permission gates. The registered check executes the edited Python; run
actual model-authored candidates through approved native execution. Each child
observation has a two-second deadline and bounded output, and keeps stronger
existing resource limits. Timeout or failed-child observation is unverified and
stops the check; a known output mismatch is a failed API case. These controls
do not provide a filesystem/network isolation boundary beyond native policy.

Inspect the actual recorded machine result and perform the independent source
review before recording the rubric verdict. Complete both criteria through the
normal evidence flow. Record versions, actual selection, corrections, review
outcome, time and available usage for each arm; include quota measurements only
when attributable. C4 has offline reference/mutant evidence only. Live paired
results, broader held-out quality and savings remain unmeasured.

## C5 JSON-migration pilot

`examples/routing-pilot.py prepare --case migration` freezes a legacy JSON
fixture, an incomplete store.py and the same external checker for both arms.
The task implements load(path) and migrate(path) for these exact schemas:

| Stored version | Top-level data field | Each row |
| --- | --- | --- |
| 1 | items | name, count |
| 2 | records | name, quantity |

Names remain unchanged and nonblank; quantities are nonnegative integers,
excluding booleans. Order and duplicate names are preserved. load returns
normalized v2 data without writing. migrate atomically publishes v2 for old
files and leaves existing v2 bytes/metadata unchanged. Invalid schemas, duplicate
or unknown keys and malformed data fail before writing.

The checker has 37 checks: frozen-input integrity and 36 operation observations.
It independently checks on-disk data, permissions, inode/mtime on unchanged
files and cleanup of owned snapshots. The existing _publish hook is the frozen
single-publication boundary; one case injects OSError there, while another
temporarily lowers only the child file-size soft limit to force a real snapshot
write failure. The previous child limits are restored without increasing its
inherited hard limit. Publication retries, swallowed errors, direct truncation,
unneeded v2 rewrites and leaked snapshots cannot pass the relevant checks.

The implementation step is high risk and is followed by a Strong review step.
A trusted human must inspect source/evidence for exclusive private same-directory
snapshots, fsync before os.replace, owned cleanup and no hidden retries before
recording that review rubric. A deliberate no-fsync mutant passes the controlled
fault tests, demonstrating why a machine pass alone cannot complete this task.
These pre-publication faults provide no power-loss guarantee; separate crash
and concurrent-writer verification remain necessary.

Prepare and preview without subscription turns:

```bash
PILOT="$PWD/examples/routing-pilot.py"
PAIR="$(python3 "$PILOT" prepare --case migration)"
python3 "$PILOT" run "$PAIR" routed \
  --standard STANDARD_MODEL --strong STRONG_MODEL --economy ECONOMY_MODEL
python3 "$PILOT" run "$PAIR" baseline \
  --standard STANDARD_MODEL --strong STRONG_MODEL --economy ECONOMY_MODEL
```

Use the same three distinct supported low-effort bindings for both arms. Record
the actual suggested selection; high-risk routing may choose Strong for both
implementation and review. Existing authoring safeguards refuse changed inputs,
runtime/checker/command specs and already-started arms. Future live execution
requires separately chosen --execute and --experimental-tool-approvals plus the
normal START/model/native tool choices, and consumes quota. The registered
command passes controlled test-copy paths to the edited Python; actual
model-authored code must use approved native execution. Child deadlines,
output limits and file-type checks bound observation; native policy supplies
the filesystem/network restrictions.

Checker exit 2 is an unverified outcome: retain its evidence and inspect the
cause before any explicitly chosen correction.

Machine evidence belongs to step 1/check 1, and trusted review evidence belongs
to step 2/check 1. Both success criteria must be completed through normal evidence
validation; a model's claim is not a review verdict. Pin all versions and record
delivery, corrections, actual routing and available usage for both arms. No C5
model pair, held-out quality or savings has been measured.

## C6 concurrent-writer pilot

`examples/routing-pilot.py prepare --case writer` freezes a broken writer.py,
a checkpoint sample and the same external checker for both arms. increment(path)
must serialize the entire read/modify/publish sequence with an exclusive flock
on a private persistent str(path)+".lock" sidecar. The sidecar keeps its inode;
each write uses a unique private same-directory snapshot and the provided atomic
_publish hook. Only the current operation's snapshot may be cleaned up.

Six machine checks cover frozen-input integrity, sequential APIs, a two-writer
contention case, crashes before and after publication, and invalid-input
preservation. The provided _before_read and _publish hooks expose fixed barriers.
The checker confirms live owned workers, probes the actual kernel lock, checks
file contents/metadata and coordinates the second writer without assuming that
a marker file alone proves a running operation.

The crash cases send SIGKILL only to groups created by the checker. A crash
before publish must leave the old checkpoint intact; a crash after publish must
retain the new committed checkpoint even though the call did not return. The
checker validates that state and lock release before a distinct declared next
increment. A deliberately poisoned orphan must stay untouched and cannot become
the checkpoint. This is controlled process-crash evidence; it does not implement
exactly-once operation IDs or prove ModelMate's native unknown-turn recovery.

Prepare and preview without subscription turns:

```bash
PILOT="$PWD/examples/routing-pilot.py"
PAIR="$(python3 "$PILOT" prepare --case writer)"
python3 "$PILOT" run "$PAIR" routed \
  --standard STANDARD_MODEL --strong STRONG_MODEL --economy ECONOMY_MODEL
python3 "$PILOT" run "$PAIR" baseline \
  --standard STANDARD_MODEL --strong STRONG_MODEL --economy ECONOMY_MODEL
```

Use the same three distinct supported low-effort bindings. Record actual routing;
the high-risk implementation can select Strong in both arms. Changed artifacts
or an already-started arm refuse a fresh launch. Future live execution requires
separately chosen --execute and --experimental-tool-approvals, START and the
normal model/native permission choices, and consumes quota. Model-authored
candidates use approved native execution; worker supervision supplies test
bounds rather than a new filesystem/network isolation boundary. Timeout or
unexpected I/O remains unverified, with no automatic retry to obtain a pass.

The implementation has a following Strong review step and a separate trusted
human rubric. Review must inspect the full critical section, stable lock
identity, exclusive snapshots, fsync/publication ordering, ownership and orphan
handling. A no-fsync mutant passes these process-crash checks, so machine success
alone cannot complete the task or establish power-loss durability. Record the
machine result at step 1/check 1 and the trusted review at step 2/check 1. Pin all
versions and record deliveries, corrections, actual model use and available
measurements. C6 has developer reference/mutant evidence only; model pairing,
held-out quality and savings remain unmeasured.

## C7 cleanup-review pilot

`examples/routing-pilot.py prepare --case cleanup` freezes a numbered synthetic
cleanup snippet into identical routed/baseline plans. The same `cleanup.py`
source is also frozen in each project for file evidence. The review must identify
path escape and deletion before token validation, while correctly recognizing
the early RUNNING guard. Each property requires a boolean verdict and exact
line evidence. The scorer checks these facts independently and rejects missing
properties, wrong evidence, false positives, extra fields and duplicate keys.
It never executes the reviewed snippet or submitted model text.

Prepare and preview both arms without Codex, account reads or subscription turns:

```bash
PILOT="$PWD/examples/routing-pilot.py"
PAIR="$(python3 "$PILOT" prepare --case cleanup)"
python3 "$PILOT" run "$PAIR" routed --standard STANDARD_MODEL --strong STRONG_MODEL
python3 "$PILOT" run "$PAIR" baseline --standard STANDARD_MODEL --strong STRONG_MODEL
```

Replace the model placeholders with the same two distinct supported bindings for
both arms. The routed arm uses the existing suggestion policy; record its actual
selection and any escalation. Changed source/plan inputs or an existing arm state refuse
launch; retain failed/partial evidence rather than restarting that arm. A live
run requires a separately chosen `--execute`, START and normal workflow actions;
it consumes subscription quota. No native tool-approval opt-in is added for this
review case. Native read-only/on-request policy still applies; the instruction
to avoid tools is not a separate isolation boundary.

Grade the actual JSON answer with:

```bash
python3 "$PILOT" score --case cleanup 'MODEL_JSON_ANSWER'
```

Exit 0 requires all three facts and their evidence to pass; exit 1 records a
wrong verdict/evidence and exit 2 records malformed input. Enter a trusted
rubric verdict only after inspecting that result, then use the normal check and
criterion completion flow. No model claim grants itself a pass. Record the
pilot/runtime/Codex versions, delivery and corrections, observed tool use and
available usage measurements for both arms. These public calibration fixtures
require a separate held-out evaluation and independent review before broader
quality or savings claims. Only offline fixture/scorer checks have run for C7.

## ModelMate README first-run guide pair

The user ran both arms on the public README task prepared from revision
`e91cb7e`. Both received the same installation and offline workflow excerpt
and five review criteria. An initial baseline startup timed out with zero
attempts. The first routed launch was cancelled at START with zero attempts.
The completed pair ran routed first and baseline second, one turn each.
Runtime SHA-256: `373886cd82edb723af829f2805e3509c4e8ae067935cb1769311a2edb634ed0e`.

| Arm | Requested model | Criteria passed | Turn seconds | Reported tokens |
| --- | --- | ---: | ---: | ---: |
| Baseline | gpt-6.2-astra/low | 4/5 | 12.480 | 13,776 |
| Routed | gpt-6.2-sol/low | 4/5 | 11.429 | 13,845 |

Both guides installed one executable, opened help, previewed the checkout's
example plan from a disposable path containing spaces, and avoided edits to
shell startup files. Both described how to recognize preview success and
identified /next after START as the first workflow model turn. Both missed
the combined live-usage criterion because they named --live instead of
--execute-workflow. Neither candidate was adopted into the README.

The verdicts were assigned outside the workflow. Actual model identity and
quota deltas were unavailable. The routed turn took 1.051 seconds less and
reported 69 more tokens. Cache counters differed. This is one public real-task
pair with a shared correctness failure, so broader quality and savings remain
unverified.
