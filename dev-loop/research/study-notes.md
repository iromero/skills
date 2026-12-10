# OpenSymphony Study Notes

> **Purpose**: capture observations of the `opensymphony` binary in real-use against a real backlog to inform a future Claude skill (`dev-loop` / `tdd-execute`) that replicates the same autonomous TDD/BDD execution model with bounded per-task context, blocker-aware scheduling, cluster concurrency, and live monitoring.
>
> **Status**: research notes informing the dev-loop skill design.

---

## 1 — Architecture model (as observed)

OpenSymphony is a Rust orchestrator that polls Linear, claims tickets in `active_states`, dispatches each to an OpenHands SDK worker, watches their progress, and writes back to Linear when work transitions to `terminal_states`. Each claimed ticket gets an isolated git workspace; the worker runs an LLM-driven agent inside it.

```
┌───────────────────────────────────────────────────────────────────┐
│  Operator's machine                                                │
│                                                                    │
│  opensymphony run (Rust)                                           │
│   ├─ polls Linear every 5s  ──────────────►  Linear API           │
│   ├─ filters by active_states                                      │
│   ├─ respects blockedBy (linear-publish.yaml + frontmatter)        │
│   ├─ claims  ─►  ticket: state = "In Progress"                     │
│   ├─ creates workspace  ~/.opensymphony/workspaces/PROJ-N/          │
│   │             (git clone --depth 1 origin)                       │
│   ├─ dispatches to scheduler worker (concurrency limit)            │
│   │                                                                 │
│   ├─ OpenHands SDK (Python, port :8000)                            │
│   │   ├─ task spec embedded as acceptance                          │
│   │   ├─ LLM (Sonnet 4.6) generates code + tests                   │
│   │   ├─ commits + pushes branch <git-user>/task-N-...                  │
│   │   └─ marks ticket terminal ("In Review")                       │
│   │                                                                 │
│   ├─ on terminal: auto-deletes workspace (NEW in this run)        │
│   ├─ memory MCP server (HTTP port :49xxx)                          │
│   └─ control-plane HTTP (port :2468) ◄── TUI clients               │
│                                                                    │
└───────────────────────────────────────────────────────────────────┘
```

---

## 2 — Capability matrix

Mapping the 8 desired capabilities of the future Claude skill against what was observed in the binary.

| # | Capability | Observed mechanism | Skill design implication |
|---|---|---|---|
| 1 | Bounded context per task | Fresh `git clone --depth 1` per ticket; agent sees only repo files + task spec embedded as acceptance | Skill must clone/fetch into temp dir, never operate on operator's working tree |
| 2 | TDD/BDD oriented at scenarios | Test Plan in task spec is non-negotiable; agent embeds tests in the same commit as feature code; `.feature` files derived from `cluster-registry.md` plug-ins | Cluster registry + `.feature` files are inputs; step-defs are agent output. Tests-first ordering enforced |
| 3 | Test attachment / validation | pytest + pytest-bdd + hypothesis; tests run during the agent's loop. **Currently mocks-only** — agent never validates against a real (or emulated) AWS environment | Tests are completion criterion AND must include LocalStack-based integration validation (see §3.9). Mocks-only ACs (especially for AWS-interacting code) are insufficient evidence for "done" |
| 4 | Memory management | `memory capture <ISSUE>` creates capsule MD + DuckDB row + indexes + milestone node + `memory.yaml` area registry evolution | Capsule per task as mandatory post-done artifact |
| 5 | Blocker dependency graph | `docs/tasks/linear-publish.yaml` (task → ticket mapping) + per-spec frontmatter `blockedBy`/`blocks`; orchestrator computes closure | Skill must build DAG, respect topology, expose `wave` view |
| 6 | Cluster / parallel execution | `concurrency=4` in WORKFLOW.md; OpenHands worker pool with back-pressure; tmux session per worker | Worker pool + slot accounting + per-slot LLM context isolation |
| 7 | TUI monitoring | `opensymphony tui` connects to control-plane HTTP `:2468`; shows worker activity (NOT Linear state) → "In Progress disappears" confusion when worker finishes but Linear lags | TUI must distinguish Linear-state vs worker-state explicitly; surface both |
| 8 | `run`-style skill wrapper | Single command (`opensymphony run`) encapsulates the full loop with no manual intervention until a stuck/failed signal | Skill front-door = single command + auto-launches all subsystems |

---

## 3 — Observations from real runs

### 3.1 — Workspace lifecycle
- **Auto-cleanup discovered**: in this run, workspaces for a batch of tickets were deleted as soon as each ticket reached the terminal state `In Review`. Workspaces from previous runs had persisted indefinitely — this is **new behavior, likely triggered by `terminal_states` containing `In Review`**.
- **Implication**: after a ticket reaches terminal, the only persistent artifact is the branch on `origin`. To run tests post-hoc requires `git worktree add` from origin (a path used to validate finished tickets).
- **For the skill**: cleanup vs persistence is a config decision. Probably worth a `keep_workspace_on_terminal: true` knob for debugging.

### 3.2 — Linear-state vs scheduler-state divergence
- The orchestrator marks Linear `In Progress` immediately when a ticket is claimed, even if the scheduler hasn't yet assigned a worker.
- TUI shows only workers that have an active OpenHands session. Tickets claimed-but-queued are invisible there.
- Operator saw "In Progress disappears" in the TUI mid-run because: (a) workers finished a ticket → Linear flipped to `In Review` → ticket removed from TUI active view; (b) new tickets entered scheduler queue but waited for worker slots — Linear says "In Progress", TUI shows nothing.
- **For the skill**: TUI must have at least 3 columns — `Linear-active / scheduler-queued / worker-running / done`.

### 3.3 — Worker scheduling back-pressure
- Log entries like `WARN failed to launch scheduler worker ... timed out after 60s` are **normal** back-pressure: when all 4 concurrency slots are taken, retries hit a 60s timeout and log. They are NOT failures of the dependent ticket.
- 8 tickets reached `In Progress` simultaneously, then completed at staggered rates over ~30 min.
- **For the skill**: distinguish "retry under back-pressure" from "agent error" in observability.

### 3.4 — Memory system
- Capsule creation flow (`opensymphony memory capture`): writes
  - `.opensymphony/memory/issues/PROJ-N.md` — markdown capsule
  - `.opensymphony/memory/memory.duckdb` — relational index
  - `.opensymphony/memory/indexes/{index.md, log.md}` — markdown indexes
  - `.opensymphony/memory/milestones/<ms-slug>.md` — milestone aggregation
- `memory.yaml` (the only tracked file) accumulates **areas** — semantic tags discovered during capture (with Linear labels + docs target). Each capture can add new area registrations.
- `memory capture` does NOT require a TTY.
- `opensymphony linear archive`, by contrast, silently fails without a TTY (produces 0-byte output even with `--dry-run`). Same with `opensymphony run` (mitigated locally via `script -q /dev/null` wrapper).

### 3.5 — Failure modes of the agent (Sonnet 4.6 via OpenSymphony)
Catalog of issues observed in real runs:

| Class | Example | Severity | Fix at origin |
|---|---|---|---|
| **State machine mismatch** | WORKFLOW.md referenced `Human Review`/`Merging`/`Rework` which don't exist in the team → agent pushed branch but didn't open PR → TUI marked failed | Blocking | WORKFLOW.md frontmatter fix |
| **Spec path drift** | agent named test file `test_X_feature_steps.py` (underscore) instead of `test_X.feature_steps.py` (dot) as the spec said | Cosmetic | Update task spec OR add naming linter in pre-commit |
| **Spec flag drift** | spec had `pytest ... --max-examples=50` which isn't a valid pytest flag; PBT use `@settings(max_examples=N)` decorator | Cosmetic | Update task spec |
| **Scope creep** | agent modified `tools/docs/test_drift_lint.py` (methodology tooling) inside an app ticket | Real | Hard constraint in agent prompt: "do not modify `tools/**` files unless ticket explicitly scoped to it" |
| **Missing dependencies** | Lambda code imports `pyarrow` but no `requirements.txt` generated → collection error | Real | Skill must enforce: code + tests + lockfile co-evolved per commit |
| **tfsec findings without docs** | some tickets had `tfsec:ignore` documented (KMS), others missed | Cosmetic-but-correctable | Skill should iterate: agent → tfsec → if findings, agent decides (fix or document ignore w/ ADR ref) |
| **Methodology vs app blur** | some tickets entered the backlog as work items but were duplicates of methodology tooling / panel-derived acceptance | Blocking for waste | Pre-publish gate: classify tickets app vs methodology; methodology tickets go to a different track or get archived before sync |

### 3.6 — Performance observations
- Wave of 8 tickets, concurrency=4, all reached `In Review` in ~30 minutes.
- LLM is Sonnet 4.6.
- Cost: not measured this run; pilot data was ~$3-4/ticket.

### 3.7 — Bug: `memory sync-docs` cross-contaminates areas

After a multi-ticket run, the working tree showed 13 new `docs/<area>.md` stubs plus a modification to the tracked `docs/architecture.md`. Inspection revealed every new doc had identical content:

```markdown
## Current model
- TASK-N contributed: a PR feat(observability): provision an observability stack (TASK-N)
```

…regardless of whether the doc's area was `financial`, `security`, `step-functions`, etc. The most recently captured ticket bled into every area's sync block.

A parallel issue surfaced in `memory.yaml`: each area's `source_refs.linear_labels` listed **all** `area:*` labels from any captured ticket, not just its own. For example, `ci-cd`'s labels included `area:financial`, `area:security`, `area:runbooks`, etc.

**Root cause (hypothesis)**: `memory sync-docs` and the area-registry update don't filter capsules by the area being synced. They iterate over every registered area and write the last captured capsule into the sync block.

**Implication for the future skill**: the area-routing layer needs an explicit capsule→area mapping check (e.g., does the capsule's `resources_touched` or labels actually match this area?) before writing into the doc.

**Workaround**: revert `architecture.md`, delete the stub docs, and revert `memory.yaml` to its previous commit.

### 3.8 — Gap: no explicit "AC ↔ evidence" report per ticket

Auditing the 8 PRs from a multi-ticket run required the operator to manually rebuild context per ticket: re-clone branches into worktrees, locate task spec, extract Acceptance Criteria, run Test Plan, then cross-reference delivered artifacts against each AC checkbox. The agent left **strong implicit evidence** (code matches the hex architecture in the spec, tests pass, commit messages reference BR/Mit/ADR IDs, terraform validates, `.feature`/cluster JSON files committed alongside step defs) but **no explicit "I'm done because…" document**.

The operator's question "tell me per ticket which AC is satisfied and with what evidence" took ~15 minutes per ticket to answer rigorously, even with worktrees in place. For 8 tickets that's ~2 hours of audit per wave.

**Evidence the agent actually leaves** (catalog):

| Type | Where | Used to verify which AC |
|---|---|---|
| Hex layers — `handler.py` + `service.py` + `ports.py` + `<thing>_adapter.py` | `lambdas/<project>-<unit>-<name>/` | "Lambda implements <feature>" ACs |
| pytest-bdd step defs + JSON cluster + `.feature` file | `tests/<unit>/`, `docs/user-stories/<unit>/{features,combinatorial}/` | "<N> scenarios pass ≥X%" ACs |
| PBT `@settings(max_examples=N)` | `tests/<unit>/test_*_pbt.py` | "PBT passes <N>+ examples" ACs |
| Terraform module + outputs + `terraform validate` | `terraform/modules/<name>/`, `terraform/main.tf` | "`terraform plan` provisions X" ACs |
| `requirements.txt` + `pyproject.toml` | per lambda + repo root | dependency-related ACs (implicit) |
| Commit message: feat(unit): description (TASK-N/PROJ-N) | git log | scope confirmation |
| Bonus docs: `AGENTS.md`, `docs/<name>.md` (per-area) | repo root + `docs/` | knowledge transfer, no AC mapped directly |

**Implication for the future skill**: the worker contract must include an explicit `evidence-report.md` generation step before transitioning to terminal state. Suggested format per task:

```markdown
# Evidence report — TASK-N / PROJ-N

## Acceptance Criteria
- [x] AC1 text → evidence: `lambdas/x/y.py:42`, test `tests/<module>/test_foo.py::test_bar` PASSED
- [x] AC2 text → evidence: `terraform/modules/x/main.tf:88-104`, `terraform validate` clean
- [ ] AC3 text — SKIPPED (requires AWS sandbox, manual verification)
- [x] AC4 text → evidence: PBT `tests/<module>/test_pbt.py::test_invariant` PASSED 200 examples

## Tests run
- `pytest tests/<module>/ -v` → N passed, M skipped
- `terraform validate` → ✓
- `tfsec .` → ✓ (X passed, Y ignored with rationale)
- `ruff check lambdas/` → ✓ / N fixable

## Drifts noted vs spec
- AC4 in spec referenced BR-12 but actual BR is BR-13; followed code-canonical source.
- Test file named `test_foo_feature_steps.py` (underscore) instead of spec's `test_foo.feature_steps.py` (dot); Python-valid convention.

## Deliverables checklist
- [x] Lambda code: handler/service/ports/adapter
- [x] Tests: feature_steps + PBT
- [x] Terraform: module + outputs + main.tf wiring
- [x] Docs: per-area entry
```

This artifact would: (a) close the AC-evidence loop the agent currently leaves implicit; (b) make terminal-state cleanup safe — the report persists even if the workspace is deleted; (c) feed the memory capsule with structured findings rather than just title + PR refs.

**Concrete failure mode this prevents**: in this run, the operator caught two ACs whose text actually drifted from the canonical source (one spec says "24h session" but the business rule says 8h; another spec said `pytest --max-examples=N` which isn't a real flag). With an explicit evidence report, the agent could call out "Followed BR-27 = 8h, ignored spec text '24h' as it appears to refer to BR-26 (lockout, not session)" — making the discrepancy reviewable in the PR instead of requiring forensic audit by the operator.

### 3.10 — Region/account drift across setup steps produces misleading errors

While validating a ticket against LocalStack, I spent ~45 minutes chasing a phantom bug: handler `put_item` to DynamoDB raised `ValidationException: One of the required keys was not given a value`, even though a direct boto3 `put_item` with the byte-identical kwargs succeeded immediately.

Root cause was not the handler. My setup scripts created the secret and table in different invocations, some with `AWS_DEFAULT_REGION=us-east-1` in env and some with no region (boto3 defaults to whatever's in `~/.aws/config`). LocalStack honors region — secret landed in `us-east-2`, table in `us-east-1`, and the handler (running with explicit `us-east-1`) looked at a table that did not have the expected schema.

The error message was misleading. "One of the required keys was not given a value" reads like a malformed item, but the actual cause was operating on a resource with a different schema than expected (or in some regions, a stale shadow of a deleted resource). Once I forced `region_name="us-east-1"` explicitly on every boto3 client and recreated resources cleanly, the entire E2E flow worked in one shot.

**Implications for the dev-loop skill**:

1. **Enforce explicit region + account at boto3 client construction time**, not via env vars. Env vars are too easy to forget across multi-step setups.
2. **Use a single fixture for LocalStack endpoint config** in the integration phase. Don't let individual test steps invent their own clients.
3. **When ValidationException surfaces, dump the full table schema + region + account** in the error path before re-raising. Saves the 30+ minutes I lost.
4. **Recommend `localstack/localstack:3.7` over `latest`** — newer versions require account/license; the community feature set we need is stable in 3.7.

This experience also validated the §3.9 thesis: integration testing is high-value but operationally subtle. The skill must encapsulate the LocalStack setup so individual ticket workers don't reinvent it (and get it wrong).

### 3.9 — LocalStack-based integration testing is OBLIGATORY

**Empirical motivation**. Of the 8 ACs across the wave that I marked "requires AWS sandbox", LocalStack (+ Step Functions Local docker) can cover most:

| AC class | Covered by LocalStack community | Covered by LocalStack Pro only | Not covered |
|---|---|---|---|
| Lambda + Secrets Manager + DynamoDB invocation | ✅ | — | — |
| DynamoDB Streams → Lambda | ✅ | — | — |
| S3 + Lambda file writes | ✅ | — | — |
| CloudWatch alarms | ✅ | — | — |
| Step Functions execution | ✅ (via `amazon/aws-stepfunctions-local`) | — | — |
| Athena queries | — | ⚠️ Pro | — |
| AWS SSO config | — | — | ❌ |
| GitHub Actions runner | — | — | ❌ (GitHub-side, not AWS) |

**Decision for the future skill**: the worker loop must include a `localstack-integration-tests` phase between code generation and terminal transition. Specifically:

1. **Spin up LocalStack** (community tier, free for AWS service emulation we need) at run start; reuse across tickets in the same wave for speed.
2. **Spin up `amazon/aws-stepfunctions-local`** on a separate port for Step Functions tickets.
3. **For each ticket that touches AWS services**, derive an integration smoke test from the task spec's Test Plan (the parts marked "manual / requires sandbox") and run it against LocalStack.
4. **Block terminal transition** if integration tests fail OR if the agent claims an AC is satisfied without a corresponding integration test.
5. **Document non-coverable ACs explicitly** in the evidence-report (per §3.8) — `AWS SSO`, `Athena` get marked `requires manual sandbox` with a justification, instead of silently deferred.

The 30-60 min cost per ticket for integration testing is roughly 1/3 of the time the operator currently spends auditing post-hoc. Net win.


---

## 4 — Open questions / gaps to investigate

1. **What exactly triggers workspace cleanup?** Test the hypothesis that `terminal_states` membership flips it. Run a controlled experiment.
2. **How does the scheduler decide claim order?** `linear-publish.yaml` defines the wave structure but the scheduler reorders. Investigate the algorithm by reading the binary's source (or by instrumenting log levels).
3. **What does OpenHands SDK do internally per ticket?** Read `~/.opensymphony/openhands-server/.venv/lib/python3.12/site-packages/openhands/` and trace one ticket's lifecycle.
4. **How does the agent rework on PR feedback?** WORKFLOW.md references `Rework` and `land` skills we didn't test today. Try modifying a PR comment on a merged ticket and observe.
5. **Memory area derivation** — what extracts the area tags from a ticket? Reading the capture code will reveal whether it's regex-based on title or content-based.

---

## 5 — Next steps roadmap

### Immediate (this codebase)
- **None — purely study and observation.** No skill code yet.

### Next session (after operator returns)
- Read source of OpenHands SDK ticket lifecycle (single function = `openhands.agent_server.run`).
- Extend this doc with observations from a controlled run (1 ticket, log everything).

### Within next few sessions
- **TUI MVP** — Python script with `rich`/`textual` reading Linear API + local opensymphony control-plane to show `Linear-state | scheduler-queued | worker-running | done` columns. ~200 LOC. No LLM involved. Useful for current debugging too.

### Mid-term
- **Skill draft `dev-loop`** — `~/.claude/skills/dev-loop/SKILL.md` + tools/. MVP scope:
  - Single ticket, single workspace
  - Input: path to task spec
  - Output: branch with commit, tests passing
  - No Linear sync yet, no concurrency, no memory
- Iteratively add: memory capsule generation, blocker check (read DAG from `linear-publish.yaml`), multi-ticket concurrency via parallel worktrees.

### Long-term
- DAG-aware scheduling
- Replace opensymphony entirely (or coexist) for similar projects
- Skill becomes published primitive for any AI-DLC project

---

## 6 — References

- WORKFLOW.md current frontmatter:
  - `active_states: [Todo, In Progress]`
  - `terminal_states: [In Review, Done, Canceled, Duplicate]`
  - `polling.interval_ms: 5000`
