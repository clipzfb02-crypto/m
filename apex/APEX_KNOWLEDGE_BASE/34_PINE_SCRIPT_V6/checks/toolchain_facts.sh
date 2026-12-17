#!/usr/bin/env bash
# toolchain_facts.sh: read-only facts about the Pine v6 build toolchain that PINE_SCRIPT_V6.md cites.
#
#   1. The lint schedule (switch-on steps) stated in the header of apex/APEX_TESTS/phase5/lint_apex.sh.
#   2. The expected finding counts that lint_selftest.sh fixes for its bad controls.
#   3. A run of lint_selftest.sh itself (it lints only the files in lint_controls/ and writes nothing).
#   4. The snapshot list and, for the live file, its line count, SHA-256, version pragma and raw call counts.
#      The live file is edited by the build workflow, so item 4 is a reading at the time of the run, not a constant.
#
# Run from the repository root:
#   bash apex/APEX_KNOWLEDGE_BASE/34_PINE_SCRIPT_V6/checks/toolchain_facts.sh
# Nothing here edits apex/APEX_ULTIMATE.pine, apex/APEX_TESTS/phase5/** or indicators/dol_engine.pine.
set -u
P5=apex/APEX_TESTS/phase5
PINE=apex/APEX_ULTIMATE.pine

echo "== 1. lint schedule (lint_apex.sh header)"
sed -n '/^#   *L-PCT, L-LBI/,/^#   *L-BIX/p' "$P5/lint_apex.sh"

echo "== 2. expected counts on the bad controls (lint_selftest.sh)"
grep -E '^declare -A (BAD|RBAD)=' "$P5/lint_selftest.sh"

echo "== 3. lint self-test run"
bash "$P5/lint_selftest.sh" 2>&1 | tail -n 3

echo "== 4. snapshots and the live file (reading at $(date -u +%Y-%m-%dT%H:%M:%SZ))"
ls "$P5/snapshots" | sort -V | tr '\n' ' '; echo
echo "lines:   $(wc -l < "$PINE")"
echo "sha256:  $(sha256sum "$PINE" | cut -c1-16)…"
echo "pragma:  $(grep -m1 -E '^//@version=' "$PINE")"
# Raw text counts (comments are stripped first; a count is a reading of the text, not the lint's statement-level count).
code=$(sed -E 's#//.*$##' "$PINE")
echo "request.security( calls (raw):           $(grep -oE 'request\.security\(' <<<"$code" | wc -l)"
echo "request.security_lower_tf( calls (raw):  $(grep -oE 'request\.security_lower_tf\(' <<<"$code" | wc -l)"
echo "lookahead_on mentions (raw):            $(grep -oE 'barmerge\.lookahead_on' <<<"$code" | wc -l)"
echo "lookahead_off mentions (raw):           $(grep -oE 'barmerge\.lookahead_off' <<<"$code" | wc -l)"
echo "varip declarations (raw):               $(grep -cE '(^|[^A-Za-z_])varip ' <<<"$code")"
echo "last_bar_index mentions (raw):          $(grep -oE 'last_bar_index' <<<"$code" | wc -l)"
# One count per line holding a plot( call whose arguments contain "PARITY". The older pattern plot\([^)]*"PARITY
# missed the 4 calls whose first argument itself contains ")" and printed 27 instead of 31.
echo "PARITY plot titles (raw):               $(grep -cE '(^|[^A-Za-z_.])plot\(.*"PARITY' <<<"$code")"
