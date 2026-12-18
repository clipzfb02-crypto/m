#!/usr/bin/env bash
# audit_status.sh: what the final audit can find today. Read-only; it decides nothing and passes nothing.
#
#   1. Spec Part XXIX deliverables (APEX_INFINITY_SPEC §37): EXISTS or MISSING at their apex/ paths.
#   2. The Phase 6 result files VALIDATION_PLAN §7 names: EXISTS or MISSING.
#   3. The VALIDATION_PLAN freeze: the stored hash in apex/APEX_TESTS/phase6/prereg.sha256 against the file's
#      frozen prefix (every line up to and including the "*End of VALIDATION_PLAN.md" line; the "## Deviations"
#      appendix after it was added after the freeze).
#   4. The Phase 5 position: the snapshots present and the last "## S<k> gate" heading in STEP_LOG.md.
#
# Run from the repository root:
#   bash apex/APEX_KNOWLEDGE_BASE/39_FINAL_AUDIT/checks/audit_status.sh
set -u
A=apex
echo "== 1. Part XXIX deliverables (reading at $(date -u +%Y-%m-%dT%H:%M:%SZ))"
for f in APEX_ULTIMATE.pine APEX_ARCHITECTURE.md APEX_MATHEMATICS.md APEX_FEATURE_REGISTRY.md \
         APEX_DOL_SPECIFICATION.md APEX_FORECASTING_SPECIFICATION.md APEX_STATISTICAL_VALIDATION.md \
         APEX_REPAINT_AUDIT.md APEX_PERFORMANCE_REPORT.md APEX_DATA_LIMITATIONS.md APEX_USER_GUIDE.md \
         APEX_CHANGELOG.md APEX_KNOWLEDGE_BASE APEX_TESTS; do
  if [ -e "$A/$f" ]; then echo "  EXISTS  $A/$f"; else echo "  MISSING $A/$f"; fi
done

echo "== 2. Phase 6 result files (VALIDATION_PLAN §7)"
for f in APEX_TESTS/phase6/prereg.sha256 APEX_TESTS/phase6/DATA_TOUCH.md APEX_TESTS/phase6/check_apex.py \
         APEX_TESTS/phase6/RESULTS.md APEX_TESTS/phase6/REDTEAM_60.md APEX_TESTS/phase6/FAILURES.md \
         APEX_TESTS/phase5/RC_RESULTS.md validation/stress/contracts/apex.json validation/stress/probes/apex_probe.pine; do
  if [ -e "$A/$f" ]; then echo "  EXISTS  $A/$f"; else echo "  MISSING $A/$f"; fi
done

echo "== 3. VALIDATION_PLAN freeze"
VP=$A/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md
stored=$(head -n1 $A/APEX_TESTS/phase6/prereg.sha256 | cut -d' ' -f1)
n=$(grep -n -m1 '^\*End of VALIDATION_PLAN.md' "$VP" | cut -d: -f1)
prefix=$(head -n "$n" "$VP" | sha256sum | cut -d' ' -f1)
echo "  stored:          ${stored:0:8}…${stored: -5}"
echo "  prefix (1..$n): ${prefix:0:8}…${prefix: -5}"
[ "$stored" = "$prefix" ] && echo "  frozen prefix: MATCH" || echo "  frozen prefix: DIFF"

echo "== 4. Phase 5 position"
ls $A/APEX_TESTS/phase5/snapshots | sort -V | tr '\n' ' '; echo
grep -E '^## S[0-9]+ gate' $A/APEX_TESTS/phase5/STEP_LOG.md | tail -n 1
