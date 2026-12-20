#!/usr/bin/env bash
# lint_selftest.sh: proves lint_apex.sh can fail (bad.pine) and passes compliant code (good.pine), and the same for
# reality_apex.mjs (reality_bad.pine / reality_good.pine).
# Expected counts are fixed here; any difference fails (exit 1).
set -u
D="$(cd "$(dirname "$0")" && pwd)"
declare -A BAD=( [L-PCT]=4 [L-WORDS]=1 [L-LBI]=2 [L-TIME]=2 [L-REQ]=6 [L-TAG]=2 [L-BIX]=5 [L-MED]=0 )
rc=0
check() { # file label expect-array-name
  local out; out="$("$D/lint_apex.sh" --max-show 0 "$D/lint_controls/$1")"; local code=$?
  for l in L-PCT L-WORDS L-LBI L-TIME L-REQ L-TAG L-BIX L-MED; do
    local got; got=$(printf '%s\n' "$out" | awk -v l="$l" '$1 == l { print $3 }')
    local exp=0; [ "$1" = bad.pine ] && exp=${BAD[$l]}
    if [ "$got" = "$exp" ]; then echo "  ok   $1 $l: $got finding(s) (expected $exp)"; else echo "  FAIL $1 $l: $got finding(s), expected $exp"; rc=1; fi
  done
  if [ "$1" = bad.pine ] && [ $code -ne 1 ]; then echo "  FAIL bad.pine: exit $code, expected 1"; rc=1; fi
  if [ "$1" = good.pine ] && [ $code -ne 0 ]; then echo "  FAIL good.pine: exit $code, expected 0"; rc=1; fi
}
echo "lint self-test (lint_controls/bad.pine must be flagged, good.pine must pass)"
check bad.pine; check good.pine

# S20 controls (ARCH §20.2 R-112, R-121): one lint each, with an exact count and the exit code.
#   med_bad.pine   stepOcc without the "this.n > 0" guard: L-MED 1 (must FAIL); med_good.pine, its twin: L-MED 0
#   lbi_r7.pine    R-112's allowed "calc_bars_count = 100000" on the first §08 lower-TF call, then a second such call
#                  and another literal: L-LBI 2 (any other calc_bars_count still FAILS)
one() { # file lint expected-count expected-exit
  local offl; offl=$(printf '%s\n' L-PCT L-WORDS L-LBI L-TIME L-REQ L-TAG L-BIX L-MED | grep -vx -- "$2" | paste -sd, -)
  local out; out="$("$D/lint_apex.sh" --max-show 0 --off "$offl" "$D/lint_controls/$1")"; local code=$?
  local got; got=$(printf '%s\n' "$out" | awk -v l="$2" '$1 == l { print $3 }')
  if [ "$got" = "$3" ] && [ "$code" -eq "$4" ]; then echo "  ok   $1 $2: $got finding(s), exit $code (expected $3, exit $4)"
  else echo "  FAIL $1 $2: $got finding(s), exit $code, expected $3, exit $4"; rc=1; fi
}
echo "S20 lint controls (R-121 L-MED, R-112 L-LBI exception)"
one med_bad.pine L-MED 1 1; one med_good.pine L-MED 0 0; one lbi_r7.pine L-LBI 2 1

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

# The step-dependent transient cap (BUILD_PLAN S12 L432-L433; ARCH §16.2, §20.2 R-106): 31 through S11, 42 for
# S12-S19, 0 from S20. reality_parity43.pine (43 PARITY plots) gives exactly 1 RC-PLOT finding with --step 12;
# its twin reality_parity42.pine (42) gives 0 with --step 12 and 1 with --step 11. Both have <= 64 plot counts.
pcheck() { # file step expected-RC-PLOT expected-exit
  local out; out="$(node "$D/reality_apex.mjs" --step "$2" --max-show 0 "$D/lint_controls/$1")"; local code=$?
  local got; got=$(printf '%s\n' "$out" | awk '$1 == "RC-PLOT" { print $2 }')
  local tot; tot=$(printf '%s\n' "$out" | sed -n 's/.*plot counts: \([0-9]*\) of 64.*/\1/p')
  local others; others=$(printf '%s\n' "$out" | awk '$1 ~ /^RC-/ && $1 != "RC-PLOT" { s += $2 } END { print s + 0 }')
  if [ "$got" = "$3" ] && [ "$code" -eq "$4" ] && [ "$others" = 0 ] && [ -n "$tot" ] && [ "$tot" -le 64 ]; then
    echo "  ok   $1 --step $2 RC-PLOT: $got finding(s), exit $code, $tot plot counts (expected $3, exit $4, <= 64)"
  else
    echo "  FAIL $1 --step $2 RC-PLOT: $got finding(s), exit $code, other findings $others, plot counts $tot (expected $3, exit $4, 0, <= 64)"; rc=1
  fi
}
echo "reality cap self-test (lint_controls/reality_parity43.pine and reality_parity42.pine)"
pcheck reality_parity43.pine 12 1 1; pcheck reality_parity42.pine 12 0 0; pcheck reality_parity42.pine 11 1 1
[ $rc -eq 0 ] && echo "LINT SELF-TEST: PASS" || echo "LINT SELF-TEST: FAIL"
exit $rc
