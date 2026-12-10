#!/usr/bin/env python3
"""CLI wrapper around NIST ACTS to generate combinatorial testing matrices.

Takes a spec JSON (parameters, values, types, constraints, strength), builds
the ACTS-format input file, invokes the JAR via `java -jar`, parses the
resulting CSV matrix and returns it as JSON. The exact ACTS matrix is then
used to derive test scenarios (Gherkin).

Usage:
    python3 acts_gen.py --spec spec.json [--out matrix.json]
    python3 acts_gen.py --spec spec.json --csv          # print raw ACTS CSV
    cat spec.json | python3 acts_gen.py --spec -        # spec from stdin

Spec JSON format:
    {
      "name": "api-dedup",
      "strength": 2,                 # t-way interaction degree (1..6). Default 2.
      "algorithm": "ipog",           # optional: ipog|ipog_d|ipof|ipof2|basechoice
      "parameters": [
        {"name": "match_type", "type": "enum", "values": ["exact", "fuzzy", "none"]},
        {"name": "user_active", "type": "boolean", "values": ["true", "false"]},
        {"name": "ads_count", "type": "int", "values": ["0", "99", "100", "5000"]}
      ],
      "constraints": [               # expressions in ACTS syntax (enums quoted)
        "match_type = \"none\" => user_active = true"
      ]
    }

ACTS syntax notes:
- In [Parameter], values are NOT quoted.
- In [Constraint], enum values ARE double-quoted; int/boolean are NOT.
  That is why constraints are passed in ACTS syntax as-is, exactly as the JAR consumes them.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

# Allows `python tools/acts/acts_gen.py` (script) and `python -m tools.acts.acts_gen` (module).
# When run as a script, the skill root is added so `from tools.acts import ...` resolves.
if __name__ == "__main__" and __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

VALID_TYPES = {"enum", "boolean", "int"}
DEFAULT_JAR = Path(__file__).resolve().parent / "acts_3.3.jar"


def build_acts_input(spec: dict) -> str:
    """Convert a spec JSON to the text format ACTS consumes."""
    name = spec.get("name", "combinatorial")
    params = spec["parameters"]
    if not params:
        raise ValueError("The spec has no 'parameters'.")

    lines = ["[System]", f"Name: {name}", "", "[Parameter]"]
    for p in params:
        ptype = p.get("type", "enum")
        if ptype not in VALID_TYPES:
            raise ValueError(f"Unsupported type '{ptype}' in parameter '{p['name']}'. "
                             f"Use one of: {sorted(VALID_TYPES)}")
        values = p["values"]
        if not values:
            raise ValueError(f"Parameter '{p['name']}' has no values.")
        lines.append(f"{p['name']} ({ptype}): {','.join(str(v) for v in values)}")

    lines += ["", "[Relation]", ""]

    lines.append("[Constraint]")
    for c in spec.get("constraints", []):
        lines.append(c)

    lines += ["", "[Test Set]", ""]
    return "\n".join(lines) + "\n"


def parse_acts_csv(csv_text: str) -> tuple[list[str], list[dict]]:
    """Parse the ACTS CSV output. Skips comment lines (#)."""
    data_lines = [ln for ln in csv_text.splitlines() if ln and not ln.startswith("#")]
    if not data_lines:
        return [], []
    reader = csv.reader(io.StringIO("\n".join(data_lines)))
    rows = list(reader)
    header = rows[0]
    tests = [dict(zip(header, row)) for row in rows[1:]]
    return header, tests


def run_acts(
    spec: dict,
    jar: Path,
    keep_files: bool = False,
    max_rows: int = 256,
    allow_oversize: bool = False,
    justification: str = "",
    skip_lint: bool = False,
) -> dict:
    # Pre-ACTS lint is default-on. Bypass only with skip_lint=True.
    # Includes: strength > num_params -> LintError before
    # ACTS is ever invoked, preventing silent auto-cap audit-trail corruption.
    if not skip_lint:
        from tools.acts import lint_spec as _lint_spec
        _lint_spec.assert_clean(spec)
    else:
        print(
            f"WARNING: skip_lint=True for spec '{spec.get('name')}' - "
            "lint policy NOT enforced. Only for justified cases.",
            file=sys.stderr,
        )

    requested = int(spec.get("strength", 2))
    if not 1 <= requested <= 6:
        raise ValueError("strength (t-way) must be between 1 and 6.")
    num_params = len(spec["parameters"])
    # t cannot exceed the number of parameters; t == num_params means exhaustive.
    strength = min(requested, num_params)
    critical = bool(spec.get("critical", False))
    # Critical clusters (money/security/compliance/publishing) do not
    # allow downgrade: they must run max-t (t == num_params) or be decomposed.
    if critical and strength < num_params:
        raise ValueError(
            f"Cluster '{spec.get('name')}' is marked critical=true and does not allow downgrade: "
            f"it requires max-t (t={num_params}), but the effective t would be {strength}. "
            "Run max-t or split the cluster."
        )
    algorithm = spec.get("algorithm", "ipog")
    has_constraints = bool(spec.get("constraints"))

    if not jar.exists():
        raise FileNotFoundError(f"ACTS JAR not found at: {jar}")

    acts_input = build_acts_input(spec)
    tmpdir = Path(tempfile.mkdtemp(prefix="acts_"))
    in_path = tmpdir / "input.txt"
    out_path = tmpdir / "output.csv"
    in_path.write_text(acts_input, encoding="utf-8")

    cmd = [
        "java",
        f"-Ddoi={strength}",
        "-Doutput=csv",
        f"-Dalgo={algorithm}",
    ]
    if has_constraints:
        cmd.append("-Dchandler=solver")
    cmd += ["-jar", str(jar), str(in_path), str(out_path)]

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if not out_path.exists():
        raise RuntimeError(
            "ACTS produced no output.\n"
            f"--- command ---\n{' '.join(cmd)}\n"
            f"--- input ACTS ---\n{acts_input}\n"
            f"--- stdout/stderr ---\n{proc.stdout}\n{proc.stderr}"
        )

    csv_text = out_path.read_text(encoding="utf-8")
    header, tests = parse_acts_csv(csv_text)

    # Row cap. max-t > cap => split the cluster (preferred) or, only for
    # NON-critical clusters, allow oversize with a written justification.
    oversize_note = None
    if len(tests) > max_rows:
        if critical:
            raise ValueError(
                f"Critical cluster '{spec.get('name')}' generates {len(tests)} rows > cap {max_rows}. "
                "Critical clusters MUST be split (no oversize or downgrade allowed)."
            )
        if not allow_oversize:
            raise ValueError(
                f"Cluster '{spec.get('name')}' generates {len(tests)} rows > cap {max_rows}. "
                "Split the cluster (preferred) or pass --allow-oversize with --justification."
            )
        if not justification.strip():
            raise ValueError("--allow-oversize requires --justification (non-empty text).")
        oversize_note = justification.strip()

    result = {
        "name": spec.get("name", "combinatorial"),
        "strength": strength,
        "max_strength_possible": num_params,
        "critical": critical,
        "algorithm": algorithm,
        "constraints": spec.get("constraints", []),
        "parameters": [p["name"] for p in spec["parameters"]],
        "num_tests": len(tests),
        "max_rows_cap": max_rows,
        "oversize_justification": oversize_note,
        "tests": tests,
    }
    if keep_files:
        result["_input_file"] = str(in_path)
        result["_output_file"] = str(out_path)
        result["_raw_csv"] = csv_text

    # Post-ACTS lint on the produced matrix.
    if not skip_lint:
        from tools.acts import lint_spec as _lint_spec
        _lint_spec.assert_clean(result, post_acts=True, name_hint=spec.get("name"))

    return result


def load_spec(spec_arg: str) -> dict:
    raw = sys.stdin.read() if spec_arg == "-" else Path(spec_arg).read_text(encoding="utf-8")
    return json.loads(raw)


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate combinatorial matrices with NIST ACTS.")
    ap.add_argument("--spec", required=True, help="Path to the spec JSON (or '-' for stdin).")
    ap.add_argument("--strength", type=int, help="Override the t-way (DOI). Clamped to min(value, number of params).")
    ap.add_argument("--out", help="JSON output path. Default: stdout.")
    ap.add_argument("--jar", default=str(DEFAULT_JAR), help="Path to the ACTS JAR.")
    ap.add_argument("--csv", action="store_true", help="Print the raw ACTS CSV instead of JSON.")
    ap.add_argument("--keep-files", action="store_true", help="Include temporary file paths + raw CSV.")
    ap.add_argument("--max-rows", type=int, default=int(os.environ.get("COMBINATORIAL_MAX_ROWS", "256")),
                    help="Row cap. Default: env COMBINATORIAL_MAX_ROWS or 256.")
    ap.add_argument("--allow-oversize", action="store_true",
                    help="Allow exceeding the cap (NON-critical clusters only) with --justification.")
    ap.add_argument("--justification", default="", help="Written justification required with --allow-oversize.")
    ap.add_argument("--skip-lint", action="store_true",
                    help="Bypass lint_spec pre+post. Only for justified cases; emits a warning to stderr.")
    args = ap.parse_args()

    try:
        spec = load_spec(args.spec)
        if args.strength is not None:
            spec["strength"] = args.strength
        result = run_acts(
            spec, Path(args.jar),
            keep_files=args.keep_files or args.csv,
            max_rows=args.max_rows,
            allow_oversize=args.allow_oversize,
            justification=args.justification,
            skip_lint=args.skip_lint,
        )
    except Exception as exc:  # noqa: BLE001 - CLI: report a readable error and exit
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.csv:
        print(result["_raw_csv"])
        return 0

    payload = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        Path(args.out).write_text(payload + "\n", encoding="utf-8")
        print(f"Matrix written to {args.out} ({result['num_tests']} tests).", file=sys.stderr)
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
