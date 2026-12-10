---
name: combinatorial-testing
description: This skill should be used when the user is "generating a combinatorial test matrix", "designing pairwise / t-way coverage", "writing Gherkin/.feature scenarios from business rules", "deciding which BRs cluster combinatorially vs as singletons (PBT/unit tests)", or "validating a cluster registry". Provides an 8-phase methodology — cluster identification, parameter design, constraint specification, criticality + cross-cuts, ACTS matrix generation, outcome derivation (plug-in), Gherkin generation, validation. Bundles NIST ACTS 3.3 jar, Python wrappers (acts_gen, lint_spec, criticality), Gherkin generator (gen_features) and worked examples. Prevents the common failure mode of single-parameter unit tests missing multi-parameter state-machine bugs.
version: 1.0.0
---

# Combinatorial Testing

You are guiding the user through the generation of combinatorial test matrices using NIST ACTS methodology + optional Gherkin (.feature) scenarios via pytest-bdd.

This skill encapsulates 50+ iterations of cluster registry design, ACTS spec generation, matrix generation, plug-in writing, and drift-lint validation refined through real production application (a production project, May–June 2026, ~1195 combinatorial tests across 10 units).

The output is **test scenarios that catch state-machine bugs invisible to single-parameter unit tests** by exhaustively (or pairwise) exploring multi-parameter interaction spaces.

## When to invoke

**Invoke proactively when**:
- User describes multiple business rules (BRs) with interacting parameters
- User asks for "combinatorial coverage", "test matrix", "ACTS", "pairwise testing"
- User mentions state machines, decision tables, multi-factor outcomes
- User has functional design with parameters that "co-vary" in outcome
- User wants Gherkin/.feature scenarios derived from rules

**Do NOT invoke for**:
- Single-parameter tests (use plain unit tests)
- Pure invariants — same input → same output (use Property-Based Testing with Hypothesis)
- Deterministic mappings 1-to-1 (use unit tests with boundary values)
- Documentation-only requirements (use stories.md or BR registry)

## Bundled tooling

This skill ships with working tooling in `tools/`:

```
~/.claude/skills/combinatorial-testing/
├── SKILL.md                    # this file
├── tools/
│   ├── acts/
│   │   ├── acts_3.3.jar        # NIST ACTS 3.3 jar (matrix generator)
│   │   ├── acts_gen.py         # CLI wrapper: spec.json → matrix.json
│   │   ├── lint_spec.py        # validates spec (criticality, source, params cap)
│   │   └── criticality.py      # mechanical critical-flag detection
│   └── features/
│       ├── gen_features.py     # generates .feature from matrix + plug-in
│       └── clusters/
│           └── _base.py        # render template helper
└── examples/
    ├── example_spec_access_control.json
    └── example_plugin_access_control.py
```

**Java required** for ACTS jar. Test: `java -version`. If missing, instruct user to install JDK (`brew install openjdk` on macOS).

**Project integration**: if the user's project already has `tools/acts/` and `tools/features/` (e.g., they copied this tooling), use those paths instead of skill-bundled ones.

## The 8 phases

### Phase 1 — Cluster identification

Decide which BRs become a **combinatorial cluster** vs **singleton** (PBT or unit test).

**Cluster criteria** — all should hold:
- 2-4 parameters that **co-vary** in outcome (one param's value changes the meaningful interpretation of another)
- At least 3 distinct outcomes possible from combining param values
- Edge cases at parameter boundaries trigger different code paths

**Singleton criteria — one or more**:
- Pure invariant (e.g., "hash function deterministic") → PBT with Hypothesis
- Single boundary check (e.g., "max 300s") → unit test with boundary values
- Deterministic 1-to-1 mapping (e.g., "country → market code") → unit test per mapping
- Pure configuration (e.g., "cookie flag Secure=true") → Conftest policy or static lint

**Rule of thumb**: if you can imagine a 4-column truth table with non-trivial outcome diversity, it's a cluster. If you'd write `def test_X():` with one assertion, it's a singleton.

**Convene `/architectural-design` panel when**:
- Cluster has >5 candidate BRs (split decision is architectural)
- Cross-cuts another unit/module (cluster_A in module C references BRs in module E)
- Critical flag is ambiguous (security boundary partial)
- Multiple panel members would honestly disagree

### Phase 2 — Parameter design

Translate co-varying state variables into ACTS parameters.

**Parameter rules**:
- `name`: snake_case, descriptive (`session_state` not `s`)
- `type`: `enum` or `boolean` (avoid `int` unless boundary-band, then enum bands like `["zero", "below_threshold", "above_threshold"]`)
- `values`: list of strings (yes, even for booleans: `["true", "false"]` — ACTS limitation)
- **CAP**: max 4 parameters per cluster (tunable design rule)
- **NO values starting with digits** — ACTS will reject `"0_no_changes"`. Use `"no_changes"` instead.

**If you have 5+ parameters**:
- Split into 2 clusters with phase-distinct concerns (e.g., `auth` + `confirmation` — see a module runbook example)
- OR collapse correlated params (e.g., `started_at` + `completed_at` → single `state` enum)

### Phase 3 — Constraint specification

ACTS constraints eliminate logically impossible combinations from the matrix.

**Syntax (CRITICAL — common errors source)**:

```
param = "value" => other_param = "value"        # implication, enums get quotes
param = true => other_param = false              # booleans UNQUOTED
param != "value" => other_param = "value"        # inequality OK
```

**NOT supported / common errors**:
- ❌ `IF param = "X" THEN other = "Y"` (no IF/THEN keywords)
- ❌ `[param] = "X"` (no brackets)
- ❌ `param = "X" => other = "Y";` (no semicolons)
- ❌ `param = "X" AND param2 = "Y" => z = "W"` works but verbose; prefer multiple constraints
- ❌ `param = "true"` (booleans NEVER quoted)
- ❌ Values with digit prefix: `param = "0_value"` → use `"zero_value"`

**Strategy**: identify combinations that should be impossible (e.g., `session_state="no_session" AND command_type="regular_message"` → outcome would already be covered by another row) and write a constraint that eliminates them, OR mark them as INVALID in your `derive_outcome` function and let the matrix include them as documentation.

### Phase 4 — Criticality + cross-cuts

The spec metadata fields drive lint_spec acceptance:

```json
{
  "name": "<module>-cluster-name",
  "_doc": "<full description: BRs covered, threat model, design rationale>",
  "strength": 3,
  "critical": true,
  "_critical_reason": "<specific threat model, financial/security boundary cited>",
  "_source": "bridges",
  "_cross_cut": ["module_a", "module_c"],
  "_br_revision": "YYYY-MM-DD",
  "parameters": [...],
  "constraints": [...]
}
```

**Strength rules**:
- `strength` = N (1..6). N-way coverage means every combination of any N parameters appears.
- Default: 2 (pairwise) — sufficient for most clusters.
- If `critical=true`: strength MUST equal `len(parameters)` (exhaustive). 4 params + critical → strength=4. lint_spec enforces.
- If 5+ params + critical: split cluster (the parameter cap).

**Critical flag — mechanical detection** (lint_spec auto-flags):
Keywords in `_doc` trigger `critical=true`-required: `money`, `payment`, `revenue`, `compliance`, `auth`, `password`, `secret`, `credential`, `launch`, `publish`, `circuit breaker`, `safety`. If you declare `critical=false` and these appear, lint_spec rejects.

**Rephrase strategy** if you want `critical=false` operational cluster despite keyword:
- "no money, auth or compliance" → "no financial flow nor security boundary"
- "launch" → "deploy" or "publish-trigger" or rewrite without keyword
- "circuit breaker" → "state-machine breaker" or set critical=true (often the right call)

**`_critical_reason`** (MANDATORY when critical=true):
- Cite specific threat model (`adversary scenario → defended by this cluster`)
- Reference specific BR + Mit if available
- Avoid generic "production-grade" — specific failure mode

**`_source`** allowed values: `bridges`, `linter_output`, `pbt_derived`, `stories_only`. (`bridges` = derived from existing BRs is most common.)

**`_cross_cut`**: array of module identifiers (e.g., `["module_c"]`). Drift-lint validates that referenced BRs exist in target unit.

**`_br_revision`**: ISO date. Drift-lint warns if >90 days old (BRs may have evolved).

### Phase 5 — Matrix generation

Run the ACTS wrapper to produce the matrix:

```bash
# From the project root (with tools/ structure or skill-bundled):
python3 ~/.claude/skills/combinatorial-testing/tools/acts/acts_gen.py \
  --spec path/to/spec.json \
  --out path/to/output/matrix.json
```

**Or if project has its own tools/**:
```bash
python3 tools/acts/acts_gen.py --spec path/to/spec.json --out path/to/output/matrix.json
```

**The wrapper**:
1. Runs `lint_spec` against the spec (rejects if criticality downgrade, invalid source, etc.)
2. Invokes NIST ACTS jar via `java -jar acts_3.3.jar`
3. Parses CSV output → JSON
4. Writes matrix file

**Typical output sizes** (for reference):
- 2 boolean params, strength=2: 4 tests
- 3 booleans, strength=3 exhaustive: 8 tests
- 4 booleans, strength=4 exhaustive: 16 tests
- Mix of enums + constraints: 8–60 tests typical, sometimes 100+

**If lint_spec rejects**: read the error message. Common fixes:
- `criticality`: rephrase _doc or flip critical
- `invalid_source`: use `bridges`
- `too_many_params`: split cluster
- `critical_downgrade`: raise strength to num_params

### Phase 6 — Outcome derivation (the plug-in)

The matrix gives you rows; you need to compute the **expected outcome** for each row. This is the **derive_outcome(row) function** — pure logic, no I/O, deterministic.

**Plug-in structure** (file `<unit>_<cluster_name>.py`):

```python
"""Plug-in: <unit> <cluster_name> (BR-NN[, BR-MM]).

Outcome semantics (priority-ordered):
    <doc your logic here so future maintainers understand>
"""
from __future__ import annotations
from tools.features.clusters._base import render_feature_template

UNIT = "<module>"
MATRIX_FILENAME = "<cluster_name>.json"
FEATURE_FILENAME = "<module>_<cluster_name>.feature"
FEATURE_SHORT_TITLE = "<Module> - <Title> (BR-NN)"
LINKED_US = ["US-NNN"]
EXTRA_HEADER_NOTES = [
    "<context note 1>",
    "<context note 2>",
]

_GHERKIN_BODY = """@<module> @<cluster_tag> [@critical] @BR-NN
Feature: <Module> - <Title>
  As a <Role>, I want <goal>, so that <benefit>.

  Background:
    Given <preconditions>

  Scenario Outline: <Cluster> row <row> — param1=<param1>, param2=<param2>
    Given param1 (BR-NN) = "<param1>"
    And param2 (BR-MM) = "<param2>"
    When the <unit> evaluates <action>
    Then expected outcome = "<expected_outcome>"

    Examples:"""


def derive_outcome(row: dict) -> str:
    # PRIORITY-ORDERED branches: most-specific to most-general
    # Return string outcomes (lowercase_snake_case is the convention)
    
    # Hard-block conditions first
    if row["security_param"] == "false":
        return "rejected_security_violation"
    
    # Specific cases next
    if row["edge_case"] == "true":
        return "edge_case_handled"
    
    # Happy path last
    return "default_success"


def render_feature(matrix: dict, examples_table: str) -> str:
    return render_feature_template(
        feature_short_title=FEATURE_SHORT_TITLE,
        unit=UNIT,
        matrix_filename=MATRIX_FILENAME,
        linked_us=LINKED_US,
        extra_header_notes=EXTRA_HEADER_NOTES,
        matrix=matrix,
        gherkin_body=_GHERKIN_BODY,
        examples_table=examples_table,
    )
```

**Derive_outcome design rules**:
- **Priority order matters**: hard-block conditions FIRST, then specific cases, then happy path
- **Return strings**, lowercase_snake_case (e.g., `"silent_no_response"`, `"prompt_blocked"`, `"already_processed_idempotent"`)
- **INVALID_* prefix** for combinations that shouldn't reach this function (negative clusters): `"INVALID_happy_path_use_positive_cluster"`
- **Document semantics** in the module docstring — future maintainers will thank you

**See `examples/example_plugin_access_control.py`** for a reference implementation.

### Phase 7 — Gherkin .feature generation

Run the features generator:

```bash
python3 ~/.claude/skills/combinatorial-testing/tools/features/gen_features.py \
  --plugin <unit>_<cluster_name>
```

**Or with project tools/**:
```bash
python3 tools/features/gen_features.py --plugin <unit>_<cluster_name>
```

**What it does**:
1. Imports your plug-in module (must be on Python path, under `tools/features/clusters/`)
2. Loads the matrix from `<unit>/combinatorial/output/<cluster_name>.json`
3. For each row, calls `derive_outcome(row)`
4. Renders `<unit>/features/<unit>_<cluster_name>.feature` using your `_GHERKIN_BODY` template

**Output** is pytest-bdd compatible. The `Examples:` table has one row per matrix row, with the computed `expected_outcome`.

**Tags convention**:
- `@<module>` (unit tag)
- `@<cluster_name>` (cluster tag)
- `@critical` (if critical=true)
- `@BR-NN` for each covered BR
- `@negative` for negative complement clusters

### Phase 8 — Validation

Verify the artifacts are coherent.

**Self-validation checks**:
- Matrix JSON has expected number of rows (compare to ACTS strength math)
- Every row in .feature `Examples:` has a non-`UNCATEGORIZED` outcome (else your `derive_outcome` has a gap)
- Every BR cited in plug-in `_GHERKIN_BODY` and `derive_outcome` exists in the source business-rules.md

**If the project uses drift-lint** (e.g. `tools/docs/drift_lint.py`):
```bash
python3 tools/docs/drift_lint.py --strict
```
Verifies: BR references valid, US references valid, cluster outputs aligned with specs, expected BR counts match.

**Common drift-lint errors**:
- `dead_br_ref`: BR cited but not defined in origin file → add BR or fix reference
- `dead_us_ref`: US-NNN cited but not in stories.md → add US or fix LINKED_US
- `br_count_mismatch`: EXPECTED_BR_COUNTS out of sync → bump
- `feature_orphan`: .feature lacks US-NNN in first 10 lines → add LINKED_US (real US, US_ID_RE pattern `\bUS-\d{3,4}\b`)

## ACTS spec JSON full template

```json
{
  "name": "<module>-<cluster-name>",
  "_doc": "<one paragraph: BRs covered, business context, threat model if critical, key params rationale. Be specific.>",
  "strength": 3,
  "critical": false,
  "_critical_reason": "<if critical=true: specific threat model. If critical=false: 'Operational — <why no security/financial boundary>.'>",
  "_source": "bridges",
  "_cross_cut": [],
  "_br_revision": "r1",
  "parameters": [
    {"name": "param1", "type": "enum", "values": ["value_a", "value_b", "value_c"]},
    {"name": "param2", "type": "boolean", "values": ["true", "false"]},
    {"name": "param3", "type": "enum", "values": ["state_x", "state_y"]}
  ],
  "constraints": [
    "param1 = \"value_a\" => param2 = true",
    "param2 = false => param3 != \"state_x\""
  ]
}
```

## Common pitfalls knowledge base

Errors that have been encountered repeatedly. Read this BEFORE you write specs.

### lint_spec rejections

| Error | Cause | Fix |
|---|---|---|
| `invalid_source` | `_source` is invented (e.g., "panel-XYZ") | Use one of: `bridges`, `linter_output`, `pbt_derived`, `stories_only` |
| `criticality` mechanical match | `_doc` contains "money"/"compliance"/"launch"/etc. but `critical=false` | Either rephrase `_doc` to remove keyword, or set `critical=true` with `_critical_reason` |
| `too_many_params` | > 4 parameters | Split cluster into 2 with distinct phases (e.g., auth + confirmation) |
| `critical_downgrade` | `critical=true` but `strength < num_params` | Raise `strength` to equal `len(parameters)` |

### ACTS jar errors

| Error | Cause | Fix |
|---|---|---|
| `Errors encountered when parsing constraint` | Wrong syntax (IF/THEN/brackets/semicolons) | Use `param = "value" => other = "value"` syntax |
| `Errors encountered when parsing constraint` for boolean | Boolean value quoted | Remove quotes: `bool_param = true` not `bool_param = "true"` |
| `Errors encountered when parsing constraint` for enum | Value starts with digit | Rename: `"0_no_changes"` → `"no_changes"` |
| `Cannot find Java` | JDK not installed | `brew install openjdk` (macOS) or equivalent |

### Plug-in generation errors

| Error | Cause | Fix |
|---|---|---|
| `No such file or directory: 'output/cluster.json'` | Output file has `.output.json` suffix | Rename to `<cluster>.json` (gen_features expects bare name) |
| `UNCATEGORIZED` outcomes in features | `derive_outcome` has logic gaps | Review priority order; ensure every reachable row returns a defined outcome |

### drift-lint errors

| Error | Cause | Fix |
|---|---|---|
| `dead_br_ref` BR-NN | BR cited but not in business-rules.md | Either add BR or fix reference number |
| `dead_us_ref` US-NNN | US cited but not in stories.md | Add US-NNN story OR fix LINKED_US in plug-in |
| `feature_orphan` | .feature has no US-NNN ref in first 10 lines | Update plug-in `LINKED_US = ["US-NNN"]` to real US (digits-only format) |

## Integration with `/architectural-design` panel

When cluster identification is non-trivial (Phase 1 has ambiguity), pause and convene the panel.

**Panel input format for cluster framing** — adapt the 4-question template:

```
Q1: Cluster identification — do these BRs cluster together, or split into N clusters / singletons?
Q2: Critical flag — does this cluster touch security/financial/compliance boundary?
Q3: Cross-cuts — does this cluster's outcome depend on or affect other units?
Q4: Negative complement needed — should we also generate an INVALID-marked cluster for exhaustive fail paths?
```

The panel's Leveson role often surfaces failure modes the other architects missed (e.g., "what happens if archiver crashes mid-batch"). Capture these as **Mitigations** with companion PBTs or additional constraint scenarios.

## Anti-patterns to actively avoid

1. **Over-clustering**: putting every BR into a cluster. Some BRs are properly singletons (PBT invariants, deterministic mappings, configurations). Don't generate matrices for those.

2. **Under-clustering**: putting clearly-co-varying BRs into separate singletons. If 3 BRs share parameters and produce distinct outcomes combinatorially, they belong together.

3. **Strength inflation**: setting `strength=6` "to be thorough" when pairwise (`strength=2`) catches 95%+ of bugs at 1/10 the test count.

4. **Generic `_critical_reason`**: "production-grade", "important", "key feature". The reason must cite a specific failure mode + threat model.

5. **Outcomes as enums instead of descriptive strings**: returning `"OK"` instead of `"allowed_after_authentication"`. The outcome IS the documentation of what happened.

6. **Negative-cluster overuse**: every cluster doesn't need a negative complement. Reserve negative clusters for security boundaries where exhaustive fail-path coverage matters (auth, runbook confirmation, etc.).

7. **Skipping the panel for hard cases**: if 5+ BRs cluster together or the critical flag is ambiguous, convene `/architectural-design`. Cluster registry decisions are architectural — they're hard to undo once tests are written.

## Output structure

The skill produces these artifacts, typically in a project's docs/ tree:

```
<docs_root>/inception/user-stories/<module>/
├── cluster-registry.md            # narrative: which BRs → clusters/singletons + rationale
├── combinatorial/
│   ├── <cluster_name>.json        # spec
│   └── output/
│       └── <cluster_name>.json    # generated matrix
└── features/
    └── <module>_<cluster_name>.feature  # generated pytest-bdd scenarios
```

Plus per-cluster plug-in:
```
<code_root>/tools/features/clusters/<module>_<cluster_name>.py
```

## Worked example — minimal flow

User says: "I have 3 BRs about user authentication: allowlist (silent rejection), session state (active/expired/locked/no_session), and command type (login/regular). Generate combinatorial coverage."

1. **Phase 1**: Cluster, not singleton — 3 params co-vary in outcome (silent vs prompt vs allowed).
2. **Phase 2**: params = `user_in_allowlist`(bool), `session_state`(enum 4), `command_type`(enum 2). All 3 ≤ cap.
3. **Phase 3**: Constraints? Logically `user_in_allowlist=false` should ALWAYS produce silent rejection regardless of others — so no constraint needed (let matrix include those combos; `derive_outcome` handles priority).
4. **Phase 4**: critical=true (security boundary, "auth" keyword). strength=3 (exhaustive, = num_params).
5. **Phase 5**: Run `acts_gen.py` → matrix with 16 rows (2×4×2).
6. **Phase 6**: `derive_outcome` with priority: `not_in_allowlist → silent`, `session=locked → prompt_blocked`, `command=login → allowed (bootstrap)`, `session=active → allowed`, etc.
7. **Phase 7**: Run `gen_features.py` → `.feature` with 16 scenarios.
8. **Phase 8**: drift_lint (if available) or self-verify.

**Files produced** match `examples/example_spec_access_control.json` and `examples/example_plugin_access_control.py` shipped with this skill.

## Final note

This methodology is intelligence-amplification, not bureaucratic ritual. The 8 phases are guidelines that prevent specific bugs (covered in the pitfalls knowledge base). If you find yourself going through them mechanically without thought, you're probably over-clustering — step back to Phase 1 and reconsider whether singletons would serve better.

The hardest phase is Phase 1 (cluster identification). The rest is execution.
