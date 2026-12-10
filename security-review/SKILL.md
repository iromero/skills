---
name: security-review
description: This skill should be used when the user wants a security review of a software project, pull request, release or infrastructure change, or says "security review", "security audit", "check this against the security baseline", "run the security scans", "review our GitHub Actions for supply-chain risks", "threat model this feature" or "write security acceptance criteria". Walks through scope, a 15-rule baseline checklist (compliant / non-compliant / N/A with blocking findings), automated scans (gitleaks, semgrep, pip-audit or osv-scanner, checkov or tfsec), a GitHub Actions policy check with conftest, a STRIDE threat model, an audit report and per-ticket security acceptance criteria.
version: 1.0.0
---

# Security Review

Reviews a codebase against a written baseline, runs free automated scanners, checks CI workflows for supply-chain hardening, and produces evidence-based reports. It is a self-assessment: it finds and documents problems, it does not certify anything.

The baseline rules in `references/security-baseline.md` are adapted from [awslabs/aidlc-workflows](https://github.com/awslabs/aidlc-workflows) (MIT-0).

## When to invoke

**Invoke when**:
- The user asks for a security review or audit of a repo, PR, release or design
- A change touches authentication, authorization, data stores, networking, IAM, secrets, CI/CD or dependencies
- The user wants security scans added to CI, or a CI workflow reviewed for supply-chain risk
- The user wants a threat model or security acceptance criteria for a feature or ticket

**Do NOT invoke for**:
- Penetration testing, exploit development or anything against systems the user does not own
- Formal compliance certification (SOC 2, ISO 27001, PCI DSS); this skill only prepares evidence
- Pure performance, accessibility or SEO audits

## Principles

1. **Evidence over assertion.** Every status and finding cites a file and line, a command and its output, or a config excerpt. No evidence means not verified, and not verified is not compliant.
2. **Fail closed in the report.** A rule that cannot be checked is reported as "not verified", never as compliant.
3. **Read-only by default.** Scans and checks must not modify the project or call external systems with its credentials. Do not print secret values; redact them.
4. **Report limits.** State what was not reviewed and which scanners were unavailable.

## Phases

Run the phases in order. Skip a phase only when it clearly does not apply, and say so in the report.

### Phase 1: Scope

1. Identify what is under review: repository paths, PR or commit range, services, environments.
2. Identify the stack: languages, frameworks, infrastructure as code (Terraform, CloudFormation, Dockerfiles), CI system, data stores, internet-facing endpoints, whether the code calls LLM APIs.
3. Ask the opt-in question from `references/security-baseline.opt-in.md` if it is unclear whether the baseline is mandatory. Skip the baseline only if the user answers B, and record that.
4. List available tools: `gitleaks`, `semgrep`, `pip-audit` or `osv-scanner`, `checkov` or `tfsec`, `conftest`. Note which are missing; install only with the user's consent and prefer an isolated virtualenv.

### Phase 2: Baseline checklist

1. Read `references/security-baseline.md` fully.
2. For each of SECURITY-01 to SECURITY-15, check every verification item against the code, configuration and docs in scope.
3. Record the status using `templates/compliance-table.md`: **Compliant**, **Non-compliant** or **N/A** (with a reason). Use the rule title, not only the number.
4. Every non-compliant rule is a **blocking finding**. List it under "Blocking findings" with evidence and the required change. Do not call the review passed while blocking findings are open, unless there is a documented, approved exception with an owner and a review date.

Useful greps to start (adapt to the stack): hard-coded secrets (`password`, `secret`, `api_key`, `BEGIN PRIVATE KEY`), wildcard policies (`"Action": "*"`, `"Resource": "*"`), open ingress (`0.0.0.0/0`), unpinned images (`:latest`), disabled TLS verification (`verify=False`), unsafe deserialization (`pickle.loads`, `yaml.load(`), shell execution with user input (`shell=True`, `os.system`).

### Phase 3: Automated scans

Run what is available and capture the output as evidence. All of these are free; none needs an account.

| Concern | Tool | Typical command |
|---|---|---|
| Secrets in files and history | gitleaks | `gitleaks git --redact --verbose .` |
| SAST | semgrep | `semgrep --config p/python --config p/secrets --error .` |
| LLM-specific code patterns | semgrep (this skill's rules) | `semgrep --config semgrep/llm-injection.yml --error .` |
| Dependency vulnerabilities (Python) | pip-audit | `pip-audit -r requirements.txt` |
| Dependency vulnerabilities (any ecosystem) | osv-scanner | `osv-scanner scan --recursive .` |
| Infrastructure as code | checkov, or tfsec for Terraform | `checkov -d .` or `tfsec .` |
| Dependency vulnerabilities (optional, needs a free account) | Snyk | `snyk test --all-projects --severity-threshold=high` |

Guidance:
- Triage every finding: true positive, false positive (with a reason), or accepted risk (with an owner). Never suppress without a written reason.
- Test fixtures often trip secret scanners. Allowlist by path in a gitleaks config instead of disabling rules.
- For CI, copy `examples/security-scans.yml` to `.github/workflows/security-scans.yml`. Its actions are pinned to commit SHAs and its binaries are checksum-verified. Re-verify the pins when updating.
- Map scan findings back to baseline rules (for example gitleaks to SECURITY-12, dependency audit to SECURITY-10, checkov to SECURITY-01, -06, -07, -09).

### Phase 4: GitHub Actions review (conftest)

1. Copy `policies/gh_actions_security.rego` (and `policies/strict-egress.yaml` if wanted) to `.github/policies/` in the target repo, or run it from this skill directory.
2. Run: `conftest test --policy policies .github/workflows/`
3. The policy checks: R1 every external `uses:` pinned to a 40-hex commit SHA; R2 `step-security/harden-runner` is the first step of each `ubuntu-*` job; R3 `egress-policy` is `block` (pass) or `audit` (warning); R4 `block` has a non-empty `allowed-endpoints`; R5 `disable-sudo: true`.
4. Egress mode is configurable. By default `audit` only warns, which suits repositories still collecting a baseline. For a hardened repository add `--data policies/strict-egress.yaml` so `audit` fails.
5. Beyond the policy, check manually: top-level `permissions:` is minimal and set per job; no `pull_request_target` that checks out untrusted code; no secrets echoed or passed to untrusted steps; no `${{ github.event.* }}` interpolated straight into `run:` scripts; deploy jobs use OIDC rather than long-lived cloud keys.
6. Self-test the policy with `bash tests/run-tests.sh` (needs conftest, semgrep and PyYAML).

### Phase 5: Threat model (STRIDE)

Use when a new feature, integration or trust boundary is introduced, or when the audit finds an exposed surface that has no model.

1. Copy `templates/threat-model-stride.md`.
2. Describe the system, assets, trust boundaries and threat actors. State assumptions (for example single operator, no multi-tenancy) explicitly.
3. For each component or data flow, fill the six STRIDE rows (Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege). Use "N/A" with a reason, never leave a cell blank.
4. List supply-chain dependencies and the invariants that every future change must keep.
5. Link mitigations to baseline rules and, where they are code changes, to tickets.

### Phase 6: Audit report

1. Copy `templates/audit-report.md`.
2. Fill the executive summary, the compliance table (Phase 2), the scan table (Phase 3), the workflow policy result (Phase 4), and one block per finding with severity, rule, OWASP category, location, evidence, impact and recommendation.
3. Map each finding to an OWASP Top 10 category using the appendix of `references/security-baseline.md` (it lists the 2025 and the 2021 editions). For systems that call LLMs, you may also cover the OWASP Top 10 for LLM Applications. Only claim framework coverage you checked; do not write "10/10" without a finding or evidence per category.
4. Always include the Limitations section and state that this is a self-assessment.

Severity guide: **Critical** exploitable now with high impact (leaked live credential, unauthenticated admin access); **High** exploitable with some effort or large blast radius; **Medium** needs unusual conditions or limited impact; **Low** hardening.

### Phase 7: Security criteria for tickets

For every ticket produced by the review, and for future tickets touching the same area, add the checklist from `templates/security-ac.md` (trim to what applies). Open one ticket per blocking finding with its evidence and the required change.

## Output

Deliver, in order of importance:
1. The completed compliance table and the list of blocking findings
2. The audit report (`templates/audit-report.md` filled in)
3. Scan outputs as evidence (attach or link)
4. Threat model(s) for new surfaces
5. Ticket text with security acceptance criteria

End the review by stating plainly: passed (no open blocking findings), or not passed (N blocking findings open), plus anything that could not be verified.

## Files in this skill

| Path | Purpose |
|---|---|
| `references/security-baseline.md` | The 15 baseline rules with verification criteria and OWASP mapping |
| `references/security-baseline.opt-in.md` | Opt-in question for projects where the baseline is optional |
| `policies/gh_actions_security.rego` | Conftest policy for GitHub Actions workflows (R1 to R5) |
| `policies/strict-egress.yaml` | Data file that turns audit-mode egress into a failure |
| `policies/README.md` | Policy usage and rationale |
| `semgrep/llm-injection.yml` | Semgrep rules for prompt-injection patterns and hard-coded LLM keys (Python) |
| `semgrep/llm-injection.py` | Annotated test file for the semgrep rules (`semgrep --test semgrep/`) |
| `templates/compliance-table.md` | Baseline compliance table |
| `templates/threat-model-stride.md` | STRIDE threat model template |
| `templates/audit-report.md` | Audit report template |
| `templates/security-ac.md` | Security acceptance criteria for tickets |
| `examples/security-scans.yml` | CI workflow with gitleaks, semgrep, pip-audit, checkov and the conftest policy |
| `tests/run-tests.sh` | Self-test for the policy, fixtures, semgrep rules and YAML |

## Notes and limits

- Semgrep rules here are pattern heuristics, not taint analysis. They cover Python and the client names `anthropic`, `openai`, `bedrock_runtime` and `litellm`; extend them for other clients.
- Pinned versions in `examples/security-scans.yml` age. Re-resolve action SHAs and tool checksums when you adopt it, and prefer Dependabot or Renovate to keep them current.
- `harden-runner` is a third-party action that sees network egress of the runner; review its terms before using it on private repositories.
- OWASP names and numbering change between editions. Verify against https://owasp.org/Top10/ before quoting a category in a formal document.
