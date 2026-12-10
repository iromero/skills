#!/usr/bin/env python3
"""lint_spec.py: linter for ACTS specs + matrices, default-on in acts_gen.

Checks:

PRE-ACTS (on the spec JSON):
  - structural: name, params (1..4, the cluster parameter cap), strength (1..6), valid types
  - strength MUST NOT exceed num_params; prevents the ACTS
    auto-cap bug that silently corrupts the audit trail. Failure mode origin:
    Some specs declared strength=6 while num_params=3
    or 4; ACTS auto-capped silently, making spec claims irreconcilable with matrix.
  - critical=true -> strength == max-t (no downgrade)
  - _critical_reason non-empty (delegated to criticality.py, always required)
  - valid _source (`bridges` | `stories_only` | `linter_output` | `pbt_derived`)
  - heuristic: if 2+ params have "absence-marker" values (none/n_a/no_X/off),
    warn if they do not appear together in any constraint (a possible coverage gap)

POST-ACTS (on the produced matrix JSON):
  - row cap respected (256 default); critical+oversize = blocking error
  - NON-critical oversize without justification = error

Programmatic usage:
    from tools.acts.lint_spec import lint_spec, lint_matrix, assert_clean, LintError

CLI usage:
    python3 tools/acts/lint_spec.py spec1.json spec2.json
    python3 tools/acts/lint_spec.py --spec spec1.json
    python3 tools/acts/lint_spec.py --matrix output/dedup.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

# Allows running directly as a script (e.g., from a pre-commit hook).
if __name__ == "__main__" and __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.acts import criticality  # noqa: E402  (after sys.path patch)

VALID_TYPES = {"enum", "boolean", "int"}
VALID_SOURCES = {"bridges", "stories_only", "linter_output", "pbt_derived"}
MAX_PARAMS_PER_CLUSTER = 4  # cluster parameter cap
ABSENCE_PATTERN = re.compile(r"^(none|n_a|n\.a\.|no_\w+|off|empty|null|disabled)$", re.I)


# ============================================================
# Findings
# ============================================================
@dataclass(frozen=True)
class LintFinding:
    severity: str  # "error" | "warning"
    code: str
    message: str

    def __str__(self) -> str:
        sym = "✗" if self.severity == "error" else "⚠"
        return f"{sym} [{self.code}] {self.message}"


class LintError(ValueError):
    """Lint found 1+ blocking errors in the spec or matrix."""


class StrengthRuleViolation(LintError):
    """strength > num_params: ACTS auto-cap bug pattern.

    Raised when a spec declares strength > num_params. ACTS would silently
    auto-cap strength to num_params, corrupting the audit trail: the spec
    claims strength=X but the generated matrix used a lower value.

    Failure mode origin: some specs declared
    strength=6 while num_params=3 or 4. ACTS auto-cap hid the discrepancy.
    Enforced here to prevent recurrence.
    """


# ============================================================
# Pre-ACTS: validators
# ============================================================


def validate_strength_within_num_params(spec: dict) -> LintFinding | None:
    """strength MUST NOT exceed num_params.

    ACTS auto-caps strength to num_params silently — the generated matrix uses
    num_params combinations, but the spec audit trail shows the declared (higher)
    strength. Some specs hit this bug.

    Returns an error LintFinding if strength > num_params, else None.
    """
    strength = spec.get("strength", 2)
    params = spec.get("parameters", [])
    if not isinstance(strength, int) or not isinstance(params, list):
        return None  # structural errors handled in lint_spec
    num_params = len(params)
    if strength > num_params:
        return LintFinding(
            "error", "strength_exceeds_num_params",
            f"strength={strength} > num_params={num_params}: ACTS auto-cap would corrupt "
            f"the audit trail (spec claims strength={strength}, matrix uses {num_params}). "
            f"Reduce strength to \u2264{num_params} or add more parameters. "
            f"Failure mode: specs declared strength greater than num_params."
        )
    return None


# ============================================================
# Pre-ACTS: lint_spec
# ============================================================
def lint_spec(spec: dict) -> list[LintFinding]:
    """Valida spec JSON antes de invocar ACTS. Devuelve list de findings."""
    findings: list[LintFinding] = []

    # ---- name ----
    name = spec.get("name", "")
    if not name or not isinstance(name, str):
        findings.append(LintFinding("error", "missing_name",
                                    "spec.name is required (non-empty string)."))

    # ---- parameters ----
    params = spec.get("parameters", [])
    if not isinstance(params, list) or not params:
        findings.append(LintFinding("error", "no_params",
                                    "spec.parameters must be a non-empty list."))
        return findings  # cannot continue without params

    num_params = len(params)
    if num_params > MAX_PARAMS_PER_CLUSTER:
        findings.append(LintFinding("error", "too_many_params",
                                    f"params count {num_params} > cap {MAX_PARAMS_PER_CLUSTER}. "
                                    f"Split the cluster into sub-clusters."))

    param_names: list[str] = []
    for i, p in enumerate(params):
        if not isinstance(p, dict):
            findings.append(LintFinding("error", "param_not_dict",
                                        f"params[{i}] must be a dict."))
            continue
        pname = p.get("name", "")
        if not pname:
            findings.append(LintFinding("error", "param_no_name",
                                        f"params[{i}].name is required."))
        else:
            param_names.append(pname)
        ptype = p.get("type", "enum")
        if ptype not in VALID_TYPES:
            findings.append(LintFinding("error", "param_bad_type",
                                        f"params[{i}].type='{ptype}' is invalid. "
                                        f"Use one of {sorted(VALID_TYPES)}."))
        values = p.get("values", [])
        if not isinstance(values, list) or not values:
            findings.append(LintFinding("error", "param_no_values",
                                        f"params[{i}].values must be a non-empty list."))
        elif len(values) != len(set(str(v) for v in values)):
            findings.append(LintFinding("warning", "param_dup_values",
                                        f"params[{i}].values has duplicates; "
                                        f"ACTS may treat them as a single value."))

    # Unique param names
    if len(param_names) != len(set(param_names)):
        findings.append(LintFinding("error", "param_dup_names",
                                    f"Duplicate parameter names: {param_names}"))

    # ---- strength ----
    # strength MUST NOT exceed num_params.
    strength = spec.get("strength", 2)
    if not isinstance(strength, int) or strength < 1 or strength > 6:
        findings.append(LintFinding("error", "bad_strength",
                                    f"strength={strength!r} is invalid. Must be an int in 1..6."))
    else:
        finding = validate_strength_within_num_params(spec)
        if finding:
            findings.append(finding)

    # ---- critical + strength interaction (no downgrade) ----
    critical = bool(spec.get("critical", False))
    if critical and isinstance(strength, int) and strength < num_params:
        findings.append(LintFinding(
            "error", "critical_downgrade",
            f"critical=true requires strength = max-t ({num_params}), got {strength}. "
            f"Critical clusters allow no downgrade. Options: (a) raise strength to {num_params}, "
            f"(b) declare critical=false with a justification in _critical_reason, "
            f"(c) split the cluster into smaller sub-clusters."
        ))

    # ---- _critical_reason + criticality detection (delegated) ----
    try:
        criticality.assert_valid(spec)
    except criticality.CriticalityViolationError as exc:
        findings.append(LintFinding("error", "criticality", str(exc)))

    # ---- _br_revision (optional; date YYYY-MM-DD or revision label r1, r2, ...) ----
    br_revision = spec.get("_br_revision")
    if br_revision is not None:
        if not isinstance(br_revision, str):
            findings.append(LintFinding(
                "error", "invalid_br_revision",
                f"_br_revision={br_revision!r} must be a string: a date (YYYY-MM-DD) or a revision label (r1, r2, ...)."
            ))
        elif not re.match(r"^(\d{4}-\d{2}-\d{2}|r\d+)$", br_revision):
            findings.append(LintFinding(
                "error", "invalid_br_revision",
                f"_br_revision={br_revision!r} must be a date (YYYY-MM-DD) or a revision label (r1, r2, ...)."
            ))

    # ---- _source ----
    source = spec.get("_source")
    if source is None:
        findings.append(LintFinding(
            "warning", "missing_source",
            f"_source is recommended. Use one of {sorted(VALID_SOURCES)}. "
            f"Default: 'bridges' if the canonical business rules exist."
        ))
    elif source not in VALID_SOURCES:
        findings.append(LintFinding(
            "error", "invalid_source",
            f"_source={source!r} is invalid. Must be one of {sorted(VALID_SOURCES)}."
        ))

    # ---- Heuristic: absence-markers without a constraint (possible coverage gap) ----
    findings.extend(_check_absence_markers(spec))

    return findings


def _check_absence_markers(spec: dict) -> list[LintFinding]:
    """Heuristic: detect values that LOOK like 'absence markers'
    (none/n_a/no_X/off) in 2+ params, and warn if those params do not appear
    together in any constraint. Reduces false negatives from coverage gaps
    (e.g. match_type=exact + status=none)."""
    findings: list[LintFinding] = []

    absence_values: dict[str, list[str]] = {}
    for p in spec.get("parameters", []):
        if not isinstance(p, dict):
            continue
        absent = [str(v) for v in p.get("values", []) if ABSENCE_PATTERN.match(str(v))]
        if absent:
            absence_values[p.get("name", "")] = absent

    if len(absence_values) < 2:
        return findings

    constraints = spec.get("constraints", [])
    if not isinstance(constraints, list):
        return findings
    constraint_text = " ".join(str(c) for c in constraints).lower()

    names = sorted(k for k in absence_values.keys() if k)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            if a.lower() not in constraint_text or b.lower() not in constraint_text:
                findings.append(LintFinding(
                    "warning", "absence_marker_unconstrained",
                    f"Params '{a}' (absence vals: {absence_values[a]}) and '{b}' "
                    f"(absence vals: {absence_values[b]}) do not appear together in "
                    f"any constraint. Is an implication like "
                    f"'{a} = \"<absent>\" => {b} = \"<absent>\"' missing? "
                    f"Possible coverage gap."
                ))
    return findings


# ============================================================
# Post-ACTS: lint_matrix
# ============================================================
def lint_matrix(matrix: dict) -> list[LintFinding]:
    """Validate the matrix JSON produced by acts_gen after running ACTS."""
    findings: list[LintFinding] = []

    num_tests = matrix.get("num_tests")
    cap = matrix.get("max_rows_cap", 256)
    critical = bool(matrix.get("critical", False))
    oversize_justification = matrix.get("oversize_justification")

    if not isinstance(num_tests, int):
        findings.append(LintFinding("error", "matrix_no_count",
                                    "matrix.num_tests is missing."))
        return findings

    if num_tests > cap:
        if critical:
            findings.append(LintFinding(
                "error", "critical_oversize",
                f"Critical cluster with {num_tests} rows > cap {cap}. "
                f"Split it (no oversize or downgrade allowed for critical clusters)."
            ))
        elif not oversize_justification:
            findings.append(LintFinding(
                "error", "oversize_no_justification",
                f"{num_tests} rows > cap {cap} without oversize_justification."
            ))

    # Sanity: tests not empty
    tests = matrix.get("tests", [])
    if not tests:
        findings.append(LintFinding("warning", "empty_matrix",
                                    "matrix.tests is empty: ACTS generated no rows."))

    return findings


# ============================================================
# Public assert helpers
# ============================================================
def assert_clean(payload: dict, *, post_acts: bool = False, name_hint: str | None = None) -> None:
    """Raise LintError if there is 1+ 'error' finding. Warnings do NOT block."""
    fn = lint_matrix if post_acts else lint_spec
    findings = fn(payload)
    errors = [f for f in findings if f.severity == "error"]
    if errors:
        prefix = f"[{name_hint or payload.get('name', '<unknown>')}] "
        msg = "lint_spec rejected: " + "; ".join(f.code for f in errors) + ".\n"
        msg += "\n".join(prefix + str(f) for f in errors)
        raise LintError(msg)


# ============================================================
# CLI
# ============================================================
def main_cli(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Lint ACTS specs and/or matrices.")
    ap.add_argument("files", nargs="*", type=Path,
                    help="Spec JSON files (pre-ACTS, default) or matrix JSON files (with --matrix).")
    ap.add_argument("--spec", dest="spec_flags", metavar="SPEC", action="append",
                    type=Path, default=[],
                    help="Spec JSON to lint (alternative to a positional argument).")
    ap.add_argument("--matrix", action="store_true",
                    help="Treat the files as output matrices (post-ACTS) instead of specs.")
    ap.add_argument("--quiet", action="store_true",
                    help="Only print errors and warnings (silence OK).")
    ap.add_argument("--strict", action="store_true",
                    help="Treat warnings as errors (exit 1 if there is any finding).")
    args = ap.parse_args(argv)

    all_files = list(args.files) + list(args.spec_flags)
    if not all_files:
        ap.error("At least one file is required (positional or --spec).")

    failed = 0
    for path in all_files:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            print(f"✗ {path}: error reading JSON: {exc}", file=sys.stderr)
            failed += 1
            continue

        fn = lint_matrix if args.matrix else lint_spec
        findings = fn(payload)
        errors = [f for f in findings if f.severity == "error"]
        warnings = [f for f in findings if f.severity == "warning"]

        if errors or (args.strict and warnings):
            failed += 1
            print(f"✗ {path.name}:", file=sys.stderr)
            for f in errors + warnings:
                print(f"  {f}", file=sys.stderr)
        elif warnings:
            print(f"⚠ {path.name}: {len(warnings)} warning(s)")
            for f in warnings:
                print(f"  {f}")
        elif not args.quiet:
            print(f"✓ {path.name}: OK")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main_cli())
