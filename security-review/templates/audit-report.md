# Security Audit Report: <project or component>

**Date**: <date>
**Auditor**: <name or agent>
**Scope**: <repositories, paths, environments, commit range>
**Method**: self-assessment against the baseline checklist plus automated scans (not an external certification)

## Executive summary

<3 to 6 lines: overall posture, number of blocking findings, top risks, recommended next step.>

| Severity | Open | Resolved |
|---|---|---|
| Critical | | |
| High | | |
| Medium | | |
| Low | | |

## Baseline compliance

<Paste or link the completed compliance table (templates/compliance-table.md).>

## Automated scan results

| Tool | Command | Result | Raw output |
|---|---|---|---|
| gitleaks | `gitleaks git --redact .` | | |
| semgrep | `semgrep --config p/python --error .` | | |
| pip-audit / osv-scanner | `pip-audit -r requirements.txt` | | |
| checkov / tfsec | `checkov -d .` | | |
| conftest (workflow policy) | `conftest test --policy policies .github/workflows/` | | |

Triage notes: <false positives with justification, suppressed rules, tool limits>.

## Findings

One block per finding.

### F-1: <title>

- **Severity**: Critical | High | Medium | Low
- **Baseline rule**: SECURITY-NN <title>
- **OWASP Top 10 category**: <e.g. A01:2025 – Broken Access Control>
- **Location**: <file:line or resource>
- **Evidence**: <snippet or command output>
- **Impact**: <what an attacker gains>
- **Recommendation**: <specific change>
- **Status**: Open | Resolved | Accepted (with owner and review date)

## Standards coverage (optional)

Fill in only the frameworks relevant to the project.

| Framework | Categories covered | Gaps | Notes |
|---|---|---|---|
| OWASP Top 10 | | | |
| OWASP Top 10 for LLM Applications | | | |
| MITRE ATT&CK / Kill Chain | | | |
| NIST SP 800-207 (Zero Trust) | | | |

## Limitations

- <what was not reviewed, environments not accessible, assumptions>
- This is a self-assessment; it does not replace an independent audit or penetration test.

## Recommended follow-ups

| Action | Priority | Owner | Ticket / due date |
|---|---|---|---|
| | | | |
