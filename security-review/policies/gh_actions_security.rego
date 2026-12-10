# Conftest / OPA policy: static supply-chain checks for GitHub Actions workflows.
#
# Rules (per workflow YAML):
#   R1  every external `uses:` is pinned to a full 40-hex commit SHA
#       (optional trailing "# vX.Y.Z" comment); local refs (./path) and
#       docker:// refs pinned by sha256 digest are allowed
#   R2  step-security/harden-runner is the FIRST step of every ubuntu-* job
#   R3  harden-runner egress-policy:
#         block  -> pass
#         audit  -> WARNING by default, DENY when strict egress is enabled
#         other  -> DENY
#   R4  harden-runner declares a non-empty allowed-endpoints when egress-policy is block
#   R5  harden-runner sets disable-sudo: true
#
# Usage:
#   conftest test --policy policies .github/workflows/
#
# Strict egress (audit mode becomes a failure):
#   conftest test --policy policies --data policies/strict-egress.yaml .github/workflows/
#
# where strict-egress.yaml contains:
#   config:
#     strict_egress: true

package main

import rego.v1

# ── Configuration ────────────────────────────────────────────────────────────

# Default: audit mode only warns. Provide data.config.strict_egress = true to make it fail.
strict_egress if data.config.strict_egress == true

# ── R1: SHA pinning ──────────────────────────────────────────────────────────

deny contains msg if {
	some job_name, step_idx
	step := input.jobs[job_name].steps[step_idx]
	step.uses
	not is_local_ref(step.uses)
	not is_pinned(step.uses)
	msg := sprintf(
		"R1 job %q step %d: uses %q is not pinned to a full commit SHA (require a 40-hex SHA, optional ' # vX.Y.Z' comment)",
		[job_name, step_idx, step.uses],
	)
}

# Reusable workflows are referenced at job level.
deny contains msg if {
	some job_name
	uses := input.jobs[job_name].uses
	not is_local_ref(uses)
	not is_pinned(uses)
	msg := sprintf(
		"R1 job %q: reusable workflow %q is not pinned to a full commit SHA",
		[job_name, uses],
	)
}

# ── R2: harden-runner first in ubuntu-* jobs ─────────────────────────────────

deny contains msg if {
	some job_name
	job := input.jobs[job_name]
	is_ubuntu_job(job)
	first_step := job.steps[0]
	not is_harden_runner(first_step)
	msg := sprintf(
		"R2 job %q: first step must be step-security/harden-runner@<sha>",
		[job_name],
	)
}

# ── R3: egress policy ────────────────────────────────────────────────────────

# block: always fine.

# audit: warning by default.
warn contains msg if {
	some job_name, step_idx
	step := input.jobs[job_name].steps[step_idx]
	is_harden_runner(step)
	egress_policy(step) == "audit"
	not strict_egress
	msg := sprintf(
		"R3 job %q step %d: harden-runner egress-policy is \"audit\"; move to \"block\" with an allowlist once the baseline is known",
		[job_name, step_idx],
	)
}

# audit with strict egress: failure.
deny contains msg if {
	some job_name, step_idx
	step := input.jobs[job_name].steps[step_idx]
	is_harden_runner(step)
	egress_policy(step) == "audit"
	strict_egress
	msg := sprintf(
		"R3 job %q step %d: harden-runner egress-policy must be \"block\" (strict egress enabled, got \"audit\")",
		[job_name, step_idx],
	)
}

# anything other than block/audit (including missing): failure.
deny contains msg if {
	some job_name, step_idx
	step := input.jobs[job_name].steps[step_idx]
	is_harden_runner(step)
	policy := egress_policy(step)
	not policy in {"block", "audit"}
	msg := sprintf(
		"R3 job %q step %d: harden-runner egress-policy must be \"block\" or \"audit\" (got %q)",
		[job_name, step_idx, policy],
	)
}

# ── R4: allowed-endpoints with block mode ────────────────────────────────────

deny contains msg if {
	some job_name, step_idx
	step := input.jobs[job_name].steps[step_idx]
	is_harden_runner(step)
	egress_policy(step) == "block"
	endpoints := object.get(step, ["with", "allowed-endpoints"], "")
	trim_space(endpoints) == ""
	msg := sprintf(
		"R4 job %q step %d: egress-policy block requires a non-empty allowed-endpoints list",
		[job_name, step_idx],
	)
}

# ── R5: disable-sudo ─────────────────────────────────────────────────────────

deny contains msg if {
	some job_name, step_idx
	step := input.jobs[job_name].steps[step_idx]
	is_harden_runner(step)
	disable_sudo := object.get(step, ["with", "disable-sudo"], false)
	disable_sudo != true
	msg := sprintf(
		"R5 job %q step %d: harden-runner disable-sudo must be true",
		[job_name, step_idx],
	)
}

# ── Helpers ──────────────────────────────────────────────────────────────────

egress_policy(step) := object.get(step, ["with", "egress-policy"], "")

is_local_ref(uses) if startswith(uses, "./")

is_pinned(uses) if regex.match(`^[^@]+@[0-9a-f]{40}( +#.*)?$`, uses)

is_pinned(uses) if regex.match(`^docker://[^@]+@sha256:[0-9a-f]{64}( +#.*)?$`, uses)

is_ubuntu_job(job) if {
	runs_on := job["runs-on"]
	is_string(runs_on)
	startswith(runs_on, "ubuntu-")
}

is_harden_runner(step) if {
	step.uses
	startswith(step.uses, "step-security/harden-runner@")
}
