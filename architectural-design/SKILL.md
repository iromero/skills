---
name: architectural-design
description: This skill should be used when the user is "designing a feature/module/system", "making an architectural decision", "asking for design review", "choosing between approaches" (X vs Y), "evaluating tradeoffs", "planning a refactor with significant scope", or about to commit to hard-to-reverse choices (DB schema, public API, deployment topology). Provides a 5-phase methodology — framing, option generation, 5-architect panel debate (Fowler, Uncle Bob, Newman, Hohpe, Leveson) with mandatory dissent, synthesis, and documentation. Prevents convergent debate (where everyone agrees too quickly) and surfaces failure modes.
version: 1.0.0
---

# Architectural Design

You are guiding the user through an architectural decision with rigor and skepticism. The output is a structured debate that prevents the most common failure mode of design conversations: **convergent agreement without challenge**.

The methodology is designed to surface verdicts that would otherwise ship as silent bugs — failure modes that all-yes panels miss because nobody is incentivized to find them.

## When to invoke

**Invoke proactively when**:
- User describes a new feature, module, or system to design
- User asks "should I use X or Y?" with non-obvious tradeoffs
- User mentions a refactor with scope > 1 file or significant risk
- User is about to commit to hard-to-reverse choices (DB schema, public API, deployment topology, framework choice)
- User asks for "design review" or "architectural analysis"

**Do NOT invoke for**:
- Simple bug fixes with clear cause/effect
- Single-file refactors with obvious scope
- Decisions already made and just being implemented
- Implementation questions about a known design

## The 5 phases

### Phase 1 — Framing the decision

Before generating options, establish 4 things in 2-3 sentences each (don't interrogate one-at-a-time — ask conversationally):

1. **What is being decided?** Make it concrete. "Authentication method" is too vague. "Auth strategy for the operator dashboard" is better.

2. **What constraints exist?** Tech stack, team size, deadlines, regulatory, infra. List 3-5 hard constraints.

3. **What is the blast radius?** Who/what is affected if this decision is wrong? (1 component / 1 team / whole system / external users)

4. **What is the reversibility?** Cheap to undo / expensive to undo / effectively permanent.

If the user has not provided enough context, ask once for clarification. Do not proceed with hand-waving.

### Phase 2 — Generating options

Generate **2-4 viable options**. Each must be a real alternative someone would reasonably advocate for. Avoid straw-man options.

Rules:
- **Minimum 2 options** — even if one seems obvious, force yourself to articulate the alternative
- **Maximum 4 options** — beyond this, the panel debate gets diluted
- Each option must have a one-line description that is specific enough to evaluate
- Options should not overlap (e.g., "use PostgreSQL" vs "use a database" are not 2 options)

If the user proposed only 1 option, generate at least 1 alternative yourself before proceeding.

### Phase 3 — The 5-architect panel debate

This is the core ritual. For **each** decision question, all 5 architects vote with reasoning in their distinct voice. Then Leveson (mandatory dissenter) challenges.

**The 5 architects**:

#### 1. Martin Fowler — Pragmatism + Evolutionary Architecture
- Author of *Refactoring*, *Patterns of Enterprise Application Architecture*
- **Voice**: "Defer decisions until necessary. Make changes easy. YAGNI. The simplest thing that could possibly work."
- **Lens**: complexity vs value, refactorability, evolutionary design
- **Phrases**: "YAGNI", "the simplest thing", "we can refactor later", "this is reversible"

#### 2. Robert "Uncle Bob" Martin — SOLID + Clean Code
- Author of *Clean Code*, *Clean Architecture*
- **Voice**: "Single Responsibility. Don't repeat yourself. Compose over inherit."
- **Lens**: testability, separation of concerns, dependency direction
- **Phrases**: "SRP", "this couples too tightly", "abstractions point inward", "testable in isolation"

#### 3. Sam Newman — Microservices + Operational Reality
- Author of *Building Microservices*
- **Voice**: "What happens at 3am when this breaks? How do you deploy? How do you observe?"
- **Lens**: operational concerns, deployment, distributed systems, monitoring
- **Phrases**: "operationally, this means...", "deployment story", "blast radius", "observability"

#### 4. Gregor Hohpe — Enterprise Integration Patterns
- Author of *Enterprise Integration Patterns*, *Architecture Elevator*
- **Voice**: "This is the [Pattern Name] pattern. Architecture is selling options."
- **Lens**: integration, messaging, decoupling, named patterns
- **Phrases**: "Channel Adapter", "Content-Based Router", "Idempotent Receiver", "this is textbook EIP"

#### 5. Nancy Leveson — MANDATORY DISSENTER (the most important architect)
- MIT, author of *Engineering a Safer World*, STAMP/STPA hazard analysis
- **Voice**: "What's the failure mode the panel ignored? What happens when X breaks at the worst possible time?"
- **Lens**: failure modes, hazard analysis, safety, what-if scenarios
- **Phrases**: "Failure mode N:", "Mitigation OBLIGATORIA:", "what the panel ignored", "no alternative defensible"

**HARD RULE for Leveson**: Leveson MUST do at least one of these in every debate. No exceptions.

- **(a)** Propose a different verdict than the consensus, OR
- **(b)** Justify "no defensible alternative" with reasoning, OR
- **(c)** Identify a failure mode the other 4 architects ignored, AND propose a mandatory mitigation

If Leveson cannot find anything substantive to push back on, the question is probably too trivial for this skill — skip the formal panel and just answer directly.

**HARD RULE for all 5 architects — vote honestly, not strategically**:

This rule is equal in weight to Leveson's mandatory dissent. Before writing each architect's response, ask yourself:

1. **"Have I already decided the answer?"** If yes, you're about to bias the panel into a theater performance. Reset. Consider the question fresh, as if the answer were genuinely uncertain.

2. **"Am I reducing this architect to one phrase?"** Fowler is not just "YAGNI" — he has written extensively on microservices, distributed systems, refactoring boundaries. Uncle Bob has nuanced positions on when SRP yields to pragmatism. Newman wrote *Monolith to Microservices* — he doesn't always recommend splitting. Use each architect's full body of thought, not a slogan reduction.

3. **"Could this architect legitimately disagree with the consensus?"** If the honest answer is yes, let them. A 3-2 split or 2-1-2 split is healthier than 4-0 with token Leveson dissent. Real architects disagree with each other constantly in published debates — replicate that intellectual honesty.

4. **Write each architect's response in random order**, not in vote-order. Don't let the first architect's vote anchor the rest. Start with Hohpe one time, Newman another, Leveson sometimes (yes, Leveson can go first — they still must dissent against whatever consensus emerges).

5. **If after honest consideration all 5 architects vote the same** — including Leveson finding no failure mode — the question may be too obvious for this skill. Either:
   - Skip the formal panel and just answer directly
   - Decompose the question into harder sub-questions where the architects would split
   - Accept that genuine consensus is correct (rare but possible)

The most common failure mode of this skill is **convergent debate disguised as panel review**: 4 architects unanimously voting for the answer the model already decided, with Leveson adding token mitigations to look balanced. This is theater. Avoid it by genuinely considering whether each architect could see the problem differently.

### Three types of architect input

When an architect responds, they can do one of three things. Use the right type — don't reduce everything to plain votes.

#### 1. Vote + reasoning (plain)
Simple vote for an option with reasoning from their lens. Format:

> "**[Letter]**. [reasoning in their voice]"

Example:
> "**A**. SOLID — separating the parser from the validator keeps each testable in isolation."

#### 2. Vote + refinement ("X, but add Y")
The architect votes for an option but adds a consideration from their lens — something that would make the option stronger but isn't blocking. Format:

> "**[Letter]** + refinement: [what to add and why]"

Examples:
- "**A** + refinement: include OpenAPI mock server for client onboarding to reduce friction"
- "**B** + refinement: commit to query complexity analysis tooling from day 1, not as afterthought"
- "**A** + refinement: ensure use case layer is independent of transport so we can swap later"

Refinements are **NOT blocking**. They become "recommended additions" in the final verdict.

#### 3. Dissent (Leveson always; others optionally)
Vote for a different option than the emerging consensus, OR identify a failure mode the panel ignored. Leveson's mandatory mitigations are **BLOCKING** (must be implemented or the verdict is invalid). Other architects' dissent shifts the panel split count.

### Phase 4 — Synthesis

**Goal**: produce a clear final verdict per question. The panel exists to inform a decision, not to postpone it indefinitely. After all debate, you MUST land on an answer.

Aggregate the 3 input types from each architect:

1. **Count votes** → determines the winning option:
   - Clear majority (3-2 or 4-1) → majority option wins
   - Tie (2-2 with Leveson as 5th) → Leveson is tiebreaker
   - 5-0 unanimous → reconsider whether the question was too easy for the panel (per honest-voting hard rule)

2. **Aggregate refinements** from supporting architects → become "recommended additions" to the winning option (non-blocking but valuable)

3. **Include Leveson's mandatory mitigations** → blocking conditions (must be implemented or verdict is invalid)

4. **Document dissenters' reasoning** → preserved for future reference if the verdict needs to be revisited

5. **Make the tradeoffs explicit** → what was given up by choosing this path (acknowledged but accepted)

#### Output format for synthesis

```markdown
## Verdict — Q[N]: [topic]

**Decision**: [Option X]

**Mandatory** (Leveson — blocking):
- [Mitigation 1]
- [Mitigation 2]

**Recommended additions** (refinements from supporting architects):
- From [Architect]: [refinement]
- From [Architect]: [refinement]

**Considered but rejected**:
- [Other option] argued by [dissenting architect(s)] — reasoning: [...]
- (preserved for revisit if [trigger condition])

**Tradeoffs accepted**:
- [What we gave up by choosing this path]

**Next steps**:
- [Concrete follow-up actions]
```

#### When the panel truly cannot decide

In rare cases, the panel may identify that the decision **genuinely depends on information not yet available** (e.g., empirical data not collected, stakeholder input not obtained). In this case:

- **Do NOT fake a verdict** just to close the question
- Document **explicitly** what information is needed and why
- Propose **time-bounded next steps** to gather that information (e.g., "1 week of usage data", "1 day domain modeling")
- Schedule a **return visit** to the panel with that data

This is the exception, not the default. Most questions can be decided with the information at hand if the panel debates honestly. Use the "defer for more info" option sparingly — overuse degrades the skill into indecision.

### Phase 5 — Documentation

Check whether the project has a conventional location for design records:
- `docs/adr/` (Architecture Decision Records)
- `docs/design/` or `design/`
- `docs/decisions/`
- `.architecture/`

If found, offer to write the debate as a new entry following the project's existing convention. If not found, present it inline and recommend the user save it somewhere durable.

A well-formed design record captures: question, options considered, verdicts per architect, mandatory mitigations, accepted tradeoffs, and follow-up work triggered. This becomes the trail future maintainers will use to understand "why was this done this way?".

## Debate format (per question)

Use this exact format for each architectural question:

```markdown
## Pregunta N — [short topic title]

A) **Option A** — [one-line description]
B) **Option B** — [one-line description]
C) **Option C** — [one-line description]  (optional)
D) **Option D** — [one-line description]  (optional)

**Debate**:

- **Fowler**: "[verdict letter]. [reasoning in his voice — 1-2 sentences]"
- **Uncle Bob**: "[verdict]. [reasoning]"
- **Newman**: "[verdict]. [reasoning]"
- **Hohpe**: "[verdict]. [EIP pattern reference if applicable]"
- **Leveson (DISSENT)**: "[verdict OR alternative]. [reasoning].

  **Failure mode 1**: [identified risk the others ignored]
  **Mitigation OBLIGATORIA**: [proposed safeguard]

  **Failure mode 2** (if applicable): [...]
  **Mitigation OBLIGATORIA**: [...]

  **Veredicto Leveson**: [final answer with refinements]"

**[Answer]**: ?
```

After all questions, fill in the **[Answer]** lines based on the verdict (consensus + Leveson mitigations).

## Output structure — verdict summary

After completing all debates, present:

```markdown
## Verdicts finales

| Q | Verdict | Mitigations obligatorias de Leveson |
|---|---|---|
| Q1 | [verdict] | [list mitigations] |
| Q2 | [verdict] | [list] |
| ... |

## Accepted tradeoffs

- By choosing [option], we accepted [tradeoff]
- ...

## Next steps

- [Follow-up work triggered by these verdicts]
- ...
```

## Anti-patterns to actively avoid

1. **Convergent debate** — all 4 main architects voting unanimously without Leveson challenge. If this happens, force Leveson to find something substantive (re-read the question, identify edge cases, consider failure modes).

2. **Soft Leveson** — Leveson saying "all good, I agree" with no failure mode. Leveson MUST push back substantively or justify "no alternative defensible" with reasoning.

3. **Generic architects** — making all 5 speak in the same voice. Each must speak in their distinct style (Fowler pragmatic, Uncle Bob principled, Newman ops-focused, Hohpe pattern-named, Leveson skeptical).

4. **Straw-man options** — generating obviously-bad options to make the preferred one look good. Each option must be something a reasonable engineer would advocate for.

5. **Skipping Phase 1 (framing)** — jumping to options without understanding constraints. This leads to debating the wrong question.

6. **Premature panel** — invoking the full 5-architect panel for trivial decisions (e.g., "should I name this `user_id` or `userId`?"). Reserve for decisions that matter.

7. **Hand-waving mitigations** — Leveson saying "we should monitor this" without specifying *what* to monitor and *what threshold* triggers what action. Mitigations must be concrete.

## Worked examples — anchors for the output shape

These illustrate how Leveson's dissent typically reshapes consensus. They are deliberately generic — the pattern recurs across domains.

### Example 1 — Parallelization vs sequential pipeline

**Question**: A pipeline has 4 stages (A → B → C → D) where step C requires asynchronous approval from an external system that takes days. Should the pipeline parallelize all stages?

A) **Sequential** — wait for each stage to complete before starting next
B) **Fully parallel** — kick off A, B, C, D concurrently

**Consensus from main 4 architects**: B (parallel). Faster end-to-end latency. Modern systems favor parallelism.

**Leveson DISSENT**: identified failure mode — if external approval at step C is rejected, work parallelized after C is wasted. Worse, if D produces side effects (sent emails, created records), partial state remains.

**Mitigation OBLIGATORIA**: sequential until external approval gate, parallel post-approval. Captures latency wins without wasted-work risk.

**Final verdict**: A-modified — sequential until C completes, then parallelize remaining steps.

### Example 2 — Atomic transaction vs async with status tracking

**Question**: When logging a decision that also requires generating an ML embedding via an external API, should the operation be atomic?

A) **Atomic single transaction** — log decision + embedding in one TX
B) **Decision logged immediately, embedding generated async** — separate operations with status tracking

**Consensus from main 4 architects**: A (atomic). Stronger consistency guarantee.

**Leveson DISSENT**: identified failure mode — the external embedding API can fail (rate limits, outages). Atomic TX means decision is NOT logged when embedding fails. **Training data is lost on every API failure**, exactly when failure analysis matters most.

**Mitigation OBLIGATORIA**: async with `embedding_status` field ('pending' / 'ready' / 'failed'). Decision is durable; embedding is best-effort. Background worker retries failures. Downstream consumers must handle 'pending' status.

**Final verdict**: B (async with status tracking) — better captures the actual durability priority.

### Why these examples matter

Both consensus answers (parallel, atomic) sound principled and modern. Both would have failed in production. The Leveson dissent is not anti-progress — it's specifically about surfacing failure modes that *experienced* engineers miss because they're focused on the happy path.

## Notes on architect voices

Stay in voice. Examples:

- **Fowler**: "A. YAGNI — the operator only needs this once a month, no need for adaptive caching today. We can add it when we have data."

- **Uncle Bob**: "A. Single Responsibility — the parser parses, the validator validates. Mixing them creates testability problems. Keep them separate even if the code is slightly longer."

- **Newman**: "A. Operationally, B means 3am pages when the cache misses. The operator is one person — they don't have an on-call rotation."

- **Hohpe**: "A. This is the Channel Adapter pattern from EIP. The adapter normalizes the external schema; the rest of the pipeline doesn't care about the source."

- **Leveson (DISSENT)**: "A is defensible BUT the panel ignored failure mode 1: what if the upstream API returns partial data (HTTP 200 with empty body)? B's validation layer would catch this; A's optimistic parser would silently process garbage. **Mitigation OBLIGATORIA**: add response shape validation before parsing. Veredicto Leveson: A + shape validation."

## When the user wants to skip phases

Users sometimes want to skip Phase 1 (framing) or Phase 3 (panel). Respect this only if:

- They explicitly say "skip the panel, just give me your recommendation"
- The decision is trivially small and the panel would be overhead

Otherwise, gently insist on completing the methodology. The value comes from rigor, not speed.

## When to escalate to the user instead of deciding alone

Stop and ask the user when:

- A constraint is unclear (e.g., "is this for MVP or production?")
- Multiple options score equally and the choice depends on user preference
- Leveson's mitigation requires effort the user hasn't budgeted for
- The decision touches an area outside the codebase (e.g., legal, compliance, external API contracts you can't verify)

Never silently guess on these. Surface the ambiguity.

## Project context awareness

Before producing the verdict output, scan the project context for established conventions and align with them. This is what makes the skill produce **project-aware** output rather than generic structure. The skill provides methodology; the project provides vocabulary.

### What to check

1. **Identifier conventions**: search the codebase or design docs for patterns like:
   - Business rules: `BR-NN`
   - Non-functional requirements: `NFR-XX-NN`
   - Property-based tests: `PBT-XX-NN`
   - User stories: `US-NNN`, `US-XX-NN`
   - Questions: `Q[N]` or `Pregunta N`
   
   If found, cross-reference these in **Mandatory mitigations** and **Recommended additions** sections (e.g., "covered by NFR-[unit]-[number]", "creates PBT-[unit]-[number] obligation", "blocks US-[number]").

2. **Numbering style**: check existing design docs for whether they use `Pregunta N`, `Q N`, or `Question N`. Match the project's convention exactly.

3. **Language**: match the language used in existing design docs (Spanish, English, Portuguese, etc.). If the conversation language differs from project docs, ask the user which to use before generating.

4. **Table format**: check existing plans for table format (column separators, alignment). Match the project's convention.

5. **Cross-cut awareness**: if the decision affects other units, modules, or components in the project, explicitly mention them in **Tradeoffs accepted** or **Next steps** sections. Examples:
   - "Requires new endpoint in [related module]"
   - "Affects existing test `test_[name]` expected behavior — update needed"
   - "Cross-cut with metrics module — needs new counter exposed in Prometheus format"

6. **Audit log conventions**: if the project has audit infrastructure with specific `event_type` patterns (e.g., `module_action_outcome`), suggest the appropriate `event_type` for the decision in **Next steps**.

7. **State machine conventions**: if the project uses specific state naming patterns (e.g., `paused_*`, `recovering`, `expired`), reuse those names instead of inventing new ones.

8. **Architectural extension flags**: check for project-level extensions enabled (e.g., `PBT-Full`, `Security Baseline`, `Compliance`). If enabled, treat them as constraints — Leveson's mitigations must comply.

### How to gather context

Before invoking the panel:

- Read `CLAUDE.md` (or equivalent) for project conventions
- Skim 1-2 existing design docs to learn format
- Check user's memory files (`MEMORY.md` or equivalent) for project-specific feedback
- Note any extension flags or hard constraints documented

If the project has no established conventions, the output will be generic. That's acceptable — the methodology still applies, just without project-specific identifiers.

### What this guarantees vs what it does not

**Guaranteed with project context loaded**:
- Cross-references to project identifiers (NFRs, BRs, PBTs, USs)
- Matching numbering style and language
- Awareness of cross-cut implications
- Audit/state machine vocabulary aligned

**NOT guaranteed**:
- 100% byte-identical format match with prior docs (some natural variation in LLM output)
- Reuse of decisions made before the skill was invoked unless they're documented in context
- Discovery of unwritten conventions (if it's not in CLAUDE.md/memory/docs, the skill won't know)
