# policies/

Conftest (OPA / Rego) policy that statically checks GitHub Actions workflows for supply-chain hardening.

| Rule | Check | Why |
|---|---|---|
| R1 | Every external `uses:` is pinned to a full 40-hex commit SHA | Mutable tags (`@v4`, `@main`) can be rewritten by an attacker; a SHA cannot |
| R2 | `step-security/harden-runner` is the first step of every `ubuntu-*` job | The guard must start before any step that could be compromised |
| R3 | `egress-policy` is `block` (pass), `audit` (warning, or failure with strict egress), anything else fails | Audit mode observes but does not stop exfiltration |
| R4 | `block` mode declares a non-empty `allowed-endpoints` | Block mode without an allowlist breaks the job |
| R5 | `disable-sudo: true` | Limits privilege escalation after a step is compromised |

## Run

```bash
conftest test --policy policies .github/workflows/
# audit-mode egress becomes a failure:
conftest test --policy policies --data policies/strict-egress.yaml .github/workflows/
```

Warnings do not change the exit code unless you add `--fail-on-warn`.

## Adopting audit then block

Start with `egress-policy: audit` so the runner records outbound destinations (the policy warns). After a few runs, copy the observed endpoints into `allowed-endpoints`, switch to `block`, and turn on strict egress in CI so regressions fail.
