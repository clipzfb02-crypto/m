# VP-0c and VP-0d · harness controls (Phase 6 pre-flight)

- **Plan:** `apex/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md` §3.0, rows VP-0c and VP-0d. The plan was not edited. Its SHA-256 at run time was `95f9b2da…a47f3`, equal to the frozen hash in `prereg.sha256` (frozen 2026-12-04T09:18:53Z).
- **What these controls test:** the harness, not APEX. Each control feeds the harness inputs whose correct verdict is known (constructs known to be good and known to be bad) and checks that it returns that verdict. A harness that has never failed on a known-bad input proves nothing (OFFLINE_TOOLCHAIN.md, "OT", §4.3 rule 7).
- **Nothing about APEX was computed or read.** No APEX output was produced, and none of the pre-registered statistics (P6-M1, M2, M3, P1, F1, B1, R1, S1, VP-D) was computed. `APEX_ULTIMATE.pine`, `apex/APEX_TESTS/phase5/snapshots/` and `indicators/dol_engine.pine` were not opened. The scripts under test are the harness's own built-in controls and the stress suite's toy Python models.
- **Run:** 2026-12-04, 09:20-09:30 UTC, at repository HEAD `6a62e59` (the harness files are unchanged since the freeze commit `a711092`; see "Environment").

## Verdict

| Control | Pass rule (plan §3.0) | Result |
|---|---|---|
| VP-0c, NQ 1h | 12/12 | **PASS 12/12** |
| VP-0c, GC 1h | 12/12 | **PASS 12/12** |
| VP-0c, ES 5m | 12/12 | **PASS 12/12** |
| VP-0c, BTC 1h | 12/12 | **PASS 12/12** |
| VP-0d | all 13 planted defects detected; the clean model passes C1, C2, C4-C8 | **PASS**: 13/13 detected; the clean model passes C1, C2, C4, C5, C6, C7 and C8 |
| Supplementary, not pre-registered: ES 1h with real 5-minute ticks | 12/12 | **PASS 12/12** |

**VP-0c: PASS** (12/12 on all four datasets, 48/48 assertions). **VP-0d: PASS.**

No control failed, so nothing is voided: T4-T7 (VP-R1, VP-R2, VP-R3 and VP-R4) keep their validity on the four VP-0c datasets, subject to the scope conditions in §1.5. No harness file was edited.

---

## 1. VP-0c · repaint harness controls (`repaint_test.mjs --self-test --with-live`, OT T3)

### 1.1 What the self-test asserts

The harness embeds a control script (`CONTROL_SRC` in `repaint_test.mjs`) with seven plots:

| Plot | Construct | Expected verdict |
|---|---|---|
| `safeHTF` | `request.security("D", high[1], lookahead_on)` | passes prefix, start and live |
| `leakHTF` | `request.security("D", high, lookahead_on)` (future leak) | flagged by prefix and live |
| `offHTF` | `request.security("D", high)`, i.e. `lookahead_off` (realtime repaint) | flagged by prefix and live |
| `lastPH` | last `ta.pivothigh(5, 5)` value, late-confirmed | passes prefix and live |
| `winDep` | SMA only where `bar_index >= last_bar_index - 300` (reload dependence) | flagged by prefix |
| `backHi` | 11-bar high plotted with `offset = -5` (back-dated) | flagged by prefix |
| `cumUp` | cumulative counter from the chart's first bar | flagged by start |

The 12 assertions: prefix passes `safeHTF` and `lastPH`; prefix flags `leakHTF`, `offHTF`, `winDep` and `backHi`; start passes `safeHTF` and flags `cumUp`; live passes `safeHTF` and `lastPH`; live flags `offHTF` and `leakHTF`. The settings are the harness defaults: 6 prefix cuts spread over the last 500 bars, start offsets 250 and 500, and 24 live bars × 3 synthetic ticks after a 600-bar window. Tolerance is 1e-9 relative. Plots are compared where the chart displays them (offset applied).

### 1.2 Commands

From `apex/validation/pine/`. The wrapper `apex/APEX_TESTS/phase6/vp0/run_vp0_controls.sh` runs the same commands. BTC ran alongside the NQ → GC → ES chain.

```bash
nice -n 5 node repaint_test.mjs --self-test --with-live --data ../data/NQ_1h.csv.gz  --tf 60 --symbol NQ  --out out/vp0c/selftest_NQ_1h.json
nice -n 5 node repaint_test.mjs --self-test --with-live --data ../data/GC_1h.csv.gz  --tf 60 --symbol GC  --out out/vp0c/selftest_GC_1h.json
nice -n 5 node repaint_test.mjs --self-test --with-live --data ../data/ES_5m.csv.gz  --tf 5  --symbol ES  --out out/vp0c/selftest_ES_5m.json
nice -n 5 node repaint_test.mjs --self-test --with-live --data ../data/BTC_1h.csv.gz --tf 60 --symbol BTC --out out/vp0c/selftest_BTC_1h.json
# supplementary (not pre-registered): the real-sub-bar tick path that T7 / VP-R4 uses on ES 1h
nice -n 10 node repaint_test.mjs --self-test --with-live --data ../data/ES_1h.csv.gz --tf 60 --symbol ES --ticks-from ../data/ES_5m.csv.gz@5 --out out/vp0c/supp_selftest_ES_1h_ticks5m.json
# condensed record
python3 -I ../../APEX_TESTS/phase6/vp0/summarize_vp0.py      # -> apex/APEX_TESTS/phase6/vp0/vp0_summary.json
```

The raw reports and logs are in `apex/validation/pine/out/vp0c/`, which is git-ignored. Their SHA-256 values are in `vp0_summary.json`.

### 1.3 Inputs

| Dataset | File (data lab) | SHA-256 of the `.csv.gz` (= `meta.data_sha256`) | SHA-256 of the decompressed CSV | Bars | Span (UTC bar open) | Aggregation |
|---|---|---|---|---|---|---|
| NQ 1h | `NQ_1h.csv.gz` | `d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74` | `f1e9188e89fe9206ef88ccd9e5bda68b7d26bf83a81b2e01d5d4907459d6d546` | 6,271 | 2025-03-21 17:00 → 2026-04-15 22:00 | session |
| GC 1h | `GC_1h.csv.gz` | `1e387c37064745ce2b9c5f122d0445615d40d194254cbfac9311944cae5a38ce` | `605b98257ac42c98dac28888db87dcfbb295fb4f777ed9f2b285e4871d781303` | 1,087 | 2026-01-20 14:00 → 2026-03-26 20:00 | session |
| ES 5m | `ES_5m.csv.gz` | `f3d575147e4e7d9dd588b6c9fe4543a5b782fa28e9a7d55e7073a767be9e187c` | `52780ef4466ab1020ca9545869cd5d12daca3cfbf2f8c32ee40d1023f41c7a42` | 16,786 | 2026-01-20 15:55 → 2026-04-15 23:25 | session |
| BTC 1h | `BTC_1h.csv.gz` | `3167d04c12a79065e62ad779b18f12b4f19e9afb6f04f161a47489e615acf38f` | `e8fad034fd44801e3c8266fee722eae8286a4f330c831c6781879ea6e08388f8` | 130,206 | 2012-01-01 00:00 → 2026-11-29 03:00 | grid (24×7) |
| ES 1h (supplementary) | `ES_1h.csv.gz`; ticks from `ES_5m.csv.gz` (above) | `fd429eb86a1b5dac8ca2f81008aa9f4b93adf25345b05c9f5cc440fe52fbbc21` | `7930a44d4ab6e7b646849f8cf0dc708152e84e6d3927d43a244971b4bab087b3` | 6,270 | 2025-03-21 17:00 → 2026-04-15 22:00 | session |

**GC 1h is not the file OT §4.3 used.** OT's GC 1h self-test ran on the vendor 1h file (6,067 bars). DATA_CATALOG §5.3 excludes that file under rule (a) because 12.9% of its bars come from the wrong contract month; it is kept as `GC_1h_vendor.csv.gz`. The data lab's `GC_1h.csv.gz` is rebuilt from the cleaned 1m series, and its tail from 2026-03-26 22:00 UTC is removed under rule (b) (§5.4). That leaves 1,087 bars. All of the self-test's windows still fit: cuts at N−500 and later, starts at 250 and 500, and the live window [463, 1063). The control is therefore valid for this file, but it says nothing about the vendor file.

### 1.4 Results

| Dataset | Assertions | Prefix `leakHTF` mismatches at the 6 cuts | Prefix `offHTF` | Prefix `winDep` | Prefix `backHi` | Prefix `safeHTF` / `lastPH` (sum over cuts) | Start `cumUp` agreement % (skip 250 / 500) | Start `safeHTF` % | Live confirmed mismatches `safeHTF` / `lastPH` / `offHTF` / `leakHTF` (of 24) | Live churn on `lastPH` | Wall (loaded machine) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| NQ 1h | **12/12** | 1, 0, 0, 4, 0, 17 | 1 at every cut | 301, 301, 301, 243, 167, 76 | 5 at every cut | 0 / 0 | 0 / 0 | 100 / 100 | 0 / 0 / 22 / 21 | 0/72 | 58 s |
| GC 1h | **12/12** | 6, 0, 12, 10, 0, 0 | 1 at every cut | 301, 301, 301, 243, 167, 76 | 5 at every cut | 0 / 0 | 0 / 0 | 100 / 100 | 0 / 0 / 22 / 3 | 0/72 | 27 s |
| ES 5m | **12/12** | 70, 160, 237, 51, 127, 218 | 1 at every cut | 301, 301, 301, 243, 167, 76 | 5 at every cut | 0 / 0 | 0 / 0 | 100 / 100 | 0 / 0 / 22 / 13 | **2/72** | 114 s |
| BTC 1h | **12/12** | 8, 0, 7, 1, 5, 0 | 1, 1, 1, 1, 1, 0 | 301, 301, 301, 243, 167, 76 | 5 at every cut | 0 / 0 | 0 / 0 | 100 / 100 | 0 / 0 / 22 / 3 | 0/72 | 528 s |
| ES 1h + real 5m ticks (suppl.) | **12/12** | 0, 0, 0, 4, 0, 0 | 0, 1, 1, 1, 1, 1 | 301, 301, 301, 243, 167, 76 | 5 at every cut | 0 / 0 | 0 / 0 | 100 / 100 | 0 / 0 / 22 / 21 | 0/288 | 125 s |

Wall times were taken with 4 CPUs shared with other workflows (load average 9-40), so they are not performance figures.

**Reproduction of OT §4.3.** NQ 1h, ES 5m and BTC 1h used the same data as OT §4.3 (6,271, 16,786 and 130,206 bars). Their leak counts at the six cuts, live confirmed mismatches and ES 5m `lastPH` churn (2/72) equal OT's published numbers exactly, BTC included (BTC 1h: leak 8, 0, 7, 1, 5, 0; live 0 / 0 / 22 / 3; `offHTF` at 5 of 6 cuts). GC 1h cannot be compared because the file differs (§1.3).

**Cuts where a bad control is not flagged.** These are expected, and they are the reason the harness uses six cuts:
- `leakHTF` shows nothing at a cut where the forming day's high had already printed by the cut, so the leaked value equals the value seen at the cut. Each dataset still flags it at 2 or more cuts; supplementary ES 1h flags it at 1 cut.
- `offHTF` shows nothing at a cut whose last bar is the last bar of its day, because the partial day is then the complete day. This happens at ES 1h's first cut (2026-03-16 20:00 UTC = 15:00 CDT, the last hour before the 16:00 CT close), and at BTC's sixth cut (2026-11-25 23:00 UTC, the last hour of the UTC day; OT §4.3 reports the same).

### 1.5 Scope of the VP-0c pass (what it covers and what would void it)

1. **The pass covers exactly these files and this harness:**
   - the four data files above, identified by SHA-256;
   - `repaint_test.mjs` SHA-256 `15797e0e…c378fde` and `run_pinets.mjs` `90eb105c…6a2e2273`, both last changed in commit `c096979` (2026-12-03);
   - PineTS 0.13.1 and Node v22.23.5.

   A T4-T7 run that differs in any of these needs its own `--self-test --with-live` first (OT §4.3 rule 7). Examples: another GC 1h file such as the vendor file; a file filtered by `apexdata.py` exclusions (`drop_thin`, roll windows) and written out for PineTS; a harness code change; a PineTS upgrade (README: upgrade only as a controlled change).

   **The harness was edited while these controls ran.** At 09:29:00 UTC another workflow changed `repaint_test.mjs` in the working tree. The change is uncommitted and touches only the header comment: the description of the synthetic tick path, marked "[R10: header corrected to match the code]". The new SHA-256 is `621303e57dbf44032176ff52ee46eb1ada540144682ac4c4019f28e46b6653d8`.
   - All five reports ran on the committed version: `meta.script_sha256` is `15797e0e…` in every one, and Node loads the module once, at process start.
   - GC 1h was re-run under `621303e5…`. Its report is identical to the original in every field except timings and the script hash.
   - A comment-only change therefore does not void this pass. A change to any code line does.
   - Before a T4-T7 run, check the harness: `git diff c096979 -- apex/validation/pine/repaint_test.mjs apex/validation/pine/run_pinets.mjs` must touch only comments.
2. **VP-R4 runs T7 on ES 1h with `--ticks-from ES_5@5`.** ES 1h is not on the VP-0c list. The supplementary run above (12/12, with real 5-minute ticks: 288 provisional ticks, 312 executions) is the control for that dataset and tick source. It does not change the plan; it fills the gap that the "on each dataset" rule (OT T3) would otherwise leave.
3. **The controls carry no alerts.** `--self-test` runs prefix with `alerts: false`, and the control script has no `alert()` calls (0 alert events in every live run). The `--alerts` comparison (`differing_keys`, `differing_messages`) used by VP-R1/R2 and the "alert on an unconfirmed tick" count used by VP-R4 are therefore not exercised by VP-0c. Before an alert verdict is trusted, a known-bad alert construct should be shown to be flagged (see §3, item 1).
4. **The self-test runs only the `fresh` live engine.** The experimental `--live-engine stream` (var rollback) is not controlled by VP-0c and must not be used for T7 verdicts without its own control.
5. **Approximation:** the live mode is an offline approximation, not TradingView realtime or Bar Replay (OT §6). Every result here is "under PineTS 0.13.1 semantics".

---

## 2. VP-0d · stress-suite self-test (`selftest.py`)

### 2.1 What it asserts

`selftest.py` runs the Python pipeline (`run_python_ref.py` → `check_stress.py`, contract `contracts/example_ref.json`) twice, on S01, S47 and the tick-size trio S33-S35:
- once on the clean toy model `example_ref.py` (negative control);
- once on `planted_ref.py`, the same model with 13 planted defects (positive controls).

Each planted defect must make its check FAIL, and the check's own sub-counter must name the defect. A FAIL caused by some other problem does not count. The clean model must PASS C1, C2, C4, C5 and C6 on S01, C7 on S47, and C8 on the trio. C3 is expected to fail on the clean model: the toy re-announces targets. The checks C1-C9 are the pre-registered ones in `make_stress.CHECKS`.

### 2.2 Commands

From `apex/validation/stress/`, with `PY=…/scratchpad/apexvenv/bin/python` (CPython 3.13.18; the suite needs only the standard library):

```bash
# provenance of the suite data in out/: regenerate into a scratch directory and compare byte for byte
$PY -I make_stress.py --out $SCRATCH/vp0d_gen          # generator 1.1.0, 50 scenarios, 12.7 s
for f in $(cd $SCRATCH/vp0d_gen && ls | grep -v manifest.json); do cmp -s $SCRATCH/vp0d_gen/$f out/$f || echo DIFF $f; done
# the control
$PY -I selftest.py                                      # 5 s wall; exit 0
```

**Provenance result:** all 106 generated data, tick and lower-timeframe files are byte-identical to `out/`. The new `manifest.json` equals `out/manifest.json` in `scenarios` and `checks`; only `generated_utc` differs. So `selftest.py` read data that the committed generator produces.

### 2.3 Inputs

| File | SHA-256 |
|---|---|
| `selftest.py` | `bd795c63bb76ae282ef643194088e6a7d85dd7f0e8f716715f1ef00ff0adf5d1` |
| `planted_ref.py` | `52c87f0db2837f9aae613ad059f8a2df4ec11ed66f79a46f31d67f46cece8bad` |
| `example_ref.py` | `a46b1479d7299f9539f9dafa85806b75f04d39476344251940166d8d42386bfa` |
| `run_python_ref.py` | `e1c5140502cbdffd3e5aac4ff5f509e4d4fd77925f5fdad04635b1882a594568` |
| `check_stress.py` | `2f4b3c7072bdb28cd83474f5428bf24f9671e6b008e5553728c477e228ba897b` |
| `make_stress.py` (generator 1.1.0) | `6152d0677d922349cebdc4a7601c6324c2b263d5d7a9f6747ecaa1c14f3b4d39` |
| `contracts/example_ref.json` | `a79191b0c45eebe1e2c12437305607ddda789240a7de5f3c155e5377fa3e4b06` |
| `out/manifest.json` (generated 2026-12-03T10:07:04Z) | `80ded0e1fec184a2c8bb66c60f9005c4e2dbb1fcf117d7a80a41f8ef2a6b4ba7` |
| `out/S01_lowvol_synth.json` (1,500 bars, repaint cut 150) | `2e50edd63589315e3e1b6405151d67cfde5db77ac40619241b820323a28677a4` |
| `out/S33_tick_fx_scale.json` (2,000) | `9c82da6d5811ee7292d5b9ddd204618bb79ac7cc1f588c8605a8be635b0eb572` |
| `out/S34_tick_nq_scale.json` (2,000) | `059d15363c975dd6d9053a66196a3a5cc2026eb601774b31497e39c75b90c227` |
| `out/S35_tick_btc_scale.json` (2,000) | `e710f323fb4f4e58c483c129f29cb3fd07582d0d0ea652411b6b4f1a5789ee69` |
| `out/S47_realtime_replay_real.json` (806) | `9439682fe983e70d7e568381bc9ed48eed64288f9d2f56661118da46ad2b9270` |
| `out/S47_realtime_replay_real.ticks.json` (48 ticks) | `6b22798d9fac38093c44ca6b9b2e7473d40f391be172077d457b9a7439db14f9` |

The stress suite's code was last changed in commit `0217ef8` (2026-12-01) and has no working-tree changes.

### 2.4 Output (verbatim)

```
DETECTED  na in always-defined plot                [S01_lowvol_synth C2_defined]   clean control: PASS
DETECTED  Inf value                                [S01_lowvol_synth C2_defined]   clean control: PASS
DETECTED  out-of-range value                       [S01_lowvol_synth C2_defined]   clean control: PASS
DETECTED  duplicate alert on one bar               [S01_lowvol_synth C3_alerts]   clean control: FAIL
DETECTED  alert storm (5 consecutive bars)         [S01_lowvol_synth C3_alerts]   clean control: FAIL
DETECTED  touched target still active              [S01_lowvol_synth C4_target_side]   clean control: PASS
DETECTED  target 100 ATR from price                [S01_lowvol_synth C4_target_side]   clean control: PASS
DETECTED  target on the wrong side                 [S01_lowvol_synth C4_target_side]   clean control: PASS
DETECTED  drawing out of bounds                    [S01_lowvol_synth C5_bounds]   clean control: PASS
DETECTED  lookahead repaint                        [S01_lowvol_synth C6_repaint]   clean control: PASS
DETECTED  confirmed event on unconfirmed tick      [S47_realtime_replay_real C7_realtime]   clean control: PASS
DETECTED  live/historical parity break             [S47_realtime_replay_real C7_realtime]   clean control: PASS
DETECTED  scale-dependent alert rule               [trio C8]   clean control: PASS [('S33/S34', 1.0, 1.0), ('S33/S35', 0.9941, 0.9995), ('S34/S35', 0.9941, 0.9995)]
clean control S01_lowvol_synth C1_run: PASS
clean control S01_lowvol_synth C2_defined: PASS
clean control S01_lowvol_synth C4_target_side: PASS
clean control S01_lowvol_synth C5_bounds: PASS
clean control S01_lowvol_synth C6_repaint: PASS
clean control S47_realtime_replay_real C7_realtime: PASS
SELFTEST PASS
```

### 2.5 Full check matrix (read from the two `summary.json` files)

`selftest.py` asserts the clean model only on the scenario where each check is first exercised. The full matrix shows the clean model passes C1, C2, C4, C5 and C6 on all five scenarios, not only on S01:

| Scenario | Clean C1 | C2 | C3 | C4 | C5 | C6 | C7 | Planted C1 | C2 | C3 | C4 | C5 | C6 | C7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S01 low-vol synth | PASS | PASS | FAIL (expected) | PASS | PASS | PASS | n/a | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | n/a |
| S33 FX-scale | PASS | PASS | FAIL (expected) | PASS | PASS | PASS | n/a | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | n/a |
| S34 NQ-scale | PASS | PASS | FAIL (expected) | PASS | PASS | PASS | n/a | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | n/a |
| S35 BTC-scale | PASS | PASS | FAIL (expected) | PASS | PASS | PASS | n/a | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | n/a |
| S47 realtime replay | PASS | PASS | FAIL (expected) | PASS | PASS | n/a (no cut) | PASS | PASS | FAIL | FAIL | FAIL | FAIL | n/a | FAIL |
| **C8 trio** | | | | | | | | | | | | | | |

C8 on the trio: clean **PASS** (alert Jaccard 1.0 / 0.9941 / 0.9941, side agreement 1.0 / 0.9995 / 0.9995); planted **FAIL** (Jaccard 0.3152 / 0.2994 / 0.9541).

**Clean C3 failure, checked against its documented cause.** On S01 the clean model has 0 same-bar duplicates. It has 41 level re-announcements within 10 bars, all of kind "REF > new target", and one storm key, `alert:newtarget`, in 13 windows. Those are the toy model's target re-announcements, as the README says.

**The planted detections are specific.** The duplicate-alert predicate needs `same_bar_duplicates ≥ 1`, and the clean model has 0. The storm predicate needs the key `alert:storm`, which the clean model never emits. The C6 and C7 predicates need `bars_differing ≥ 1`, `parity_mismatches ≥ 1` and `confirmed_events_on_unconfirmed_ticks ≥ 1`, and the clean model PASSes all three checks.

### 2.6 Scope of the VP-0d pass

- `selftest.py` exercises `check_stress.py` (the single checker both SUTs share) and the **Python** runner `run_python_ref.py`. It does **not** run `run_stress.mjs`, the PineTS runner that produces SUT-P's prefix, real-time-tick and drawing records. VP-0d therefore proves that the checks fire on known defects. It does not prove that the PineTS runner produces records in which a Pine-side lookahead, an unconfirmed-tick event or an out-of-bounds drawing becomes visible. For the repaint and real-time paths, VP-0c gives partial indirect cover, because it exercises the same `run_pinets.mjs` loader and aggregation. See §3, item 2.
- The C6 control is one prefix cut on one scenario (S01, cut 150), and the planted lookahead is a continuous value. The README's sensitivity note applies: a single-bar ±1 flip is caught by one cut with only about 50% probability.

---

## 3. Findings for the Phase 6 lead (no plan text changed; no Deviations entry needed)

1. **Alert comparison has no designed positive control yet** (§1.5 item 3). Neither VP-0c nor VP-0d checks that `repaint_test.mjs --alerts` flags a known-bad alert, for example an `alert()` whose message carries a `lookahead_on` HTF value, or one fired on an unconfirmed tick. VP-R1, R2 and R4 gate on alert counts being 0. The comparison has flagged real differences before (DOL v2 T6: 130-406 differing alert keys, OT §4.4 b), but only incidentally; for the message-only path (`differing_messages`, H-11) no failure has been observed yet. Suggested addition (non-gating, so it needs no Deviations entry unless it is made gating): a 10-line Pine control with one good and one bad alert, run in prefix `--alerts` and live mode on NQ 1h.
2. **The PineTS side of the stress suite has no planted control** (§2.6). Before SUT-P's C6/C7 verdicts are read (VP-C4, VP-R1's stress part, VP-R4's C7 on S47/S48), run `run_stress.mjs` once on a Pine control script with a contract on S01 and S47. The script needs a `lookahead_on` signal plot and a confirmed-only event that fires on `barstate.isconfirmed == false`, and both must be flagged.
3. **GC 1h in plan §2.1 D1** is described as "2025-03-21 → 2026-04-15 (≈ 6,270 bars each)". The data lab's GC 1h spans 2026-01-20 → 2026-03-26 (1,087 bars), because the vendor 1h is excluded (DATA_CATALOG §5.3) and the GC tail is excluded (§5.4). VP-R1 and VP-C3 on "GC 1h" will run on this shorter file. That is enough for 6 cuts over the last 500 bars, but the description in D1 does not hold for GC.
4. **Raw-results directory:** plan §7 lists `apex/APEX_TESTS/phase6/out/` as git-ignored, but `apex/.gitignore` does not ignore it yet (`git check-ignore` returns nothing). The VP-0 raw reports were therefore kept in the git-ignored harness `out/` directories.
5. **Cosmetic, not fixed:** in `--self-test` mode the report's `meta.script` and `meta.script_sha256` name `repaint_test.mjs` instead of "(built-in controls)". `report.meta` is copied before `selfTest()` overwrites `spec.meta`. The recorded hash is still the right identity, since `CONTROL_SRC` is embedded in that file. No verdict is affected, so the harness was not edited.

## Environment

| Item | Value |
|---|---|
| Repository HEAD at run time | `6a62e5935e9f2b84537c4bb1f9b079d7e29f338b`. `git diff a711092..HEAD` is empty for `repaint_test.mjs`, `run_pinets.mjs`, `apex/validation/stress/` and the data. `validate.cjs` has uncommitted changes from another workflow, and neither control uses it. `repaint_test.mjs` received an uncommitted comment-only edit at 09:29 UTC, after every control had loaded the committed version (§1.5 item 1) |
| Node | v22.23.5 |
| PineTS | 0.13.1 (`node_modules/pinets/dist/pinets.min.es.js` SHA-256 `bbfe5ede2c9bb8d4552145f1ce93cb7d79cdb6e49d8f311f899f568d191aec20`) |
| pinescript-v6-validator | 0.4.3 (installed, not used by these controls) |
| `repaint_test.mjs` | `15797e0ef5b32b562db183a6797b6c71445653c7f5f58142943f8e32ec378fde` |
| `run_pinets.mjs` | `90eb105cd166d26259d40582810d1bcc8010d4a9b581fb0ca656ad4cd98e2273` |
| Python | CPython 3.13.18 (`apexvenv`), run with `-I` |
| Machine | Linux 6.18 x86_64, 4 vCPU (Intel Xeon 2.10 GHz), shared with other agents (load average 9-40 during the runs) |

## Files

- `apex/APEX_TESTS/phase6/VP0_CONTROLS.md`: this record.
- `apex/APEX_TESTS/phase6/vp0/run_vp0_controls.sh`: re-runs both controls.
- `apex/APEX_TESTS/phase6/vp0/summarize_vp0.py`: condenses the raw reports into `vp0_summary.json`, using the standard library only.
- `apex/APEX_TESTS/phase6/vp0/vp0_summary.json`: the per-dataset numbers, input and report SHA-256 values, timings, and the full `selftest.py` output.
- Raw outputs (git-ignored): `apex/validation/pine/out/vp0c/`, `apex/validation/stress/out/results/selftest_{clean,planted}/`, and `apex/validation/stress/out/vp0d_selftest.log`.

## Addendum 2026-12-06: VP-0d on generator 1.2.0 and VP-0c on the current harness

Added by the harness and stress-suite audit of 2026-12-06. The sections above are the 2026-12-04 record and are unchanged; the plan
was not edited. VALIDATION_PLAN DEV-23 asks for VP-0d to be re-run for the generator 1.2.0 hash (S43b, S48b and, from §4.1,
S15c-S18c; changelog in `apex/validation/stress/README.md`).

**VP-0d on generator 1.2.0: PASS.**

- Changed inputs: `make_stress.py` (generator 1.2.0) `3a6671e50a2e2e55677fd98502bfbde0685e7e7ee401adfb6bc4b90e03f68911`;
  `out/manifest.json` (generated 2026-12-06T09:29:25Z, 56 scenarios) `997e3bdaf23e4b8337852b97fe7a2be1ce328304b448fa4e5a585d434c23e0df`.
  The 1.1.0 manifest is kept as `out/manifest_1.1.0_20261203T100704Z.json` (`80ded0e1…`). Every other input in §2.3 has its §2.3 hash.
- Provenance: a full 1.2.0 generation into a scratch directory writes 121 files; all equal `out/` byte for byte except
  `manifest.json`, which differs only in `generated_utc`. The 106 S01-S50 data, tick and lower-timeframe files are the 1.1.0 files.
- `selftest.py`: SELFTEST PASS, 13/13 detected, and the clean model passes C1, C2, C4-C8. The output equals §2.4 line for line
  (`out/vp0d_selftest.log` has one extra trailing `rc=0` line).
- Supplementary, not pre-registered: the Pine positive controls of E13 R10.3 (`controls/r10_planted_controls.pine`, tag
  `vp0d_r10_gen120`, S01, S41, S47) give the R10.3 numbers: `leakD` caught by C6 on 17 bars (S01) and 882 bars (S41), and by C7 with
  5 parity mismatches (S47). This partly answers §2.6: the PineTS runner exposes a Pine-side lookahead and an unconfirmed-tick event.

**VP-0c on the current harness: 12/12 on NQ 1h, GC 1h, ES 5m and BTC 1h.** The harness changed after §1 ran (R10 third pass,
commit 1ffeb99, 2026-12-04 20:14 UTC: H-17 to H-20). Current hashes: `repaint_test.mjs`
`829e344767a7fceec2b0676e94f20b16fb180dd1d4bcb2650f6e4018326dd676`, `run_pinets.mjs`
`1fda93bd9a77e3b235cb0a474170c8692257e256485dfe66267a306a220243e4`; PineTS and Node as in Environment. NQ 1h, ES 5m and BTC 1h
reproduce §1.4 exactly (leak per cut, live confirmed mismatches, `lastPH` churn). GC 1h was run on the OT §4.3 file
(`r9b/data/GC_60.json`, 6,067 bars), not the §1.3 file, and reproduces OT §4.3 (leak 0, 0, 0, 5, 12, 0; live 0 / 0 / 20 / 7; churn
0/72). On every dataset `backHi` has 0 computing-bar mismatches, as H-17 requires. Raw outputs are in the session scratchpad
(`audit_h/rt_selftest_*.json`), like the R10 records.
