#!/usr/bin/env python3
"""gen_features.py: orchestrator that generates .feature files (pytest-bdd).

Plug-in architecture. Each cluster lives in its own module under
`tools/features/clusters/`. The orchestrator discovers the plug-ins
automatically, reads the corresponding ACTS output matrix, computes
outcomes via the plug-in, and writes the resulting `.feature`.

Plug-in contract (Python module in tools/features/clusters/):
    - MATRIX_FILENAME: str   - input matrix JSON (in MATRIX_DIR)
    - FEATURE_FILENAME: str  - output .feature (in FEATURE_DIR)
    - EXTRA_COLUMN_NAMES: list[str] = []  - optional, extra columns besides expected_outcome
    - derive_outcome(row: dict) -> str   - required
    - derive_extras(row: dict) -> dict[str, str]  - optional (default empty)
    - render_feature(matrix: dict, examples_table: str) -> str   - required

CLI usage:
    python3 tools/features/gen_features.py                    # generate every .feature
    python3 tools/features/gen_features.py --check            # dry-run, writes nothing; fails if different
    python3 tools/features/gen_features.py --plugin api_intake   # only one
"""
from __future__ import annotations

import argparse
import importlib
import json
import pkgutil
import sys
from pathlib import Path
from types import ModuleType

# Allows running directly as a script
if __name__ == "__main__" and __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


# Project layout: per-module dirs under docs/user-stories/<module>/
# Each plug-in declares its UNIT; gen_features derives the paths automatically.
USER_STORIES_ROOT = Path("docs/user-stories")


def matrix_dir_for(unit: str) -> Path:
    return USER_STORIES_ROOT / unit / "combinatorial" / "output"


def feature_dir_for(unit: str) -> Path:
    return USER_STORIES_ROOT / unit / "features"


# Legacy compat for existing tests (default module)
MATRIX_DIR = matrix_dir_for("api")
FEATURE_DIR = feature_dir_for("api")


def _format_row(values: list) -> str:
    """Examples row format: '      | v1 | v2 | ... |'"""
    return "      | " + " | ".join(str(v) for v in values) + " |"


def discover_plugins() -> list[ModuleType]:
    """Auto-discover plug-ins under tools.features.clusters."""
    from tools.features import clusters
    plugins: list[ModuleType] = []
    for _finder, name, _ispkg in pkgutil.iter_modules(clusters.__path__):
        if name.startswith("_"):
            continue
        module = importlib.import_module(f"tools.features.clusters.{name}")
        plugins.append(module)
    return sorted(plugins, key=lambda m: m.FEATURE_FILENAME)


def generate_one(
    plugin: ModuleType,
    *,
    matrix_dir: Path | None = None,
    out_dir: Path | None = None,
    write: bool = True,
) -> str:
    """Generate the `.feature` content for a plug-in and optionally write it.

    `matrix_dir` and `out_dir` are derived automatically from the plug-in's
    `UNIT` attribute. They can be overridden explicitly (useful for tests).

    Returns the content as a string (useful for golden-file tests).
    """
    if matrix_dir is None:
        unit = getattr(plugin, "UNIT", "api")
        matrix_dir = matrix_dir_for(unit)
    if out_dir is None:
        unit = getattr(plugin, "UNIT", "api")
        out_dir = feature_dir_for(unit)

    matrix_path = matrix_dir / plugin.MATRIX_FILENAME
    matrix = json.loads(matrix_path.read_text(encoding="utf-8"))

    parameters = matrix["parameters"]
    extras = list(getattr(plugin, "EXTRA_COLUMN_NAMES", []))
    derive_extras_fn = getattr(plugin, "derive_extras", None)

    cols = ["row"] + parameters + ["expected_outcome"] + extras
    header_row = _format_row(cols)

    data_rows: list[str] = []
    for i, test in enumerate(matrix["tests"], 1):
        outcome = plugin.derive_outcome(test)
        extras_vals = derive_extras_fn(test) if derive_extras_fn else {}
        values = (
            [i]
            + [test[p] for p in parameters]
            + [outcome]
            + [extras_vals.get(e, "") for e in extras]
        )
        data_rows.append(_format_row(values))

    examples_table = "\n".join([header_row] + data_rows)
    content = plugin.render_feature(matrix, examples_table)

    if write:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / plugin.FEATURE_FILENAME).write_text(content, encoding="utf-8")

    return content


# ============================================================
# CLI
# ============================================================
def main_cli(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Generate .feature files from ACTS matrices.",
    )
    ap.add_argument("--plugin", help="Only generate this plug-in (e.g., 'api_intake').")
    ap.add_argument("--check", action="store_true",
                    help="Dry-run: writes nothing. Exits with code 1 if any .feature differs from the current one.")
    ap.add_argument("--matrix-dir", type=Path, default=None,
                    help="Override the matrix directory (default: derived from the plug-in UNIT).")
    ap.add_argument("--out-dir", type=Path, default=None,
                    help="Override the .feature output directory (default: derived from the plug-in UNIT).")
    args = ap.parse_args(argv)

    plugins = discover_plugins()
    if args.plugin:
        plugins = [p for p in plugins if args.plugin in p.__name__]
        if not plugins:
            print(f"ERROR: no plug-in matches '{args.plugin}'", file=sys.stderr)
            return 1

    failed = 0
    for plugin in plugins:
        try:
            content = generate_one(
                plugin,
                matrix_dir=args.matrix_dir,
                out_dir=args.out_dir,
                write=not args.check,
            )
        except Exception as exc:
            print(f"x {plugin.__name__}: {exc}", file=sys.stderr)
            failed += 1
            continue

        # Derive effective dirs for reporting (same derivation as generate_one)
        unit = getattr(plugin, "UNIT", "api")
        effective_out_dir = args.out_dir if args.out_dir else feature_dir_for(unit)
        effective_matrix_dir = args.matrix_dir if args.matrix_dir else matrix_dir_for(unit)

        if args.check:
            existing_path = effective_out_dir / plugin.FEATURE_FILENAME
            if not existing_path.exists():
                print(f"x {plugin.FEATURE_FILENAME}: exists in plug-in but NOT in {effective_out_dir}",
                      file=sys.stderr)
                failed += 1
                continue
            existing = existing_path.read_text(encoding="utf-8")
            if existing != content:
                print(f"x {plugin.FEATURE_FILENAME}: DIFFERS from the current one (golden mismatch)",
                      file=sys.stderr)
                failed += 1
            else:
                print(f"ok {plugin.FEATURE_FILENAME}: matches golden")
        else:
            num_tests = json.loads(
                (effective_matrix_dir / plugin.MATRIX_FILENAME).read_text(encoding="utf-8")
            )["num_tests"]
            print(f"ok {plugin.FEATURE_FILENAME}: {num_tests} scenarios")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main_cli())
