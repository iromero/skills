# skills
Skills created by Iván Romero

## Skills

- [architectural-design](architectural-design/) — 5-architect panel debate with a mandatory dissenter, for design decisions and tradeoffs.
- [bug-triage-and-repro](bug-triage-and-repro/) — fail-closed triage and duplicate check for one bug report, then a draft pull request only after the symptom is reproduced twice on the real runtime (Claude Code, Linear, and the GitHub CLI).
- [combinatorial-testing](combinatorial-testing/) — pairwise/t-way matrices and Gherkin scenarios generated from business rules (requires Java; ACTS 3.3 is bundled in `tools/acts/`).
- [dev-loop](dev-loop/) — runs a single ticket end-to-end with TDD/BDD and bounded context.
- [ebook-quality-judge](ebook-quality-judge/) — panel of 5 best-selling authors that judges whether an ebook is sellable.
- [first-principles-problem-solving](first-principles-problem-solving/) — 7-step first-principles method for large, new, expensive, or stuck problems: facts vs assumptions, real vs inherited limits, rebuild from the parts, then The Algorithm in strict order.
- [prospeccion-pymes-colombia](prospeccion-pymes-colombia/) — finds owners and managers of SMEs in Colombia and Spanish-speaking Latin America who publicly posted a software pain, quotes them exactly, scores B2B fit, and writes draft messages the human sends by hand. Read-only; never posts, comments, likes, follows, or messages anyone.
- [publicidad-anuncios-modulares](publicidad-anuncios-modulares/) — modular 50-5-3 ad assembly (hooks × bodies × CTAs) with real creative diversity, batch production, and metric-driven testing for Meta, TikTok, and Shorts. Drafts and plans only; does not publish ads or spend budget without explicit approval.
- [security-review](security-review/) — security review with a 15-rule baseline checklist, free scanners (gitleaks, semgrep, pip-audit/osv-scanner, checkov/tfsec), a conftest policy for GitHub Actions, STRIDE threat models and audit report templates.

## Attribution

`combinatorial-testing/tools/acts/acts_3.3.jar` is ACTS (Automated Combinatorial Testing for Software) 3.3, developed by the U.S. National Institute of Standards and Technology (NIST): https://csrc.nist.gov/projects/automated-combinatorial-testing-for-software

`security-review/references/security-baseline.md` and `security-baseline.opt-in.md` are adapted from the security baseline extension of [awslabs/aidlc-workflows](https://github.com/awslabs/aidlc-workflows), licensed under MIT-0 (MIT No Attribution). The OWASP Top 10 mapping was added and verified against https://owasp.org/Top10/2025/ and https://owasp.org/Top10/2021/.

`bug-triage-and-repro` adapts the workflow discipline of Lauren Tan's [`pstack`](https://github.com/cursor/plugins/tree/main/pstack/automations/benny) Benny triage and verified-reproduction pattern for Claude Code, Linear, and the GitHub CLI. Cursor Automations, Slack posting, webhooks, and paid LLM API dependencies from that pattern are not part of this skill.

`first-principles-problem-solving` distills the first-principles method from https://www.instagram.com/p/DhMn6RuE3HN/ (analogy vs first principles, facts vs assumptions, real vs inherited limits, and The Algorithm).

`publicidad-anuncios-modulares` distills Hormozi's modular 50-5-3 ad assembly (hooks, bodies, CTAs), the 70-20-10 creative mix, and Schwartz awareness and market-sophistication levels for paid social ads.

`prospeccion-pymes-colombia` is a Spanish adaptation of Maverick Maltin's [`lead-finder`](https://github.com/maverickmaltin/lead-finder) (MIT, Copyright (c) 2026 Maverick Maltin). The original copyright notice is kept in `prospeccion-pymes-colombia/LICENSE`.
