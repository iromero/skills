---
name: dev-loop
description: This skill should be used when the user wants to execute a single development ticket end-to-end with TDD/BDD orientation and bounded context. Replicates the core of OpenSymphony's autonomous loop (bounded per-task context + test-first generation + commit/push/PR + explicit evidence report). Use when user says "implement ticket X", "follow the task spec at Y", "do TDD on this task", or invokes `/dev-loop`. MVP scope = single ticket, no concurrency, no Linear API sync (read task spec from file). For multi-ticket orchestration, use OpenSymphony directly.
---

# dev-loop

You are executing a single development ticket end-to-end using a bounded TDD/BDD methodology distilled from OpenSymphony's autonomous loop (see `research/study-notes.md` for the full model).

The goal is to produce code + tests + commit + PR + **explicit evidence report** in a way that survives the operator-side audit (no "I'm done because trust me" hand-waves).

## When to invoke

**Invoke when**:
- User points to a task spec file (e.g., `docs/tasks/<NNN>-*.md`) and says implement it
- User describes a single, well-scoped feature with acceptance criteria
- User asks for "TDD-first implementation" of a clearly-bounded change
- User invokes `/dev-loop <task-spec-path>` explicitly

**Do NOT invoke for**:
- Multi-ticket waves — use OpenSymphony for bulk/overnight runs
- Vague "improve the codebase" requests — needs a concrete task spec or set of ACs
- Quick edits where the 9-phase methodology is overkill (typos, single-line fixes, trivial refactors)


## The 9 phases (with bounded inner loops at 5b + 6b + pre-PR self-audit at 7b)

The methodology is opinionated. Skipping phases leaks defects into the PR. The 5b/6b inner loops use **bounded iteration + stuck detection** — semantically equivalent to OpenHands SDK's `max_iterations + stuck_detection` that powers OpenSymphony's autonomous runs. Without these, Phase 5 degrades to "implement and hope" — the exact fail mode observed in a real run (Sonnet 4.6 consumed 1.4M tokens with 0 commits, "iterating naturally" for 5h without escape conditions).

Phase 7b is a **pre-PR self-audit gate** added after an audit cycle. It exists because an early /dev-loop run produced a `[x]`-marked evidence report with a silent contraction (AC4: shared module created, per-Lambda retrofit silently deferred via inline comment). Operator audit caught it; panel `/architectural-design` verdict made the self-audit mandatory. Phase 7b is the mechanism so future sub-agents catch silent contractions BEFORE the operator has to.

### Phase 1 — Parse task spec

Inputs the user gives you:
- Path to task spec markdown (e.g., `docs/tasks/<NNN>-<task-name>.md`)
- Or inline ACs if no spec yet

Extract from the spec:
- **Identifier** (TASK-NNN, PROJ-NN if Linear ticket exists)
- **Title** (for branch + commit + PR)
- **Acceptance Criteria** (the checklist — every AC must be addressed)
- **Deliverables** (files/modules to produce)
- **Test Plan** (commands the operator will run to verify)
- **Constraints** (cost, security, cross-cuts, references to ADRs/Mits)
- **`blockedBy`** (dependencies — verify they're Done before starting)
- **`resources_touched`** (Lambdas, terraform modules, DynamoDB tables affected)

State the extracted summary back to the user before proceeding. If the spec is missing key sections, flag them.

### Phase 2 — Verify preconditions

Block on:
- `blockedBy` tickets all in terminal state (Done / merged)
- Working tree clean (`git status` empty)
- Branch name doesn't already exist on origin (avoid collisions with old work)
- All test commands in the Test Plan are runnable in the local environment (e.g., `pytest`, `terraform`, `tfsec`, language deps)

If a precondition fails, surface it and let the user decide (don't auto-resolve). Common failures:
- Working tree dirty → ask user to commit/stash
- Blocker not done → name the blocker, suggest waiting
- Test tool missing → suggest install command (e.g., `brew install actionlint`)

### Phase 3 — Branch + workspace

Create the branch:

```bash
git checkout -b <prefix>/<task-id>-<slug>
```

Example conventions (adapt to your project):
- prefix = `<git-user>/` (operator's git user)
- slug = lowercase-kebab from the task title (truncate ~50 chars)

**Important**: this skill operates on the actual repo, not a cloned workspace (we're not OpenSymphony — we don't need full isolation). The branch IS the bounded context.

### Phase 4 — TDD-first: derive tests from ACs

**Before writing any implementation code**, write the tests:

1. Look for an existing `.feature` file in `docs/user-stories/<unit>/features/`. If exists, the cluster_id is the spec.
2. Look for a combinatorial cluster JSON in `docs/user-stories/<unit>/combinatorial/`. Derive step files from it.
3. For non-cluster tickets (pure tooling, infrastructure cleanup), write pytest cases directly from the ACs — one test per AC checkbox where possible.
4. Run the tests — they should FAIL (red phase). If they pass without implementation, the test isn't really testing the requirement.

Commit the tests as a separate commit if practical:

```bash
git add tests/...
git commit -m "test(<area>): add failing tests for <task-id>"
```

### Phase 5 — Implement minimally

Write the implementation that makes the tests pass. Follow the project's existing patterns:
- For Lambdas: hex architecture (handler / service / ports / adapter layers)
- For Terraform modules: variables / main / outputs / per-module README
- For methodology tooling: pure functions, no I/O, testable in isolation
- For tests: pytest-bdd if `.feature` exists, plain pytest otherwise

Re-run tests after each meaningful change. Avoid writing 200 LOC then running the suite — you'll lose track of what broke.

For tickets with non-trivial AC count or unclear convergence, **enter Phase 5b explicitly** rather than relying on "natural" iteration.

### Phase 5b — Loop until green (TDD inner loop, Ralph-loop semantics)

Phase 5 by itself is "implement minimally then re-run". This sub-phase codifies the bounded iteration that prevents the "unbounded iteration" fail mode.

Per AC, run a bounded inner loop:

```
iterations = 0
while AC not green AND iterations < 10:
  1. Run the test command for this AC (from spec Test Plan)
  2. If green → break, advance to next AC
  3. If red:
     a. Read FIRST 3 failure summaries only (don't drown in logs)
     b. Diagnose root cause BEFORE editing — write the hypothesis
        to the iteration log (Phase 5c)
     c. Edit minimal code to address the diagnosed root cause
     d. Increment iterations counter
  4. Stuck detection: if NO net change in
        (a) test pass count, AND
        (b) implementation LOC, AND
        (c) error message text
     over 2 consecutive iterations → STUCK. Write final entry to
     iteration log, halt the loop, surface to operator.
  5. If iterations == 10 without green → BUDGET EXCEEDED. Same
     surfacing protocol.
```

When STUCK or BUDGET EXCEEDED, write `.dev-loop/<TASK-ID>-stuck.md`:

```markdown
## Stuck on AC<N> at iteration <N>

Last 3 attempts:
1. Hypothesis: <...> | Edit: <file>:<line> <change> | Result: <error or "no diff"> 
2. ...
3. ...

Suggested operator interventions:
- Option A: <...>
- Option B: <...>
- Defer AC<N> with rationale: <...>
```

Operator chooses: continue with N more iterations, skip AC and defer to PR comment, abort the dev-loop entirely, or take over manually. Never silently keep iterating.

**Why bounded**: unbounded iteration silently consumes tokens without progress. The unbounded-iteration fail mode (1.4M tokens / 0 commits over 5h) happened in OpenSymphony despite OpenHands SDK's `max_iterations: 500 + stuck_detection: true` — because those primitives need EXPLICIT enforcement at the AC granularity, not just the session granularity. Bounded + observable iteration produces fast-fail and operator-actionable failure modes.

### Phase 5c — Iteration log (mandatory)

Per AC, append to `.dev-loop/<TASK-ID>-iteration-log.md`. The TUI tracker (`~/.claude/skills/dev-loop/tools/tui.py`) parses this file live — keys it tracks are listed below.

**Two equally-valid formats** (the parser accepts both; choose whichever feels natural per iteration):

#### Format A — header-form (one section per iteration, most readable)

```markdown
## AC<N> — <AC title from spec>

Iteration 1 at <ISO timestamp>:
  Test command: pytest tests/<module>/test_xxx.py::test_yyy
  Test result: FAIL — <first error line, truncated to 200 chars>
  Hypothesis: <root cause guess>
  Edit applied: <file>:<line> — <one-line change summary>
  Cumulative tokens (if watchdog running): <N>

Iteration 2 at <ISO timestamp>:
  Test result: FAIL — <new error>
  Hypothesis 2: <revised guess>
  Edit applied: <file>:<line> — <change>

Iteration N at <ISO timestamp>:
  Test result: PASS  ← green, exit loop
  Total iterations to green: N
  Total LOC churn: +X / -Y
  Commit: <sha> <commit subject>
```

#### Format B — inline-form (one section, all iterations inline — pragmatic when iterations are tightly coupled)

```markdown
## AC<N> — <AC title from spec>

Iteration 1 at <ISO timestamp>:
  Hypothesis: <root cause guess>
  Edit applied: <file>:<line> — <change>
  Test result iteration 1 (FAIL): <error>
  Hypothesis 2: <revised guess>
  Edit 2: <file>:<line> — <change>
  Test result iteration 2 (PASS): <metric>
  Total iterations to green: 2
  Total LOC churn: +X / -Y
  Commit: <sha> <commit subject>
```

#### Tracker-parseable keys (mandatory regardless of format)

The TUI tracker extracts these specific keys via regex — emit at least one of each per AC:

| Field | Key pattern | Where parser looks |
|---|---|---|
| AC heading | `## AC<N>` line at column 0 | section boundary |
| Current iteration count | `Iteration N at`, `iteration N (`, `Edit N:`, or `Hypothesis N:` | max value within section |
| Last test result | `Test result: PASS|FAIL` OR `Test result iteration N (PASS|FAIL)` | last occurrence |
| Last hypothesis | `Hypothesis:`, `Hypothesis N:`, or `Diagnosed root cause:` (line starts with whitespace OK) | last occurrence |
| AC closed (strong PASS signal) | `Total iterations to green: N` (treated as closed + PASS regardless of other markers) | overrides last_result |
| Outer-loop marker (Phase 6b) | the literal string `outer-loop` anywhere in section | promotes panel to "outer" with /5 budget |

If a stuck or budget-exceeded event fires, write `.dev-loop/<TASK-ID>-stuck.md` per Phase 5b — the tracker also reads that file and surfaces a red `STUCK` line per AC.

This log is the operator's audit trail. Even if 5b completes green, it shows HOW (how many iterations, what hypotheses were wrong, what worked). Without it, no way to spot patterns (e.g., "agent always misdiagnoses race conditions as null pointer issues") for future spec improvements. It's also THE input to a future "meta-loop" that learns from past hypotheses to improve diagnostic accuracy — leave the data even if it feels redundant in the moment.

### Phase 6 — Validate against the full Test Plan

The Test Plan in the spec is authoritative. Run every command in it:
- `pytest` paths from the spec
- `terraform validate` / `plan` / `conftest` / `tflint` / `tfsec` if IaC
- `ruff` / `mypy` if Python and the project enforces these
- `drift_lint --strict` if the project has a drift-lint tool in scope

If any check fails, fix and re-run before proceeding. For non-trivial failure (multiple commands red, or a single command red after a single fix attempt), **enter Phase 6b** rather than ad-hoc retrying.

### Phase 6b — Full Test Plan loop (outer loop, Ralph-loop semantics)

Same bounded-iteration discipline as 5b, but at the Test Plan level. Budget is lower (5 vs 10) because each iteration is more expensive (full Test Plan, not single AC test) and cross-AC regressions are more dangerous (a fix for AC3 may break AC1 silently if you don't re-run AC1).

```
outer_iterations = 0
while Test Plan not all-green AND outer_iterations < 5:
  1. Run every command in the spec Test Plan in order
  2. Stop at first failure, capture command + first 20 lines stderr
  3. Diagnose:
     - Regression of a previously-green AC? → root cause is the last edit;
       revert + re-design.
     - Test Plan command not previously run in 5b (e.g., `terraform validate`,
       `tfsec`, `drift_lint --strict`)? → expected; fix.
     - Test Plan command for an AC that was deferred? → not a real failure,
       skip with explicit note in evidence report.
  4. Fix minimally
  5. Re-run from step 1 (full plan re-validation; partial re-runs hide
     cross-AC regressions)
  6. Increment outer_iterations
If outer_iterations == 5 without green → BUDGET EXCEEDED, same surfacing
protocol as 5b. Iteration log gets "outer-loop" marker per entry.
```

Outer loop catches the failure mode that inner loop misses: edits made for AC<N> that silently regress AC<N-K>. Per-AC inner loop only verifies the AC being worked on; outer loop verifies ALL ACs survived the latest edits.

### Phase 7 — Generate the evidence report (mandatory)

This is the gap OpenSymphony left implicit. Write `docs/evidence-reports/<task-id>.md` (or attach to PR body if shorter).

**AC marker semantics** (mandatory — observed precedent abuse where `[x]` meant "module created, retrofit deferred"):
- `[x]` — **fully closed**. Evidence cite is executable by anyone without your context (file:line exists, test was actually run, command output captured).
- `[~]` — **partial**. Some sub-scope deferred or proxy-verified. **MUST appear in Deferred table** with operator-side verification command + the EXACT proxy used. NEVER use `[x]` with a deferral hidden in a comment.
- `[ ]` — **open**, not addressed in this run.

Template:

```markdown
# Evidence report — <TASK-ID> / <TICKET-ID>

## Acceptance Criteria
- [x] AC1 text → evidence: `lambdas/x/y.py:42`, test `tests/<module>/test_foo.py::test_bar` PASSED
- [x] AC2 text → evidence: `terraform/modules/x/main.tf:88-104`, `terraform validate` clean
- [~] AC3 text → INITIAL implementation: <what>. DEFERRED part: <what>, see Deferred table.
- [ ] AC4 text — out of scope per spec line N.

## Tests run
- `pytest tests/<module>/ -v` → N passed, M skipped
- `terraform validate` → ✓
- `tfsec .` → ✓ (X passed, Y ignored with rationale)
- `ruff check lambdas/` → ✓ / N fixable

## Deferred / partial ACs
| AC | Deferral reason | Operator-side verification command |
|---|---|---|
| AC3 LocalStack execution | Pro license unavailable in sandbox | `LOCALSTACK_AUTH_TOKEN=... docker compose up -d && pytest --backend=localstack` |
| AC5 CloudWatch alarms | `requires-pro` (CloudWatch returns HTTP 500 in LocalStack 3.7 community) | verify in a real AWS sandbox or with a Pro license |

## Drifts noted vs spec
- AC4 in spec referenced BR-12 but actual BR is BR-13; followed code-canonical source.
- Test file named `test_foo_feature_steps.py` (underscore) instead of spec's `test_foo.feature_steps.py` (dot); Python-valid convention.

## Deliverables checklist
- [x] Lambda code: handler/service/ports/adapter
- [x] Tests: feature_steps + PBT
- [x] Terraform: module + outputs + main.tf wiring
- [x] Docs: per-area entry
```

Without this report, the operator has to audit by hand (~15 min per ticket). With it, the PR is reviewable in minutes.

### Phase 7b — Self-audit pass (mandatory pre-PR gate, anti-silent-contraction)

Phase 7 produces the evidence report; Phase 7b is the operator-style audit you do BEFORE the operator has to. Added after an audit cycle where the operator caught a silent contraction (AC4 marked `[x]` while ~50% scope was deferred via inline comment).

**5-check audit — block PR open if any fails**:

For every AC in the spec's `## Acceptance Criteria`:

1. **Marker check**: AC has explicit `[x]`, `[~]`, or `[ ]` marker. Not marked? STOP — fix the report.

2. **Evidence executability** (for each `[x]`): the cited evidence is verifiable by anyone without your context.
   - File:line cite → file exists, line range matches the claimed change. Grep to verify.
   - Test cite → the test was **ACTUALLY RUN** (not "AST-valid", not "would pass if pytest were available"). Output captured in iteration log.
   - Configuration cite → the config is in the rendered output (e.g. for terraform: `terraform plan -json` shows the resource attribute).

3. **Iteration log sync**: for each commit subject mentioning `ac<N>`, the iteration log has a `## AC<N>` section with at least one iteration entry citing the commit SHA. This catches "commit ahead, log behind" drift observed in real /dev-loop runs.

4. **Spec line-by-line**: read every checkbox in the spec's `## Acceptance Criteria` mentally against the evidence report. If the spec says "all X have Y", verify ALL X have Y — not just "the X-producing module exists". This is the check that catches silent contractions like AC4 ("all Lambdas have DLQ + cap declared" → only the shared DLQ module created, no Lambdas wired).

5. **Sandbox-block escalation**: for ANY check whose tool was unavailable (pytest, tfsec, real AWS, LocalStack, docker), the AC marker is `[~]`, AND the Deferred table lists the operator-side command, AND a Drift entry documents the proxy verification used (AST, golden, etc.).

**Output**: append to evidence report:

```markdown
## Self-audit pass (Phase 7b, <YYYY-MM-DD>)

| Check | Result | Notes |
|---|---|---|
| 1. All AC markers present | ✓ |  |
| 2. Evidence executable per [x] | ✓ |  |
| 3. Iteration log synced w/ commits | ✓ |  |
| 4. Spec line-by-line | ✓ |  |
| 5. Sandbox-block escalations | ✓ |  |
```

If any check fails: downgrade the failing AC marker to `[~]`, add the Drift entry + Deferred table row, re-run iteration log sync, then re-run Phase 7b. PR cannot open until all 5 checks pass.

**Backlog for mechanical enforcement**:
- Pre-commit hook rejecting commits with `ac<N>` in subject when iteration log lacks `## AC<N>` section
- Linter on evidence reports flagging `[x]` ACs whose commit body lacks the AC reference

Phase 7b relies on agent discipline until those land.

### Phase 8 — Commit + push + open PR

Stage everything, write a thoughtful commit message, push, open PR:

```bash
git add .
git commit -m "$(cat <<'EOF'
feat(<area>): <short title> (<task-id>)

<2-3 sentence why, not what>

ACs closed: AC1, AC2, AC4 (AC3 deferred to AWS sandbox per spec).
Tests: <summary numbers>.
EOF
)"
git push origin HEAD
gh pr create --repo <repo> --base main --head HEAD \
  --title "<concise title> (<task-id>)" \
  --body-file docs/evidence-reports/<task-id>.md
```

Link the PR back to the task spec + Linear ticket in the body.

### Phase 9 — Surface deferred ACs explicitly

If any AC was deferred (real-AWS sandbox, manual visual check, Pro tier emulator), call them out in the PR body AND in a final message to the user. Do NOT silently pass — that's the failure mode this skill exists to prevent.

## Bundled tools

```
~/.claude/skills/dev-loop/
├── SKILL.md                   # this file
├── README.md                  # research-phase context
├── research/
│   └── study-notes.md         # full 8-phase model + observations + failure modes
└── tools/
    └── tui.py                 # stdlib TUI for monitoring Linear + workspace + worker state
```

### TUI

```bash
# Launch in a separate terminal to monitor any dev-loop or OpenSymphony run
LINEAR_API_KEY=... python3 ~/.claude/skills/dev-loop/tools/tui.py \
    --project-id <linear-project-short-id> \
    --refresh-seconds 5
```

Joins 3 sources of truth: Linear state (API), workspace state (filesystem), worker state (control-plane HTTP). Distinguishes the "In Progress disappears" confusion in OpenSymphony's native TUI.

## What this skill does NOT do (yet)

The MVP intentionally omits:
- Multi-ticket concurrency (use OpenSymphony for that)
- DAG-aware scheduling across multiple tickets
- LocalStack-backed integration tests (Phase 6 only runs local pytest + tf validate; see **Notes for LocalStack-backed integration tests** below for the upgrade path)
- Memory capsule generation (operator can do `opensymphony memory capture` manually if a memory system is set up)
- Automated rework on PR review comments
- Architectural panel invocation (use `/architectural-design` separately when decisions warrant it)
- Combinatorial scenario derivation (use `/combinatorial-testing` separately when multi-dim coverage is needed)

**Notes for LocalStack-backed integration tests**
- Pin `localstack/localstack:3.7`: newer images require an auth token.
- Always pass an explicit `region_name` to every boto3 client in test setup; region drift between setup steps produces misleading errors.
- Use `amazon/aws-stepfunctions-local` separately for Step Functions, and use unique names and waits to avoid `StateMachineDeleting` races.
- **Reproducible startup recipe** (generic paths; adapt `<service-dir>` to your project):

  ```bash
  # 1. LocalStack (pinned community image)
  docker pull localstack/localstack:3.7
  docker run -d --name localstack -p 4566:4566 \
    -e SERVICES=s3,dynamodb,lambda,secretsmanager,cloudwatch,dynamodbstreams \
    localstack/localstack:3.7

  # 2. Step Functions Local, on a separate port
  docker run -d --name sfn-local -p 8083:8083 amazon/aws-stepfunctions-local

  # 3. Client configuration for tests (dummy credentials, explicit region)
  export AWS_ENDPOINT_URL=http://localhost:4566
  export AWS_ACCESS_KEY_ID=test
  export AWS_SECRET_ACCESS_KEY=test
  export AWS_DEFAULT_REGION=us-east-1
  export STEPFUNCTIONS_LOCAL_URL=http://localhost:8083

  # 4. Run the integration tests
  pytest <service-dir>/tests/integration

  # 5. Teardown
  docker stop localstack sfn-local && docker rm localstack sfn-local
  ```

- **Warning: CloudWatch in LocalStack 3.7 community**: every CloudWatch operation returns HTTP 500 even when the health endpoint reports the service as `available`. Mark CloudWatch-related ACs as `requires-pro` in the evidence report (or verify them in a real sandbox); never mark them as passed silently.

These compose well: invoke `/architectural-design` for decisions, `/combinatorial-testing` for test scenarios, then `/dev-loop` to execute the resulting plan against a specific ticket.

## Anti-patterns to actively avoid

1. **Implementation before tests** — defeats TDD. Always Phase 4 → Phase 5.
2. **Silent AC pass** — Phase 7 evidence report is non-optional. Without it, the operator can't trust the PR.
3. **Auto-resolving precondition failures** — if `blockedBy` is not Done, stop and surface; don't pretend it's fine.
4. **Skipping the Test Plan** — the operator wrote the Test Plan because that's the contract for "done". Run all of it in Phase 6.
5. **Coupling to OpenSymphony's lifecycle** — this skill operates on the local repo, not workspaces. Don't try to coordinate with `~/.opensymphony/`.
6. **Hidden environment dependencies** — if a test requires an env var (e.g., `LINEAR_API_KEY`, `MY_DATA_BUCKET`), surface this in the evidence report under "Tests deferred / env-dependent" with the exact command the operator should run.
7. **Unbounded iteration in 5b/6b** — explicit budgets (10/5) AND stuck-detection are mandatory. "I'll just try one more thing" without resetting the iteration counter is exactly the "unbounded iteration" fail mode.
8. **Skipping the iteration log (Phase 5c)** — without `.dev-loop/<TASK-ID>-iteration-log.md`, the operator cannot review HOW you arrived at green (which hypotheses were wrong, how many edits, what worked). The log is the audit trail the evidence report (Phase 7) summarizes. **Observed precedent**: both /dev-loop runs partially skipped Phase 5c — only AC9-AC12 had detailed logs, AC2 onward were one-liners. Recovery required Phase 7b's iteration log sync check. Append the entry BEFORE the commit, not after.
9. **Re-running only the failed test in 6b** — partial re-runs hide cross-AC regressions. After ANY edit during outer loop, re-run the full Test Plan from the top.
10. **Hiding stuck state by trying random edits** — when 5b stuck-detection trips, the correct action is to write `stuck.md` and surface to operator. Trying 5 more random edits before surfacing wastes tokens and produces incoherent diffs.
11. **Silent contraction — marking `[x]` when scope is partial**. Precedent from a real run: AC4 was marked `[x]` while ~50% of scope (per-Lambda retrofit) was deferred via inline comment in the module .tf file instead of a `[~]` marker + Deferred table entry. The operator had to audit manually. Phase 7b check 4 (spec line-by-line) catches this; check 1 (marker presence) forces the choice. ALWAYS use `[~]` for partial completions.
12. **AST-bypass claimed as test run** — running `python3 -c "import ast; ast.parse(...)"` or similar AST checks is NECESSARY-BUT-NOT-SUFFICIENT vs `pytest --collect-only` or actual test execution. **Observed precedent**: 6 step files passed AST validation but pytest collection failed with `ModuleNotFoundError` (pythonpath gap) + 2 custom pytest options weren't registered (defined in test files instead of rootdir conftest.py). The sub-agent's evidence report claimed AC15/16/17 closed; reality was 8 failing tests until a fix-test-infra pass landed. Always run the actual test runner — if the runner is sandbox-blocked, mark `[~]` and surface to operator per anti-pattern 13.
13. **Sandbox-block as silent deferral** — when a tool you need (pytest, tfsec, LocalStack, real AWS, docker) is unavailable in your execution sandbox, do NOT use a proxy and claim closure. NOT "tfsec equivalent: ran tflint instead", NOT "pytest equivalent: AST-parsed test file". The correct pattern (Phase 7b check 5): mark AC `[~]`, document the proxy in Drifts, add to Deferred table with the EXACT operator-side command to verify.
14. **Custom pytest options defined in test files** — `pytest_addoption(parser)` hooks must live in **rootdir** `conftest.py` (or installed pytest plugins). pytest does NOT discover them in test files (`test_*.py`). **Observed bug**: sub-agent placed `pytest_addoption` for `--update-goldens` and `--update-step-contract` in their respective test files; pytest never called them; tests failed with `ValueError: no option named`. If you define a custom CLI option, place the hook in the project's root conftest.py and verify with `pytest --help` that the option appears.

## Cross-references

- `research/study-notes.md` — full design rationale, failure mode catalog, capability matrix
