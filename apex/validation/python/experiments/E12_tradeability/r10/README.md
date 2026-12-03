# E12 R10 red-team checks (2026-12-03)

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
