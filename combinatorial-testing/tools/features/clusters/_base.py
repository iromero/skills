"""Base utilities for cluster plug-ins: reduces boilerplate per plug-in.

The plug-ins share the comment header and the wrapping structure of the
.feature; they only differ in the unique Gherkin body of each cluster.

Usage pattern (concrete plug-in):

    from tools.features.clusters._base import render_feature_template

    UNIT = "api"
    MATRIX_FILENAME = "ingest_router.json"
    FEATURE_FILENAME = "api_ingest_router.feature"
    FEATURE_SHORT_TITLE = "API - Ingest router by source type (BR-04)"
    LINKED_US = ["US-001", "US-002"]
    EXTRA_HEADER_NOTES = []  # e.g. ["CRITICAL: ..."]

    _GHERKIN_BODY = '''@api @ingest
    Feature: ...
      ...
        Examples:'''  # note: ENDS with "Examples:" without a newline

    def derive_outcome(row): ...

    def render_feature(matrix, examples_table):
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

Output is byte-identical to the canonical .feature header format.
"""
from __future__ import annotations


def render_feature_template(
    *,
    feature_short_title: str,
    unit: str,
    matrix_filename: str,
    linked_us: list[str],
    extra_header_notes: list[str],
    matrix: dict,
    gherkin_body: str,
    examples_table: str,
) -> str:
    """Compose the full `.feature` from its parts.

    Args:
        feature_short_title: e.g., "API - Intake interacting filters (BR-03)"
        unit: e.g., "api" - used in the Source path
        matrix_filename: e.g., "intake_interacting.json"
        linked_us: list of US-### to cite (e.g., ["US-001", "US-002"])
        extra_header_notes: extra lines after "Linked stories"
            (e.g., ["CRITICAL: ...", "NEGATIVE: ..."]). Each is prefixed with "# ".
        matrix: dict loaded from the ACTS output (needs strength, max_strength_possible,
            num_tests, critical).
        gherkin_body: Gherkin block from the tags through "    Examples:" (ending
            at "Examples:" WITHOUT a trailing newline).
        examples_table: pre-formatted table with header + rows, no trailing newline.

    Returns:
        Full .feature content as a string, in the canonical header format.
    """
    header_lines = [
        f"# Feature {feature_short_title}",
        f"# Source: docs/user-stories/{unit}/combinatorial/output/{matrix_filename}",
        f"# Strength: {matrix['strength']} (max possible: {matrix['max_strength_possible']}) "
        f"| Tests: {matrix['num_tests']} | Critical: {matrix['critical']}",
        f"# Linked stories: {', '.join(linked_us)}",
    ]
    for note in extra_header_notes:
        header_lines.append(f"# {note}")

    return (
        "\n".join(header_lines)
        + "\n\n"
        + gherkin_body
        + "\n"
        + examples_table
        + "\n"
    )
