# check_apex.py: the APEX X-assertions (VALIDATION_PLAN §4.2, §7)

`apex/APEX_TESTS/phase6/check_apex.py` reads the result JSONs that `run_stress.mjs` (SUT-P) and `run_python_ref.py`
(SUT-R) write under `apex/validation/stress/out/results/<tag>/`. It works on either SUT. For each scenario it returns
one verdict per assertion of VP §4.2, as amended by DEV-44, DEV-51, DEV-56 to DEV-59, DEV-71 and DEV-73 to DEV-76. With
`--redteam` it also turns those verdicts into one row for each of the 60 red-team tests (§4.3-§4.8).

It reads outputs only: plots, probe fields, alerts, drawings and the scenario candles. It never reads the logic in
`APEX_ULTIMATE.pine`. The strings it checks (R-106 item 5 label lines, R-107 tested sentence, R-108 visible line, R-94
and R-109 sentences, the R-145 to R-147 hold, zone and outcome texts, the R-139 alertcondition titles and messages, the
data-quality words of R-106 item 12, the drawing worst case, the §17 session windows) are parsed from
`apex/APEX_ARCHITECTURE.md` at run time. If an anchor is missing, the clause that needs it reports NOT RUN.

The hold of the shown target (R-142, R-144) is not reimplemented here. X-DOL and X-HOLD import
`apex/APEX_TESTS/phase5/tools/dol_hold_eval.py` and run its replay (i) (DEV-74 to DEV-76).

## Usage

```
P=<venv>/bin/python
$P -I apex/APEX_TESTS/phase6/check_apex.py --tag apex_py [--brief] [--json OUT]
   [--pair-tag apex]            # X-LIFE / X-PAR: the other SUT's tag
   [--learn-tag apex_py_vlearn] # X-LEARN: the V-LEARN run
   [--exact-trio DIR]           # X-SCALE exact trio: r10_e13_checks.py --write-exact-trio output, run through a SUT
   [--variant V-ALERTS|V-FAST|...] [--mode FAST|BALANCED] [--class8 on|off] [--provisional on|off] [--classes 8,9,...]
   [--titlemap MAP.json]        # extra/alias titles per role (merged before the defaults)
   [--redteam --variant-tag V-ALERTS=TAG --variant-tag V-FAST=TAG ...]
$P -I apex/APEX_TESTS/phase6/xassert/tests/test_check_apex.py     # 171 tests
```

The exit code is 1 when any verdict is FAIL, else 0.

## Verdicts

- **PASS**: every clause was evaluated and passed.
- **FAIL**: at least one clause failed. A checker exception is also reported as FAIL ("checker error").
- **PARTIAL**: no clause failed, at least one passed, and at least one is NOT RUN or NOT APPLICABLE.
- **NOT RUN**: an input is missing: an exported field, the candles, an untruncated text, an ARCH anchor or another run
  (for example `--pair-tag`). The reason names the field and the title it is read under. A missing field is never a
  pass and never NOT APPLICABLE. A title that is exported but na on a bar where the clause needs it (a target's key, a
  mask, a replay input, a cause code) counts as missing too. A violation found while another input is missing is still a FAIL.
- **NOT APPLICABLE**: nothing on this run is subject to the clause, or the assertion does not read this scenario or variant.
- **NOT BUILT** (no parity tool), **OUT OF SCOPE** (X-RARE, X-PERM, X-SCEN, X-CONF, X-REGIME and X-NEUTRAL; DEV-56).

Only PASS counts as a pass.

Red-team rows are PASS, FAIL, INCOMPLETE or NOT RUN. A row is PASS only when every non-struck check passes on every
listed scenario and the row has no external part. A listed scenario without a verdict (or without a `summary.json`
entry, for the C-ids) counts as NOT RUN and is named in the row, so a partial run gives INCOMPLETE. Rows 57 and 60 are NOT RUN by design.

## Inputs: roles and the title map

`DEFAULT_TITLEMAP` maps each role to its candidate titles; the first title present wins. It holds only titles that a
contract or probe exports (a test compares it with the files):

| Source | Titles | Read for |
|---|---|---|
| `contracts/apex.json`, the 14 data-window plots | `DOL side −1/0/+1 [K2·L4]`, `Target`, `Dist`, `Draw Score`, `Reach`, … | every assertion |
| `S20_t5_probe.pine` (R-96, R-93, R-148) | `t5 …` | the shown target and its hold, both sides' targets and candidates, near sets, cone, data quality |
| `S16_alert_probe.pine` (R-129, R-132) | `s16 …` | the fired and held alert masks (bit = class − 8), the selected events, the iFVG events, class 8's announced key |
| `S17_hold_probe.pine` | `h …` | the hold replay with the eligible-set slots, the dolHit events and the raw class 9 flag |
| `S17_text_probe.pine` | `t dsDol`, `HTX\|…` / `HTP\|…` alerts | the shown target's own Draw Score; untruncated label and tooltip texts |

An identity is the packed `… hid`, or the triple `… kind`, `… keyTk`, `… formT` where a side exports no `hid` (SUT-R).
A role with an empty list is exported by nothing today, so its assertion is NOT RUN until a probe or `--titlemap`
supplies it. These are the lifecycle events and keys (X-LIFE, X-EVT), the insertions (X-ARRIVE, X-MERGE creation pairs),
the invariant hits (X-EVT), GAP and HOLE (X-GAP), the session flags (X-DST D1) and the HTF rows (X-HTFQ, `htf_rows`).

The hold replay reads the `h …` columns when all are there. Otherwise it rebuilds them from the `t5 …` fields, the near
sets and the candles. In that second form the dolHit events are NOT RUN. Where "removed" (3) and "left the band" (4)
cannot be told apart, the clause `cause_3_or_4` of X-DOL and X-HOLD is NOT RUN and `cause_3_4_undecided_bars` lists the
bars, so the T5 probe alone gives PARTIAL on a run that has such a change.

## What X-DOL, X-HOLD and VP-R6 class 9 check

- **X-DOL** (DEV-73 to DEV-76): the replay equals the exported hold on every engine bar (`hold_replay`, `hold_flag_events`);
  "DOL side" is the shown target's side; the label and line at the end are the shown target; class 8 and class 9 sit
  on the replayed bars; the outcome line shows for three engine bars after a change (NOT RUN when no captured text falls on a change, or on a
  reach when there was one).
- **X-HOLD** (DEV-73, DEV-74): every change has a cause 1-5 that fits it, and cause 2 sits exactly on R-144's one-tick
  trade-through bars; a replacement comes on the last of N_hold bars of a 0.20 lead; no two replacements in N_hold bars;
  at most N_hold − 1 bars behind; a reached target never returns; nothing but the hold's own inputs explains it.
- **Class 9** (X-DOL, X-ALERT, VP-R6): the first one-tick trade-through of the shown target's near price since the previous
  engine bar, zones included, once per object, under DEV-58's scope rules. A held-back event must carry its held flag; when events
  were held back and `s16 alHeld` is not exported, the clause is NOT RUN (classes 9-12 and 15).

## Files

- `xassert/redteam_map.json` maps tests 1-60 to their scenarios and checks: E13 C1-C9 sub-letters and the X- and VP-ids, with each check's variant. It records the VP status, the expectation (the DEV-56 re-pointed text where there is one), the struck clauses (markers, costs, N-codes and out-of-scope X-ids, kept as `struck` so they are listed and skipped), the external parts and the DEVs. Tests 57 and 60 have `evaluate: false`. Tests 58 and 59 are proxy rows. Tests 31, 35, 36, 47 and 48 carry the DEV-73 / DEV-74 texts and X-HOLD. The JSON is the maintained source; edit it directly.
- `xassert/tests/test_check_apex.py` covers every assertion with at least one clean fixture that must PASS, one planted violation that must FAIL, and missing fields that must give NOT RUN. It also covers the frozen VP head-482 hash, the title map against the probe files, the ARCH anchors, the helper replays, the red-team map and its aggregation, and a CLI smoke.
- `xassert/tests/hold_fixture.py` is a synthetic world (generated candles, levels, zones, targets, hold, alerts and texts) written from ARCH §20.2, with 15 planted defects. It shares only the prior and the ATR-100 helper with the tools.
- `xassert/tests/fixtures/titlemap_alias.json` is the title-map alias fixture.

## Checked on real script output (synthetic scenarios S06 and S11, PineTS)

The release candidate with the S20, S16 and S17 hold probes appended, default inputs:
X-HOLD, X-ALERT, VP-R6, X-CHAL, X-WHY and X-BAND PASS on both (with the T5 probe alone X-HOLD, X-ALERT and VP-R6 are
PARTIAL); the replay has 0 disagreements on S06 (1,487 engine bars,
320 changes) and S11 (1,413 engine bars, 393 changes), with the `h …` columns and from the `t5 …` fields alone. The same
script with `N_HOLD = N_CH + 1` planted fails X-DOL (`hold_replay`, 116 bars) and X-HOLD (`replaced_after_n_hold`, 91 of
91) on S06; with a touch counted as reached (`>=`) it fails X-DOL, X-HOLD, X-ALERT and VP-R6 class 9 on 4 bars. These runs check the checker; they are not a Phase 6 result.

The stored SUT-R tags `apex_py` and `apex_py_r106` predate R-142 and export none of the `t5 …` fields. On them the DOL
assertions are NOT RUN; that says nothing about the current build.

## Honest limitations

1. **Fields that nothing exports** are listed above. X-ARRIVE, X-EVT, X-LIFE, X-GAP and X-HTFQ are NOT RUN, and X-MERGE and
   X-CAPS at best PARTIAL, until a probe exports them.
2. **One probe per run.** `run_stress.mjs` runs one script. With the S20 T5 probe alone, classes 10-12 and 15, the
   dolHit events and the shown target's own Draw Score (when it is not its side's best target) are NOT RUN. Append the
   S16 and S17 hold probes to the same script to judge them.
3. **Texts on SUT-P.** `run_stress.mjs` cuts label text at 80 characters and keeps no tooltips. The visible start is still
   compared, so a wrong start fails. The rest is NOT RUN unless the S17 text probe's dumps are there. SUT-R results
   (`implementation: python`) are judged in full.
4. **VP-H3** does not cover the user's phone and Heikin-Ashi checks (DEV-59 (e), (g)) or the header words (DEV-59 (j)). These
   and R-147's mode tooltip are listed under `external`. The Detailed history-start cell and the range check's tooltip
   (DEV-57) are read on V-MAXOBJ and are NOT RUN until a runner captures table cells; `run_stress.mjs` keeps only their
   count. For the range check ARCH §9.3 fixes the numbers, not a sentence, so only the numbers are checked. R-145's bias
   sentence is checked word for word where it stands; whether it should stand there is NOT RUN on a Classic label (the
   bias rows are not exported). The conditional texts with no subject on a run are listed under `no_subject`.
5. **Class 8** is judged for messages with class 8 on (`--class8 on` or V-ALERTS); on default runs 0 class 8 messages are
   asserted (DEV-71). Its flag and alertcondition() are not gated, so VP-R6 judges their placement on every run.
6. **Class 13** needs an event list on the run. Without one, any class 13 alert is a FAIL; with one it is NOT RUN here.
7. **X-DST D1** compares windows by local date in the session's zone. A window cut by the file start or end (or by a
   start-up gate at bar 0) is judged on its inner edge only. A shift of exactly one hour is an offset error. Any Asia
   shift breaks the fixed-Tokyo rule. Other mismatches are reported, not failed.
8. **X-PAR** runs `apex/APEX_TESTS/phase6/parity/parity.py` without its raw re-run, so a difference that DEV-51 class (c)
   could explain stays a FAIL here. The parity tool's own CLI makes that re-run.
9. **Red-team checks owned by other tools are external**, so their rows are INCOMPLETE at best. These are VP-D4,
   VP-D7, VP-D10, VP-R2, VP-R4, VP-R5, P6-S1, OT T7/T10, the dataset runs D1-D7 and the unit cases. C-ids are read from
   `check_stress.py`'s `summary.json`; a sub-letter (C2a, C3c, …) is read from its main check.
