> **Source note**: Adapted from [awslabs/aidlc-workflows](https://github.com/awslabs/aidlc-workflows) (security baseline extension), MIT-0 (MIT No Attribution) license.

# Security Baseline — Opt-In

Use this question when the baseline checklist is optional for a project, for example during requirements gathering or when scoping a review. If the answer is A, apply `security-baseline.md` as blocking constraints. If B, skip the checklist and record that decision.

```markdown
## Question: Security rules
Should the security baseline rules be enforced for this project?

A) Yes — enforce all SECURITY rules as blocking constraints (recommended for production-grade applications)

B) No — skip all SECURITY rules (suitable for PoCs, prototypes, and experimental projects)

X) Other (please describe after [Answer]: tag below)

[Answer]: 
```
