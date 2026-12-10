#!/usr/bin/env python3
"""criticality.py: detect critical clusters by keyword scan + override rules.

Mechanical detection is a floor: an architect may ELEVATE
(mark critical=true when keywords do not match) but NEVER DOWNGRADE
(cannot set critical=false if mechanical detection says true).

Required field in every spec: `_critical_reason` (non-empty string),
even when critical=false; it documents WHY it is or is not critical, for traceability.

Programmatic usage:
    from tools.acts.criticality import evaluate, assert_valid, CriticalityViolationError
    spec = json.loads(Path("spec.json").read_text())
    verdict = evaluate(spec)   # returns CriticalityVerdict
    assert_valid(spec)         # raise CriticalityViolationError if violated

CLI usage:
    python3 tools/acts/criticality.py path/to/spec.json [more.json ...]
    python3 tools/acts/criticality.py --quiet docs/user-stories/<module>/combinatorial/*.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

# ============================================================
# Keyword categories
# ============================================================
# Each cluster is matched against (spec.name + spec._doc), case-insensitive.
# If ANY keyword matches -> mechanical_critical = True.
# The function is a **floor**: an architect may ELEVATE (declare critical=true
# without a keyword) but can never downgrade (no critical=false with a keyword match).

KEYWORDS: dict[str, list[str]] = {
    "money": [
        "escalate", "budget", "payment", "revenue", "refund", "charge",
        "billing", "ad spend", "ad_spend", "cost runaway", "money",
        "purchase", "checkout",
    ],
    "auth": [
        "jwt", "session", "secret", "password", "token", "oauth",
        "credential", "authn", "authz", "bookmarklet",
    ],
    "compliance": [
        "compliance", "gdpr", "eu disclosure", "ai_disclosure", "ccpa",
        "hipaa", "regulation", "policy violation", "security baseline",
        "compliance guard",
    ],
    "publishing": [
        "launch", "kill funnel", "kill_funnel", "publish prod",
        "deploy_prod", "go live", "publishing",
    ],
    "safety": [
        "burnout", "runaway", "overload", "exhaustion", "crash",
        "circuit breaker", "kill switch", "global pause",
    ],
}


def _matches(haystack: str, keyword: str) -> bool:
    """Match keyword in haystack, case-insensitive.

    Multi-word or snake_case -> substring match.
    Single word -> word boundary (avoids matching 'cost' inside 'costoso').
    """
    haystack_lower = haystack.lower()
    keyword_lower = keyword.lower()
    if " " in keyword_lower or "_" in keyword_lower:
        return keyword_lower in haystack_lower
    return bool(re.search(rf"\b{re.escape(keyword_lower)}\b", haystack_lower))


# ============================================================
# Result type
# ============================================================
@dataclass(frozen=True)
class CriticalityVerdict:
    """Result of evaluating an ACTS spec."""
    mechanical_critical: bool
    declared_critical: bool
    matched: tuple[tuple[str, str], ...]  # ((category, keyword), ...)
    is_override_elevation: bool   # declared=True but mechanical=False (OK)
    is_violation: bool             # mechanical=True but declared=False (BLOCKING)
    violation_reason: str | None
    critical_reason: str
    critical_reason_missing: bool

    @property
    def status(self) -> str:
        """Human-readable label of the spec status."""
        if self.is_violation:
            return "VIOLATION"
        if self.critical_reason_missing:
            return "MISSING_REASON"
        if self.is_override_elevation:
            return "ELEVATED_BY_ARCHITECT"
        if self.declared_critical:
            return "CRITICAL_MECHANICAL"
        return "NOT_CRITICAL"

    @property
    def matched_categories(self) -> tuple[str, ...]:
        return tuple(sorted({cat for cat, _ in self.matched}))

    @property
    def matched_keywords(self) -> tuple[str, ...]:
        return tuple(sorted({kw for _, kw in self.matched}))


class CriticalityViolationError(ValueError):
    """The spec violates the criticality policy: downgrade or missing reason."""


# ============================================================
# Public API
# ============================================================
def detect_mechanical_critical(spec: dict) -> list[tuple[str, str]]:
    """Return the list of (category, keyword) matched in name + _doc.

    Empty means: NO mechanical criticality was detected.
    """
    haystack = " ".join([str(spec.get("name", "")), str(spec.get("_doc", ""))])
    matches: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for category, keywords in KEYWORDS.items():
        for kw in keywords:
            if _matches(haystack, kw):
                pair = (category, kw)
                if pair not in seen:
                    matches.append(pair)
                    seen.add(pair)
    return matches


def evaluate(spec: dict) -> CriticalityVerdict:
    """Evaluate a full spec against the criticality rules and return a structured verdict."""
    matches = detect_mechanical_critical(spec)
    mechanical = bool(matches)
    declared = bool(spec.get("critical", False))
    reason = str(spec.get("_critical_reason", "")).strip()
    reason_missing = not bool(reason)

    is_violation = mechanical and not declared
    violation_reason: str | None = None
    if is_violation:
        cats = ", ".join(sorted({c for c, _ in matches}))
        kws = ", ".join(sorted({k for _, k in matches}))
        violation_reason = (
            f"Mechanical critical detection matched categories=[{cats}] "
            f"keywords=[{kws}]. Spec declares critical=false: downgrade "
            f"is FORBIDDEN. Fix: either (a) set "
            f"critical=true + update _critical_reason, or (b) remove "
            f"the keywords from _doc/name if the match is accidental."
        )

    return CriticalityVerdict(
        mechanical_critical=mechanical,
        declared_critical=declared,
        matched=tuple(matches),
        is_override_elevation=(declared and not mechanical),
        is_violation=is_violation,
        violation_reason=violation_reason,
        critical_reason=reason,
        critical_reason_missing=reason_missing,
    )


def assert_valid(spec: dict, spec_name: str | None = None) -> None:
    """Raise CriticalityViolationError if the spec violates the criticality rules. Silent if it passes."""
    verdict = evaluate(spec)
    name = spec_name or spec.get("name", "<unnamed>")
    if verdict.is_violation:
        raise CriticalityViolationError(f"[{name}] {verdict.violation_reason}")
    if verdict.critical_reason_missing:
        raise CriticalityViolationError(
            f"[{name}] _critical_reason is required (non-empty string), "
            f"even when critical=false. Document WHY the cluster is or is not "
            f"critical, for traceability."
        )


# ============================================================
# CLI
# ============================================================
def main_cli(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Validate criticality of ACTS specs.",
    )
    ap.add_argument("specs", nargs="+", type=Path, help="Spec JSON files to validate.")
    ap.add_argument("--quiet", action="store_true",
                    help="Only print failures (silence OK).")
    ap.add_argument("--verbose", action="store_true",
                    help="Print matched keywords + categories.")
    args = ap.parse_args(argv)

    failed = 0
    for spec_path in args.specs:
        try:
            spec = json.loads(spec_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            print(f"✗ {spec_path}: error reading JSON: {exc}", file=sys.stderr)
            failed += 1
            continue

        try:
            assert_valid(spec, str(spec_path))
            if not args.quiet:
                verdict = evaluate(spec)
                line = f"✓ {spec_path.name}: {verdict.status}"
                if args.verbose and verdict.matched:
                    line += f"  matched={list(verdict.matched_categories)}"
                print(line)
        except CriticalityViolationError as exc:
            print(f"✗ {exc}", file=sys.stderr)
            failed += 1

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main_cli())
