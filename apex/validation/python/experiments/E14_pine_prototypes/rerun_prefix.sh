#!/bin/bash
# E14: re-run every prefix (no-repaint) test, the harness self-test and the leak control with the CURRENT harness,
# into out/rerun_prefix/, so the verdicts can be compared with the originals in out/prefix/ (which were produced while
# another agent was still editing apex/validation/pine/*.mjs). Same data, same cuts, same inputs as the originals.
set -u
E=$(cd "$(dirname "$0")" && pwd)
SP=${SP:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}
PINE=$E/../../../pine
PROTO=$E/../../../../research/prototypes
NQ=$SP/brief/study/amt_data/cme/NQ/NQ_1h_20250321_20260415.csv
ES=$SP/brief/study/amt_data/cme/ES/ES_1h_20250321_20260415.csv
O=$E/out/rerun_prefix
mkdir -p "$O"
cd "$PINE" || exit 1
{ echo "harness sha256:"; sha256sum repaint_test.mjs run_pinets.mjs validate.cjs; echo "started $(date -u +%FT%TZ)"; } > "$O/harness.txt"
R() { local name=$1; shift; nice -n 10 node repaint_test.mjs "$@" --out "$O/$name.json" > "$O/$name.txt" 2>&1; echo "$name: $(tail -1 "$O/$name.txt")"; }
R selftest_nq60 --self-test --data "$NQ" --tf 60 --symbol NQ
R P2_residual_quantiles --script "$PROTO/P2_residual_quantiles.pine" --data "$NQ" --tf 60 --symbol NQ --mode prefix --cuts -500,-250,-13
R P3_online_calibration --script "$PROTO/P3_online_calibration.pine" --data "$NQ" --tf 60 --symbol NQ --mode prefix --cuts -500,-250,-13
R P4_regime_hysteresis --script "$PROTO/P4_regime_hysteresis.pine" --data "$NQ" --tf 60 --symbol NQ --mode prefix --cuts -500,-250,-13
R P5_signal_alerts --script "$PROTO/P5_signal_alerts.pine" --data "$NQ" --tf 60 --symbol NQ --mode prefix --cuts -500,-250,-13 --alerts
R P5_signal_alerts_fast --script "$PROTO/P5_signal_alerts.pine" --data "$NQ" --tf 60 --symbol NQ --mode prefix --cuts -500,-250,-13 --alerts --inputs '{"Mode":"FAST"}'
R P6_safe_htf --script "$PROTO/P6_safe_htf.pine" --data "$NQ" --tf 60 --symbol NQ --mode prefix --cuts -500,-250,-13 --symbol-data "ES=$ES@60"
R P6_safe_htf_240_sec --script "$PROTO/P6_safe_htf.pine" --data "$NQ" --tf 60 --symbol NQ --mode prefix --cuts -500,-250,-13 --symbol-data "ES=$ES@60" --display-offsets --inputs '{"Higher timeframe":"240","New-period detection":"HTF time change"}'
R control_P6_leak --script "$E/controls/ctl_leak.pine" --data "$NQ" --tf 60 --symbol NQ --mode prefix --cuts -500,-250,-13 --symbol-data "ES=$ES@60"
echo "finished $(date -u +%FT%TZ)" >> "$O/harness.txt"
