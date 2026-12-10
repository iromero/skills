"""Plug-in feature generator: web API access control (BR-01, BR-02, BR-03).

Outcome semantics (priority-ordered):
    user_in_allowlist=false -> rejected_silently (BR-01 has absolute priority)
    session_state=locked -> account_locked (BR-03 lockout, regardless of request type)
    request_type=login -> allowed (BR-02 public login endpoint exception)
    session_state=active + request_type=regular_request -> allowed
    session_state=expired + request_type=regular_request -> unauthorized_session_expired
    session_state=no_session + request_type=regular_request -> unauthorized_no_session
"""
from __future__ import annotations

from tools.features.clusters._base import render_feature_template

UNIT = "api"
MATRIX_FILENAME = "access_control.json"
FEATURE_FILENAME = "api_access_control.feature"
FEATURE_SHORT_TITLE = "API - Access control (BR-01, BR-02, BR-03)"
LINKED_US = ["US-001", "US-002"]
EXTRA_HEADER_NOTES = [
    "CRITICAL: access-control baseline; critical clusters keep strength=max-t (no downgrade).",
    "Cross-cut: authentication module (BR-03 references its lockout policy).",
]

_GHERKIN_BODY = """@api @access_control @critical @BR-01 @BR-02 @BR-03
Feature: API - Access control - allowlist, session, lockout
  As an API owner, I want the API to silently reject clients outside the allowlist,
  require an active session for regular requests (except the public login endpoint),
  and lock the account for 30 minutes after 3 consecutive failed attempts.

  Background:
    Given the API is running and receives a request from a client
    And the check priority is: allowlist -> lockout -> login exception -> session state

  Scenario Outline: Access control row <row> - allowlist=<user_in_allowlist>, session=<session_state>, request=<request_type>
    Given user_in_allowlist (BR-01) = "<user_in_allowlist>"
    And the current session_state (BR-02, BR-03) = "<session_state>"
    And request_type = "<request_type>"
    When the API evaluates the access gates in priority order
    Then the expected outcome is "<expected_outcome>"
    And an audit log entry is recorded with event_type=api_access_decision (data.outcome="<expected_outcome>")

    Examples:"""


def derive_outcome(row: dict) -> str:
    # BR-01: allowlist rejection has absolute priority
    if row["user_in_allowlist"] == "false":
        return "rejected_silently"
    # BR-03: lockout applies even to the login endpoint
    if row["session_state"] == "locked":
        return "account_locked"
    # BR-02 public login endpoint exception
    if row["request_type"] == "login":
        return "allowed"
    # request_type = regular_request
    if row["session_state"] == "active":
        return "allowed"
    if row["session_state"] == "expired":
        return "unauthorized_session_expired"
    if row["session_state"] == "no_session":
        return "unauthorized_no_session"
    return "UNCATEGORIZED"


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
