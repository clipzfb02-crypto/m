# E12 R10 red-team checks (2026-12-03, second pass 2026-12-04)

Report section: `apex/research/experiments/E12_tradeability.md`, "Red-team verification (R10)". Outputs: `../results/r10/`.
Python: `$SP/venv_E12_tradeability` (numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, numba 0.68.1). Pine: `apex/validation/pine/`
(pinets 0.13.1, pinescript-v6-validator 0.4.3) and `$SP/tools/parse_one.py` (pynescript).

| Script | What it checks | Output |
|---|---|---|
| `r10_rerun.sh SCRATCH` | Full E12 pipeline in a scratch copy (QC, Parts 1-4, A10, diagnosis, tables), then byte-compares every result file and array-compares every trade file | `rerun.txt` |
| `r10_npz_compare.py A B` | Array-by-array comparison of two `out/p3` folders (used by `r10_rerun.sh`) | - |
| `r10_indep_nql.py 5min\|15min\|1h` | Independent re-implementation of A5/A7 from the pre-registration text (own loader, ATR, pivots, stops, DOL targets, P0 grid, bracket engine, m_h, TQ terciles); compares trades and d_net with E12 | `indep_nql.txt` |
| `r10_counts.py` | Recounts every H3a-H3d verdict from `p3_cells.csv`, also by unique price series × TF; checks the B2 prose ranges against `p2_all.csv` | `counts.txt` |
| `r10_gaps.py` | NQ weekend gaps NQL vs CME 1h on overlapping weekends; gap-through per position vs per weekend; year profile | `gaps.txt` |
| `r10_events.py` | Event stop slippage: E12's upper bound vs a 1m-resolution lower bound; per-day hit rate; NFP actual-date sensitivity (dates recalled by the reviewer, unverified) | `events.txt` |
| `r10_pine.sh ORIGINAL.pine WORKDIR` | M22 sketch: validator, whole-file pynescript parse, PineTS run on NQ 5m, parity with E12 Python, prefix and live repaint tests (original vs revised) | `pine.txt` |
| `r10_pine_parity.py`, `r10_dbg_append.pine`, `r10_pinets_inputs.json` | Helpers for `r10_pine.sh` (debug plots of globals; a test event list whose dates only exercise the window logic) | - |

**Second pass (2026-12-04, prefix `r10c_`).** Outputs `../results/r10/r10c_*.txt`. The full re-run used `r10_rerun.sh` again (`r10c_rerun.txt`).

| Script | What it checks | Output |
|---|---|---|
| `r10c_indep.py CELL ...` | Independent re-implementation without `e12lib` (own loaders, A6 roll guard, D1 in-out guard, ATR, pivots, stops, DOL targets, engine, m_h, TQ, CRR, MBB) on cells the first pass did not cover: NQ 1m, ES/MES 15m, BTC 1h, A10 NQ/MNQ 1m/5m/15m, CMR for NQ 1m / ES 1m / BTC 1h | `r10c_indep.txt` |
| `r10c_prefix.py` | Look-ahead test: 21 decision-time features (`base_features` + E2 C1/C2 states and sweep flags) on 7 datasets, full series vs truncated prefixes | `r10c_prefix.txt` |
| `r10c_counts.py` | Recount of H3a-H3e, BH, A10 and the B2 prose ranges (R10's own code) | `r10c_counts.txt` |
| `r10c_part4.py` | Independent Part 4: weekend gap-through per position and per weekend, FOMC / first-Friday TR ratios, hit rates, release-minute breaches, CME 1m timestamp alignment | `r10c_part4.txt` |
| `r10c_sens.py` | How much each H3a sensitivity perturbs the trades (stop-first exits changed, complete-only share, repaired-guard trades, cost-scenario shifts) | `r10c_sens.txt` |
| `r10c_rho.py` | ρ(TQ, CRR) on all 25 cells including the micros | `r10c_rho.txt` |
| `r10c_a10tq.py` | A10 "TQ for the record": full-sample EM (E12) vs EM from pre-cut windows vs the 1.4 prior | `r10c_a10tq.txt` |
| `r10c_pine_symbols.sh BEFORE.pine WORKDIR` | M22 sketch before/after the 2026-12-04 fixes on BTC, EURUSD (Manual), a stock with root CL, a EUREX futures symbol, CME CL; tier-F and stale-list event logic on NQ 5m. Helpers: `r10c_pine_summ.py`, `r10c_dbg_before.pine`, `r10c_dbg_after.pine`, `r10c_sym_*.json` | `r10c_pine_symbols.txt` |
| `r10_pine.sh` (re-run) | Validator, pynescript, PineTS parity, prefix and live tests: the 2026-12-03 sketch (identical output to `pine.txt`) and the fixed sketch | `r10c_pine.txt` |

**Third pass (2026-12-04 evening, prefix `r10d_`).** Outputs `../results/r10/r10d_*.txt`. This pass wrote the report's final section "Red-team verification (R10)". It re-ran `r10_rerun.sh` (`r10d_rerun.txt`), `r10c_prefix.py` (`r10d_prefix.txt`), `r10c_pine_symbols.sh` (`r10d_pine_symbols.txt`), `r10c_rho.py`, `r10c_a10tq.py`, `r10_events.py` and `r10_gaps.py`; their outputs were identical to the earlier files.

| Script | What it checks | Output |
|---|---|---|
| `r10d_indep.py` | Independent re-implementation from the pre-registration text (no `e12lib`/`e2features`/`apexstats`; plain Python loops; own bootstrap) on P0 cells no earlier pass covered: CL 15m C1M, RTY 5m C1M, ES 1h C1H; plus CMR_MFE (H = 12, BASE) for CL 1m, RTY 5m, ES 1h, GC 15m | `r10d_indep.txt` |
| `r10d_counts.py` | Recount of every B0 verdict count, the sensitivities, BH, H3b-H3d, ρ(TQ, CRR), A10 and the "unique price series" count | `r10d_counts.txt` |
| `r10d_events.py` | Own NQL loader: FOMC and first-Friday TR ratios; weekend gap-through of the 1h stop per position and per weekend (C1H NQ/ES/YM/RTY) with `r10d_indep` features | `r10d_events.txt` |
| `r10_pine.sh` (re-run on the fixed sketch) | Validator, whole-file pynescript, PineTS parity (break flag now 720/720), prefix and live tests after the third-pass fix (halt boundary: `time_close > haltToday`) | `r10d_pine.txt` |
