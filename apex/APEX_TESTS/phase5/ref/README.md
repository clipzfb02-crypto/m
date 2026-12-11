# Python parity references (BUILD_PLAN process rule 6)

A test-support agent, never touching `apex/APEX_ULTIMATE.pine`, prepares here the independent Python references
that a later step's behavioural acceptance compares against. The list below is the one in BUILD_PLAN §3
("Parallel work that never touches the `.pine`"), plus the references named in the S3, S4 and S10 cards; the step
card is authoritative for what each comparison checks.

"Ready" means the script, its usage card and its tests are committed here and an independent verifier (BUILD_PLAN
process rule 6: a second agent with its own implementation, never the `.pine`) has signed it off; the verdict and
the verification commit are given. `pass_with_fixes`: the verifier found the reference correct after small fixes,
which it made and recorded in the card's "Independent verification" section (residual notes there too). A step
whose reference is missing or failed verification would be listed as "NOT READY: <reason>"; there is none.

| Step | Reference (as named in BUILD_PLAN) | Ready (file + usage card + verifier verdict) |
|---|---|---|
| S3 | Python RMA reference for `atr14`, `atr100`, `lvr` built on `apexdata.py` (S3 card) | `ref_s3_atr.py` + `ref_s3_atr.md` · verified **pass_with_fixes** (6d9ed36; card §9) |
| S4 | Python session-aggregated D/W/M highs and lows, data-lab files, `--agg session` (S4 card) | `ref_s4_htf_levels.py` + `ref_s4_htf_levels.md` · verified **pass_with_fixes** (5d20e64; card §8) |
| S5 | E7 | `ref_s5_structure.py` + `ref_s5_structure.md` · verified **pass_with_fixes** (2d4c309; card §8) |
| S6 | E8 | `ref_s6_sessions.py` + `ref_s6_sessions.md` · verified **pass_with_fixes** (c76de91; card §8) |
| S9 | E4 / E1 | `ref_s9_vol.py` + `ref_s9_vol.md` · verified **pass_with_fixes** (89b7943; card header) |
| S10 | Python formulas for `pPrior` (E3 B.7 and p₀) (S10 card) | `ref_s10_prior.py` + `ref_s10_prior.md` · verified **pass_with_fixes** (ba3a80d; card §9) |
| S11 | E1 | `ref_s11_cone.py` + `ref_s11_cone.md` · verified **pass_with_fixes** (b5327c8; card §9) |
| S12 | probe brute force | `ref_s12_calib.py` + `ref_s12_calib.md` · verified **pass_with_fixes** (1f7ea01; card §6) |
| S13 | E12 | `ref_s13_risk.py` + `ref_s13_risk.md` · verified **pass_with_fixes** (c5d75f5; card §10) |
| S15 | O7 re-simulation | `ref_s15_o7.py` + `ref_s15_o7.md` · verified **pass_with_fixes** (066ec6f; card §9) |

Each reference records its inputs' SHA-256 and the exact command that produced it. Python runs use the venv named
in the Phase 5 task (`apexvenv` in the session scratchpad) with `python -I`.

## How to use (shared layer: `refcommon.py`, `compare_pinets.py`)

Every reference here is a script `ref_sK_<name>.py` that imports `refcommon` and follows four steps.

1. **Load** the bars PineTS sees. `refcommon.load(src, bars=None, skip=None)` takes the same `--data/--bars/--skip`
   as `run_pinets.mjs` (`src` = a data-lab id `"NQ_1h"`, `("NQ", "1h")` or a path; `--bars` is an END row index
   into the file, as in the harness). Row i of the DataFrame is Pine `bar_index` i; columns `time` (epoch ms, bar
   open, UTC), `open`, `high`, `low`, `close`, `volume`; `df.attrs["input"]` holds the file's SHA-256 and the
   selection. The parser mirrors the harness line by line (tests check it against the harness's own code).
2. **Compute** with numpy arrays and the Pine-exact helpers: `tr`, `atr`, `rma`, `sma`, `highest`, `lowest`,
   `percentrank`, plus the na rules `na`, `nz`, `fixnan`, `shift`, `pine_max`, `pine_min`, `round9`, `cmp9`. Each
   docstring cites the docs-mirror entry it follows; every choice the docs leave open is a parameter marked
   DOCS-SILENT, with its default and evidence. Write formulas from ARCH and APEX_MATHEMATICS, never from the `.pine`.
3. **Write** `refcommon.write_outputs(out, "out/ref_sK_<name>.csv.gz", meta)`: `out` has `time` plus one column
   per compared series; `meta` carries `{"input": df.attrs["input"], "step": "SK", "params": {...}}` and, when a
   column has a declared warm-up, `"warmup": {column: first_bar}`. The sidecar `out/ref_sK_<name>.meta.json` adds
   the output SHA-256, the exact command line, git HEAD and the python/numpy/pandas versions. `out/` is
   git-ignored: commit the script and its card, never the data.
4. **Compare** with the PineTS run on the same data and selection:

   ```bash
   SP=<session scratchpad>; PY="$SP/apexvenv/bin/python -I"; R=apex/APEX_TESTS/phase5/ref
   $PY $R/ref_s3_atr.py --data NQ_1h --bars 900 --skip 150            # -> $R/out/ref_s3_atr.csv.gz (+ .meta.json)
   node apex/validation/pine/run_pinets.mjs --script <script.pine> --data apex/validation/data/NQ_1h.csv.gz \
        --tf 60 --symbol NQ --agg session --bars 900 --skip 150 --out $R/out/s3_pinets.json
   $PY $R/compare_pinets.py --pinets $R/out/s3_pinets.json --ref $R/out/ref_s3_atr.csv.gz \
        --map "atr14=atr14" --map "atr100=atr100" --map "lvr=lvr" --warmup 100 --report $R/out/s3_compare.md
   ```

   (`ref_s3_atr.py` and the plot titles are illustrative.) Bars are aligned by bar-open time. Floats pass when
   `|x_P − x_R| ≤ 1e-9 · max(1, |x_R|)` and na equals na (VALIDATION_PLAN §1.2); list integer, state and price
   columns under `--exact`. Value mismatches and na mismatches are counted separately, the first 20 are printed,
   and the exit code is 0 (match), 1 (any mismatch) or 2 (cannot compare: a plot or column is missing, or the
   sidecar's input SHA-256 or `--skip` differs from the PineTS run). The same check is a library call:
   `compare_pinets.compare(pinets_json, ref_csv_gz, [("atr14", "atr14")], warmup=100)`.

Self-tests: `$SP/apexvenv/bin/python -I apex/APEX_TESTS/phase5/ref/tests/test_refcommon.py` (about a minute;
the harness cross-checks and the PineTS probe `tests/fixtures/ta_probe.pine` need `node` on PATH and are skipped
without it).

**Where PineTS 0.13.1 differs from the docs** (measured on `tests/fixtures/ta_probe.pine`, NQ 1h, 750 bars). A
reference follows the docs; when a comparison hits one of these it is a named PineTS divergence (VALIDATION_PLAN
§1.2 class (c)), and the alternative parameter reproduces PineTS for triage.

| Built-in | refcommon default (docs) | PineTS 0.13.1 | alternative |
|---|---|---|---|
| `ta.tr` without argument | `ta.tr(false)`: na on bar 0 | `high − low` on bar 0 | write `ta.tr(true)`; `tr(..., handle_na=True)` |
| `ta.percentrank` with na in the window | na (current value or any of the `length` previous ones na) | na counts as "not ≤", na current value gives 0, values from `bar_index = length` | `na_rule="pinets"`; for `percentrank(A, 500)` PineTS has values on bars 500-512, the docs (MATHEMATICS F-16) from bar 513: declare warm-up 513 |
| `ta.rma` on an na source bar | na, state kept | same | `na_bar="hold"` (E4's convention) |
| `ta.sma` on an na source bar | previous mean (window unchanged) | same | `na_bar="na"` |
| `ta.highest`/`ta.lowest` with na in the window | the last `length` non-na values | same | `window="bars"` |
| every `ta.*` output | full double | rounded to 10 decimals | absorbed by the 1e-9 · max(1, \|x\|) tolerance |

Not in the shared layer, by design: HTF session aggregation (`--agg session` D/W/M bars belong to the S4
reference) and pivots (`ta.pivothigh/low`'s tie rule is undocumented, C-23; the leftmost-wins F-08 pivot belongs
to the E7/S5 reference).

**Rule: each ready reference has a usage card `ref_sK_*.md` next to it** (`ref_s3_atr.py` → `ref_s3_atr.md`). The
card states what the reference computes and from which ARCH/MATHEMATICS items, the exact command that produces
its output, the input files with their SHA-256, the output columns and the Pine plot each maps to, the warm-up,
the `--exact` columns, and every known difference: from the docs (DOCS-SILENT choices), from PineTS (table
above), and from the experiment code it was checked against (where ARCH and the experiment differ, ARCH wins and
the card says so).
