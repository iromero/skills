#!/usr/bin/env bash
# Self-test for the security-review skill assets.
# Requires: conftest, semgrep, python3 with PyYAML. Run from the skill directory:
#   bash tests/run-tests.sh
set -u
cd "$(dirname "$0")/.."
fail=0
ok()   { echo "PASS: $1"; }
nok()  { echo "FAIL: $1"; fail=1; }

# 1. YAML validity
python3 - <<'PY' && ok "YAML parses" || nok "YAML parses"
import glob, sys, yaml
files = glob.glob("examples/*.yml") + glob.glob("semgrep/*.yml") + glob.glob("tests/fixtures/*.yml") + glob.glob("policies/*.yaml")
for f in files:
    yaml.safe_load(open(f))
print(f"{len(files)} YAML files OK")
PY

# 2. Example workflow: passes, with audit-mode warnings
out=$(conftest test --policy policies examples/security-scans.yml 2>&1); rc=$?
[ $rc -eq 0 ] && echo "$out" | grep -q "WARN" && ok "example passes with audit warnings" || { echo "$out"; nok "example passes with audit warnings"; }

# 3. Example workflow under strict egress: must fail
conftest test --policy policies --data policies/strict-egress.yaml examples/security-scans.yml >/dev/null 2>&1 \
  && nok "example fails under strict egress" || ok "example fails under strict egress"

# 4. Good (block mode) fixture passes strict
conftest test --policy policies --data policies/strict-egress.yaml tests/fixtures/good-block.yml >/dev/null 2>&1 \
  && ok "block-mode fixture passes strict" || nok "block-mode fixture passes strict"

# 5. Bad fixture: must fail, each rule R1..R5 must appear
out=$(conftest test --policy policies tests/fixtures/bad.yml 2>&1); rc=$?
[ $rc -ne 0 ] && ok "bad fixture fails" || nok "bad fixture fails"
for r in R1 R2 R3 R4 R5; do
  echo "$out" | grep -q "$r " && ok "bad fixture triggers $r" || nok "bad fixture triggers $r"
done

# 6. Semgrep rule tests
semgrep --test semgrep/ >/dev/null 2>&1 && ok "semgrep rule tests" || nok "semgrep rule tests"

exit $fail
