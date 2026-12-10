# Security Acceptance Criteria (ticket template)

Paste this section into every ticket that changes code, infrastructure or dependencies. Delete lines that do not apply and say why.

### Security AC

- [ ] AC-SEC-1: No new wildcard action or resource in access policies; every new permission is scoped to specific actions and resources.
- [ ] AC-SEC-2: Every new state-changing operation is authorized server-side and recorded in the audit log.
- [ ] AC-SEC-3: All new inputs are validated (type, length, format); no raw input reaches queries, shell commands or prompts.
- [ ] AC-SEC-4: No secrets, tokens or personal data in source, configuration or logs; secrets come from a secrets manager.
- [ ] AC-SEC-5: Any new dependency, base image or GitHub Action is pinned (lock file or commit SHA) and passes the dependency audit.
- [ ] AC-SEC-6: Errors fail closed and return generic messages to users; details go to logs only.
- [ ] AC-SEC-7: The relevant section of the threat model was reviewed and updated if the change adds an attack surface.
- [ ] AC-SEC-8: Baseline rules affected by this change (list IDs) were re-checked and are compliant or have an approved exception.
