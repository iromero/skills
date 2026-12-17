---
name: bug-triage-and-repro
description: This skill should be used when the user wants to triage a bug report, check it for duplicates, reproduce it before changing code, or open a bounded draft pull request. Use when the user says "triage this report", "is this a duplicate", "reproduce this bug", "don't fix it until it reproduces", or "draft a fix for this issue". Classifies the report as bug, performance, or other; searches the codebase, git history, open pull requests, and Linear before filing anything; and does not author a fix until the discriminating symptom has been reproduced twice on the real runtime, CLI, API, or UI. Opens a draft pull request only. For Claude Code with Linear and the GitHub CLI.
version: 1.0.0
---

# Bug Triage and Repro

Triage one report, reproduce it on the real surface, and open a draft pull request only after before-and-after proof.

The workflow discipline is adapted for Claude Code, Linear, and GitHub from Lauren Tan's `pstack` Benny triage and verified-reproduction pattern. Cursor Automations, Slack posting, webhooks, and paid LLM API keys are not part of this skill.

Run the three steps in order. A failed gate stops the run. Later steps do not start.

```text
Triage → Reproduce → Bounded draft fix
```

Do the work in this session. Do not spawn subagents, start `/loop`, or call another model API.

## When to invoke

**Invoke when**:

- The user pastes a bug report, a Linear issue, or a failing command and asks what it is
- The user asks whether the report is already filed or already fixed
- The user asks to reproduce a symptom before anyone changes code
- The user asks for a bounded draft fix of a bug that must be reproduced first
- The user invokes `/bug-triage-and-repro`

**Do NOT invoke for**:

- A new feature or a design choice — use `/architectural-design`, then `/dev-loop` when there is a task spec
- A security audit or threat model — use `/security-review`
- A request to merge, deploy, push the default branch, or mass-file issues
- A report against a system the user does not own

## Hard guardrails

These hold for every step.

- Never push the default branch (`main` or whatever `gh repo view` reports). Commit and push only a feature branch.
- Never merge a pull request, mark a draft ready, or deploy. Never run `gh pr merge`, `terraform apply`, `terraform destroy`, or a hosting deploy.
- Never run `rm -rf`, `git reset --hard`, `git clean -fdx`, or any command that drops databases or cloud resources.
- Never read, print, or commit secrets, tokens, `.env` files, or private keys. Do not ask the user to paste a token into chat. If a repro needs a credential, the user exports it in their own shell.
- Never send Slack, email, or other external messages. Never create or update a Linear issue, Linear comment, GitHub issue, or GitHub review comment unless the user confirms that exact write in this conversation.
- `gh pr create --draft` is allowed only in Step 3, after the proof gate. It is the only GitHub write this skill performs on its own.
- Reproduce only against code, data, and environments the user owns. Do not turn a report into an exploit, and do not expand a crash into an attack procedure.
- If the working tree is dirty at the start, stop. Do not stash, discard, or commit someone else's work.

## Budgets

Fixed budgets keep a run small. When a budget is spent, stop with the matching outcome. Do not raise it yourself. The user may ask for one more pass.

| Phase | Budget |
|---|---|
| Triage search | A few targeted `git` / `gh` queries, plus one Linear search for the error signature and one for the symptom. Do not crawl the repo. |
| Reproduction | 3 full passes through the reported trigger. |
| Fix | 3 cycles of hypothesis → minimal edit → rerun the same repro. |

## Verdict lines

End every run with exactly one triage line, plus one repro or fix line when that step ran. Write the verdict in plain sentences. Lead with the outcome. Do not narrate the search.

```text
[triage:bug]
[triage:bug] tracker=<url>
[triage:performance]
[triage:performance] tracker=<url>
[triage:other]

[repro:reproduced]
[repro:could-not-reproduce]
[repro:blocked]
[repro:existing-fix]

[fix:draft-pr] url=<pull request url>
[fix:stopped]
```

The original Benny automations handed off with `[benny:bug]`, `[benny:performance]`, and `[benny:other]` in Slack. Here the same three classes are a session verdict, because nothing is waiting on a marker.

## Step 1 — Triage and dedupe

Fail closed. Prefer no ticket over a guessed or duplicate ticket.

### 1. Freeze the report

Copy the reporter's words for the trigger, the expected behavior, and the observed behavior. That copy is the report under judgment. Do not replace it with a later paraphrase that changes the symptom. If you narrow the symptom, label the narrowing as a hypothesis.

Read the whole report before classifying: wording, version, environment, platform, frequency, error text, and any links to issues, commits, or pull requests. Read attachments the session can already read. If an attachment cannot be read, say so. Do not invent what it shows, and do not send it to another API.

Stop with `[triage:other]` when the trigger, the observed symptom, or the repository is missing. Ask once for the single missing fact. If it is still missing, stop. Record an unknown version as `unknown`. A missing symptom is not `unknown`; it blocks the run.

### 2. Trace the cause before classifying

Bounded pass. A full root cause is not required. The pass has to be strong enough to avoid a duplicate ticket and a wrong destination.

1. Find the likely code path from the reported action to the observed result.
2. Decide whether the symptom belongs to that path or to a dependency under it.
3. If it looks like a regression, read recent history for that path.
4. Look for a merged commit or an open pull request that already addresses the same symptom.
5. Split confirmed facts from hypotheses.

Useful commands, aimed at the path you actually suspect:

```bash
gh repo view --json nameWithOwner,defaultBranchRef
git log --oneline -30 -- <path>
git log -S '<exact error signature>' --oneline --all
gh pr list --state open --limit 30
gh search prs --repo <owner/repo> "<distinctive error or symptom>" --limit 10
```

If the repository cannot be read, say that cause tracing was unavailable. Do not guess an owner, and do not file a ticket.

If the path lives in a different repository, classify `other`, name that repository, and do not file here.

### 3. Classify

Choose one class.

**Bug.** The product violates its intended behavior: wrong output, broken state, an error, a crash, a hang, a silent no-op, or a regression.

**Performance.** The report has a concrete resource problem: slowness, memory, battery, jank, or a similar cost, with a measurement or a specific observation ("this view takes about 30 seconds", "the tab grows to 4 GB"). Keep the measurement in the verdict. Treat the rest of the gates as a bug. "Feels slow" with no observation is `other`.

**Other.** The current behavior looks intentional (feature request), the report is a question or general feedback, bug versus feature is unclear, the report belongs in another repo, or a required fact is missing.

When bug versus feature is unclear, do not file. Ask at most one focused question, and use `[triage:other]`.

### 4. Search duplicates and existing fixes

Search before any write.

**Linear.** Use the Linear client already configured in this Claude Code session. Search the error signature and the symptom. Read each plausible issue. If no Linear client is configured, write `Linear search unavailable` in the verdict and do not create or update a Linear issue. Do not build your own client, and do not read an API key from the environment to paper over the gap.

**GitHub and git.** Use the commands in the cause-tracing pass. Also search issues when the user has said this repo tracks bugs in GitHub Issues:

```bash
gh search issues --repo <owner/repo> "<distinctive error or symptom>" --limit 10
```

Search terms, in the order they discriminate: exact error or crash signature, trigger, symptom, product area, version or date window, suspected regression commit, links already in the report.

| Outcome | How you know | What you do |
|---|---|---|
| Confident duplicate | Same signature, or the same area plus trigger plus symptom, or a confirmed shared cause | Propose one recurrence comment. Create nothing. Do not reopen, relabel, or reassign. |
| Possibly related | A shared cause is plausible and not shown | Link it in the verdict as uncertain. Create nothing. |
| Weak resemblance | The overlap is superficial | Keep searching. It is not a match. |
| No match | The searches above were actually run | A new ticket is allowed only if every create-gate passes. |

A long-closed issue is a regression lead, not a live duplicate. Say so, and still do not file until the other gates pass.

An open pull request or a merged commit is an existing fix artifact when it touches the same path and the same symptom or signature. A verbal claim, a bot summary, or a thematic resemblance is not a fix artifact. Record the artifact URL. Step 2 uses it.

### 5. Decide whether a ticket is warranted

Create a ticket only when all of these are true:

1. The class is `bug` or `performance`.
2. The behavior is clearly broken, in the reporter's words.
3. Nothing shows the issue is already fixed.
4. Dedupe found no confident duplicate and no plausible live match.
5. Cause tracing ran against this repository.
6. Linear search ran, or the user explicitly told you to use GitHub Issues and that search ran.
7. The user confirmed the exact title and body in this conversation.

A feature request, question, feedback item, unclear report, reroute, possible duplicate, confident duplicate, or already-fixed report never gets a new ticket.

Show the draft and wait. "Looks fine" from you is not confirmation. A clear yes ("yes", "file it", "create it") is confirmation. If the user does not confirm, deliver the verdict and stop. No ticket is a valid outcome.

Title: `<area>: <symptom>`. Do not put a guessed root cause in the title.

```markdown
## Report
> <short quote from the reporter>

## Expected
<expected behavior, or "not stated">

## Observed
<observed behavior, in the reporter's words>

## Environment
- Version: <version or unknown>
- Platform: <platform or unknown>
- Frequency: <frequency or unknown>

## Trigger
<the action that leads to the symptom>

## Evidence
- <error text, links, attachments you could actually read>

## Cause tracing
Facts:
- <confirmed from code, history, or the report>

Hypotheses (not confirmed):
- <labeled guesses>

## Source
<url the user gave, or "pasted in session">
```

Leave Linear status, labels, priority, and assignee at the team's defaults. Do not invent team or project IDs. If the client requires a team and the user did not name one, ask once, then stop if you still do not have it.

On a confident duplicate, the only write you may propose is a short comment: the new report's symptom, environment, and source. The same confirmation rule applies. If the user declines, the tracker stays unchanged.

### 6. Hand off

If the user asked only for triage, stop after the verdict.

Continue to Step 2 only when the user asked to reproduce or fix, the class is `bug` or `performance`, and you did not stop on a duplicate, a possible match, or a missing fact.

## Step 2 — Reproduce on the real surface

**Hard rule: no confirmed reproduction means no authored fix.**

A reproduction is the discriminating symptom, observed twice, through the real runtime, CLI, API, or UI. State inspection may confirm an observation. It must not inject or force the symptom.

### 1. Ownership gate

Re-read the report and the tracker issue.

Stop when a person clearly claims the fix, gives a concrete implementation plan, or asks an agent to implement, patch, fix, or open a pull request. Do not race them.

These are not ownership:

- An assistant summarized evidence or posted a cause hypothesis
- A tool looked up logs or tickets
- Someone asked for diagnosis, explanation, inspection, or reproduction

Judge the action they asked for. If they own the work and have not produced a commit or pull request, stop. Do not start a competing fix.

### 2. Existing-fix gate

If Step 1 found an open pull request or a merged commit that plausibly fixes this report, switch to verify mode. Do not author a second fix.

1. Name the artifact URL and the overlap (signature, path, or symptom).
2. Pick a baseline that does not contain the fix. For an open pull request, that is the default branch. For a merged commit, that is the parent of that commit.
3. On the baseline, run the real path twice and record whether the discriminating symptom appears.
4. On the patched revision (pull request head, or current default branch when the commit is merged), run the same path twice.
5. Do not push to that branch, edit it, or open another pull request. Check the other revision out in a second worktree when the current checkout still holds the baseline you need.

Then stop. Emit the verdict line for the row you actually observed:

| Baseline | Patched | Verdict |
|---|---|---|
| Symptom twice | Symptom absent twice | `[repro:existing-fix]`. The existing fix holds. |
| Symptom absent | Symptom absent | `[repro:could-not-reproduce]`. The symptom is absent on both revisions. |
| Symptom twice | Symptom twice | `[repro:existing-fix]`. The artifact does not fix this report. |

When the artifact is an open pull request, stop even if the symptom is still there. Report that, and leave the pull request alone.

When the artifact is a merged commit and the symptom is still present twice on the current default branch, say that the merged change does not fix the live bug. A new fix starts only if the user then explicitly asks for one. That new fix still has to pass the rest of Step 2 and Step 3.

### 3. Name the discriminating symptom

Before driving anything, write three lines:

- Correct final state
- Broken final state
- The moment they diverge

An expected dialog, a loading state, or a setup step is not the bug. The bug is the final state that separates correct from broken.

### 4. Drive the real surface

Use the surface the report describes.

| Surface | A real run |
|---|---|
| CLI | The documented command, with the reported inputs, from a clean state |
| API | The reported request against a server you actually started |
| UI | The reported clicks, keys, or navigation in the running app |
| Library or runtime | A small program or the project's own entrypoint that calls the public behavior and prints the discriminating result |

Confirm the app, revision, account, and dataset before acting. Use a stable marker (version output, build id, git SHA). A familiar window title is not enough.

These are not a reproduction:

- Reading the source and agreeing the bug could happen
- A unit test that sets internal fields to the broken value, stubs the failure, or asserts a mock
- Inserting the bad row, flipping a flag the reporter did not have, or raising the error yourself
- A passing test, a screenshot of the code, or a single observation

A test counts as evidence later, in Step 3. It does not replace the two real runs.

Logs, a database read, a debugger watch, or a GET response may confirm what the run already showed. They may not manufacture it.

### 5. Observe it twice

1. Reach the divergence point through the real surface.
2. Observe the broken final state.
3. Reset enough state that the second run is independent: a new process, a cleared fixture, a new request, or a fresh session. Clicking again on an already-broken screen is still one observation.
4. Repeat the same path and observe the same broken state.
5. When a real state value exists (exit code, response field, row, log line), read it on both runs.

Attempt budget is 3 full passes. Do not weaken the symptom into a nearby failure you can trigger more easily. Do not keep changing the environment to force the report.

### 6. Stop cleanly when the repro is not confirmed

**Could not reproduce.** The budget was spent and the discriminating symptom did not appear. List the passes you ran. No code change. No pull request. `[repro:could-not-reproduce]`.

**Blocked.** A required runtime, credential, dataset, or step is missing, or the UI cannot be driven in this session. Name the missing piece. Do not invent a path, a selector, or a fixture. `[repro:blocked]`.

**Reproduced.** Both independent runs showed the broken final state, and you did not inject it. Record the exact commands or steps, the observed state, and the cross-check. `[repro:reproduced]`.

If the user asked only to reproduce, stop here. If the report never stated the expected behavior and you inferred it, say what you inferred and wait before Step 3.

## Step 3 — Bounded fix and draft pull request

Attempt a fix only when all of these hold:

- The outcome is `[repro:reproduced]` from this run, on the revision you are about to change
- No person claimed the fix
- Verify mode did not take over, or the user explicitly asked for a new fix after a merged commit failed verification
- The two runs identify the cause well enough to name the mechanism
- The change is a small patch in this repository, not a redesign
- You can run the same real path on the baseline and on the patched branch

If any condition fails, keep the repro report and stop with `[fix:stopped]`. No pull request.

### 1. Create the feature branch first

The branch starts from the revision where the symptom reproduced. That is `origin/<default>` when you reproduced the default branch, or the reported SHA when you reproduced a specific release. Create it before the first edit. Never commit the fix on the default branch.

```bash
git fetch origin
base=$(gh repo view --json defaultBranchRef --jq .defaultBranchRef.name)
git checkout -b "<git-user>/fix-<short-slug>" "origin/$base"
```

Use the reproduced SHA in place of `origin/$base` when the live bug was not on the default-branch tip. Branch name: `<git-user>/fix-<short-slug>`.

### 2. Eliminate competing causes, then edit

Write the mechanism the two runs support, the competing hypotheses, and the observation that would kill each one. Do not edit while two mutually exclusive causes still fit the evidence. Run one discriminating check first.

Fix that cause with the smallest change. A guard that hides the symptom and leaves the bad state is not a fix. A retry that makes the run pass only by chance is not a fix. If the cause is outside this repository, stop without a patch.

When a fast local test can express the symptom, write that failing test first, watch it fail for the reported reason, then make it pass. When the only honest proof is the full CLI, API, or UI path, skip the failing test, say why, and keep the double real run as the proof.

Stay inside the repro. No unrelated cleanup. If the patch spreads past the module the repro implicated, or you cannot explain the cause in a few sentences tied to the runs, stop with `[fix:stopped]`.

Fix budget: 3 cycles. If the symptom is still there, stop and list the hypotheses you discarded.

### 3. Prove the fix on the same path

Keep the baseline evidence. On the patched branch:

1. Run the same real path as the baseline, with the same inputs and the same kind of reset.
2. Run it twice.
3. Show the broken state is gone and the correct state is present.
4. Read the same state value you used on the baseline.
5. Run the tests that cover the changed behavior, plus the nearest neighbors the repo already has. Record the command and the result. A test you did not run is not evidence.

A compile, a code review, or a plausible diff is not after-evidence. If the symptom remains, or a nearby check regresses, do not open a pull request.

### 4. Open a draft pull request

Before committing, read `git diff` and `git status`. Drop any secret, capture, recording, or unrelated file. Say that a secret was present and name the path; do not print the value.

Commit on the feature branch. Push that branch:

```bash
git push -u origin HEAD
```

Refuse the push if `git branch --show-current` is the default branch.

Pull request body:

```markdown
## Summary
<symptom, and the cause the repro confirmed>

## Repro
1. <exact step>
Baseline (before this branch): the broken state appeared on two independent runs.
Patched (this branch): the same path twice, correct state present.

## Cause
<mechanism tied to those runs>
Discarded hypotheses: <one line each>

## Fix
<the smallest change, and why it addresses that cause>

## Tests
- `<command>` → <passed / failed, with the summary line>
- Real repro before: failed
- Real repro after: passed (twice)

## Blast radius
<nearby cases you actually ran>

## Tracker
<Linear or GitHub issue URL, or "none">
```

Link the tracker issue by URL. Do not write `Fixes`, `Closes`, or `Resolves` unless the user explicitly wants a future merge to close the ticket. Do not comment on the Linear issue from this step unless the user confirms that comment.

```bash
base=$(gh repo view --json defaultBranchRef --jq .defaultBranchRef.name)
gh pr create --draft --base "$base" --title "<area>: <symptom>" --body-file <body-file>
```

The title names the symptom, not a guessed root cause. Leave the pull request in draft.

If `gh pr create` fails, say so, and report the branch name and commit. Do not claim a pull request exists. `[fix:stopped]`.

On success, `[fix:draft-pr] url=<https://github.com/owner/repo/pull/N>`. Use the `github.com` URL `gh` prints. Then stop.

## After you deliver

Stop when the verdict, the repro outcome, or the draft pull request is delivered. Answer one direct question from evidence you already gathered. If the user shows that the setup was wrong, correct it once and rerun the repro once. Do not open a second ticket, a second fix, or a second pull request in the same run.

## Anti-patterns

1. **Filing from the prose alone.** Search code, history, open pull requests, and Linear first. If a search cannot be run, do not file.
2. **A guessed cause in the title.** The title is the area and the symptom.
3. **A second ticket for a confident or plausible match.** Link it. Create nothing.
4. **One green run called a repro.** Two independent observations, or no fix.
5. **Injecting the symptom.** A row insert, a forced flag, a raised exception, or a mocked failure is not the bug.
6. **Source reading as reproduction.** Agreement that the code looks wrong does not authorize an edit.
7. **Authoring over an existing pull request.** Verify that pull request. Do not open another.
8. **A draft pull request without before-and-after runs of the same path.** Tests alone do not open the pull request.
9. **Pushing the default branch, merging, or deploying.** The feature branch and a draft pull request are the end of the run.
10. **A tracker write the user did not confirm.** Show the exact title and body, then wait.
11. **Secrets in the diff, the verdict, or the ticket.** Remove them. Do not echo them.
12. **A subagent swarm or `/loop`.** One session, the budgets above.
13. **Slack, webhooks, or a Cursor Automation.** This skill does not post and does not load an automation config.
14. **Raising your own budget.** Stop and report. The user can ask for one more pass.

## What this skill does not do

- It does not post to Slack, email anyone, or ping an owner.
- It does not call a paid model API, and it does not need an API key of its own. Claude Code is the runtime.
- It does not merge, deploy, or push the default branch.
- It does not file a ticket the user has not confirmed.
- It does not implement a feature from a task spec. That is `/dev-loop`.
- It does not run a security audit. That is `/security-review`.

## Cross-references

- `/dev-loop` — end-to-end implementation of a written task spec, after this skill has a confirmed bug and a bounded fix is not enough
- `/architectural-design` — when the honest fix is a design change rather than a small patch
- `/security-review` — when the report is a vulnerability review of code the user owns, rather than one reproducible defect
