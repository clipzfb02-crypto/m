#!/usr/bin/env bash
# lint_selftest.sh: proves lint_apex.sh can fail (bad.pine) and passes compliant code (good.pine), and the same for
# reality_apex.mjs (reality_bad.pine / reality_good.pine).
# Expected counts are fixed here; any difference fails (exit 1).
set -u
D="$(cd "$(dirname "$0")" && pwd)"
declare -A BAD=( [L-PCT]=4 [L-WORDS]=1 [L-LBI]=2 [L-TIME]=2 [L-REQ]=6 [L-TAG]=2 [L-BIX]=5 )
rc=0
check() { # file label expect-array-name
  local out; out="$("$D/lint_apex.sh" --max-show 0 "$D/lint_controls/$1")"; local code=$?
  for l in L-PCT L-WORDS L-LBI L-TIME L-REQ L-TAG L-BIX; do
    local got; got=$(printf '%s\n' "$out" | awk -v l="$l" '$1 == l { print $3 }')
    local exp=0; [ "$1" = bad.pine ] && exp=${BAD[$l]}
    if [ "$got" = "$exp" ]; then echo "  ok   $1 $l: $got finding(s) (expected $exp)"; else echo "  FAIL $1 $l: $got finding(s), expected $exp"; rc=1; fi
  done
  if [ "$1" = bad.pine ] && [ $code -ne 1 ]; then echo "  FAIL bad.pine: exit $code, expected 1"; rc=1; fi
  if [ "$1" = good.pine ] && [ $code -ne 0 ]; then echo "  FAIL good.pine: exit $code, expected 0"; rc=1; fi
}
echo "lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)"
check bad.pine; check good.pine

# Pine-reality checks (reality_apex.mjs, BUILD_PLAN §1): reality_bad.pine must fire every check, reality_good.pine none.
declare -A RBAD=( [RC-PLOT]=2 [RC-GLOB]=3 [RC-HIST]=3 [RC-COLL]=3 [RC-DRAW]=2 )
rcheck() {
  local out; out="$(node "$D/reality_apex.mjs" --max-show 0 "$D/lint_controls/$1")"; local code=$?
  for l in RC-PLOT RC-GLOB RC-HIST RC-COLL RC-DRAW; do
    local got; got=$(printf '%s\n' "$out" | awk -v l="$l" '$1 == l { print $2 }')
    local exp=0; [ "$1" = reality_bad.pine ] && exp=${RBAD[$l]}
    if [ "$got" = "$exp" ]; then echo "  ok   $1 $l: $got finding(s) (expected $exp)"; else echo "  FAIL $1 $l: $got finding(s), expected $exp"; rc=1; fi
  done
  if [ "$1" = reality_bad.pine ] && [ $code -ne 1 ]; then echo "  FAIL reality_bad.pine: exit $code, expected 1"; rc=1; fi
  if [ "$1" = reality_good.pine ] && [ $code -ne 0 ]; then echo "  FAIL reality_good.pine: exit $code, expected 0"; rc=1; fi
}
echo "reality self-test (lint_controls/reality_bad.pine must be flagged, reality_good.pine must pass)"
rcheck reality_bad.pine; rcheck reality_good.pine
[ $rc -eq 0 ] && echo "LINT SELF-TEST: PASS" || echo "LINT SELF-TEST: FAIL"
exit $rc
