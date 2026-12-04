#!/usr/bin/env bash
# S0 behavioural acceptance (BUILD_PLAN S0), run by step_gate.sh 0 from the repository root.
#   B1 every plot, alert event and end-state drawing count of S0 on NQ 1h equals the v2 run of
#      indicators/dol_engine.pine bar for bar (OFFLINE_TOOLCHAIN §4.1 command; same data, inputs, aggregation);
#   B2 the validator result equals v2's (0 errors, 2 warnings, same findings);
#   B3 apart from the header comment and the indicator() declaration, the file is byte-identical to v2;
#   B4 the PineTS construct probe (probes/p_constructs.pine) runs; its verdicts and the enum/string decision
#      are printed for STEP_LOG.md.
set -u
P5=apex/APEX_TESTS/phase5; OUT=$P5/out; VP=apex/validation/pine; V2=indicators/dol_engine.pine; PINE=apex/APEX_ULTIMATE.pine
rc=0

echo "B1 · S0 vs v2 on NQ 1h (run_pinets.mjs --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session)"
want=$(node -e "process.stdout.write(require('crypto').createHash('sha256').update(require('fs').readFileSync('$PINE','utf8')).digest('hex'))")
have=$( [ -f $OUT/S0_NQ60.json ] && node -e "process.stdout.write(require('./$OUT/S0_NQ60.json').meta.script_sha256)" || echo none)
if [ "$want" != "$have" ]; then
  echo "  (no G4 NQ run of the current file in $OUT; running it)"
  node $VP/run_pinets.mjs --script $PINE --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --out $OUT/S0_NQ60.json > /dev/null || rc=1
fi
node $VP/run_pinets.mjs --script $V2 --data apex/validation/data/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --out $OUT/v2_NQ60.json | head -3 | sed 's/^/  v2 | /'
node $P5/compare_runs.mjs --ref $OUT/v2_NQ60.json --test $OUT/S0_NQ60.json --alerts --drawings | sed 's/^/  /'
[ ${PIPESTATUS[0]} -eq 0 ] && echo "B1: PASS" || { echo "B1: FAIL"; rc=1; }

echo "B2 · validator result equals v2's"
node $VP/validate.cjs --json $OUT/S0_val_v2.json --quiet $V2 > /dev/null
node $VP/validate.cjs --json $OUT/S0_val_s0.json --quiet $PINE > /dev/null
node -e '
const a = require(process.argv[1]).reports[0], b = require(process.argv[2]).reports[0];
const sig = (r) => JSON.stringify({ v: r.validator, l: r.lints, f: r.findings.map(x => [x.source, x.checkId, x.severity, String(x.message).replace(/\d+/g, "#"), x.code]) });
console.log(`  v2: ${a.validator.errors} errors, ${a.validator.warnings} warnings, ${a.validator.info} info; lints ${a.lints.errors}/${a.lints.warnings}/${a.lints.info}`);
console.log(`  S0: ${b.validator.errors} errors, ${b.validator.warnings} warnings, ${b.validator.info} info; lints ${b.lints.errors}/${b.lints.warnings}/${b.lints.info}`);
const ok = sig(a) === sig(b) && b.validator.errors === 0 && b.validator.warnings === 2;
const lines = (r) => r.findings.map(x => x.line);
console.log(`  finding lines v2 ${JSON.stringify(lines(a))} vs S0 ${JSON.stringify(lines(b))}`);
console.log(ok ? "B2: PASS (same findings; line numbers, also inside messages, are normalised: the header grew)" : "B2: FAIL");
process.exit(ok ? 0 : 1);' "$(pwd)/$OUT/S0_val_v2.json" "$(pwd)/$OUT/S0_val_s0.json" || rc=1

echo "B3 · body byte-identical to v2 after the indicator() declaration"
n2=$(grep -n '^indicator(' $V2 | head -1 | cut -d: -f1); n0=$(grep -n '^indicator(' $PINE | head -1 | cut -d: -f1)
if cmp -s <(tail -n +$((n2 + 2)) $V2) <(tail -n +$((n0 + 2)) $PINE); then
  echo "  lines after the 2-line indicator() call: identical ($(tail -n +$((n0 + 2)) $PINE | wc -l) lines; v2 from L$((n2 + 2)), S0 from L$((n0 + 2)))"
  echo "  indicator() in S0: $(sed -n "${n0},$((n0 + 1))p" $PINE | tr -s ' ' | tr '\n' ' ')"
  echo "B3: PASS"
else echo "B3: FAIL (the body differs from v2)"; rc=1; fi

echo "B4 · PineTS construct probe ($P5/probes/p_constructs.pine)"
node $P5/probes/check_p_constructs.mjs --out $OUT/S0_probe.json | sed 's/^/  /'
[ ${PIPESTATUS[0]} -eq 0 ] && echo "B4: PASS (probe ran; verdicts above)" || { echo "B4: FAIL"; rc=1; }
exit $rc
