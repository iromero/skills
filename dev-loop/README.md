# dev-loop

> Cross-project Claude skill that replicates the core of OpenSymphony's autonomous TDD/BDD execution loop (bounded per-task context, test-first generation, explicit evidence report) for **single-ticket** flows.

## Status

**MVP built.** Single-ticket flow is operational. Multi-ticket concurrency + LocalStack integration + memory capsule generation are deferred (see SKILL.md "What this skill does NOT do").

What exists:
- `SKILL.md` — methodology contract + 9-phase flow (read spec → preconditions → branch → test-first → implement → validate → evidence report → commit/push/PR → surface deferred ACs)
- `tools/tui.py` — stdlib TUI for monitoring Linear + workspace + worker state in real time. Joins 3 sources OpenSymphony's native TUI conflates
- `research/study-notes.md` — full 8-phase OpenSymphony model + capability matrix + failure mode catalog (10 sub-sections)

## Quick reference

```bash
# Run TUI in a separate terminal (no LLM, no deps beyond Python stdlib)
LINEAR_API_KEY=lin_api_... python3 ~/.claude/skills/dev-loop/tools/tui.py \
    --project-id abc123def456 --refresh-seconds 5

# Invoke skill in Claude Code (next session — skill picked up by registry)
/dev-loop docs/tasks/<NNN>-<task-name>.md
```

## Roadmap

Next iterations per `research/study-notes.md` §5:
1. ✅ Research phase (study notes + LocalStack coverage)
2. ✅ TUI MVP (this commit)
3. ✅ SKILL.md MVP (this commit)
4. NEXT: apply skill to a real ticket to refine the methodology 
5. NEXT: LocalStack-backed Phase 6 (integration tests in worker)
6. LATER: memory capsule generation
7. LATER: multi-ticket DAG-aware scheduling

## Name

`dev-loop` — chosen over `tdd-execute`, `autonomous-execution` for breadth without overclaiming autonomy. Rename = `mv ~/.claude/skills/dev-loop ~/.claude/skills/<new-name>`.
