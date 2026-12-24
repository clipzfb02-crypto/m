# vpc2: VP-C2 constructed-input fixtures for SUT-P (Phase 6 gap G9)

`vpc2.py` checks that SUT-P implements the VP-C2 formulas as specified. It runs the script's own functions,
constants and per-run globals on constructed inputs in PineTS. Each value is compared with the EX value from
`apex/APEX_TESTS/math/apex_math_reference.py`, which is the program that prints `apex_math_examples.out.txt`.

The plan is `apex/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md`, §3.1 VP-C2 in the frozen head, as amended
by DEV-56 ("VP-C2 without the break-even example"). The report header checks the head hash (482 lines, `95f9b2da…a47f3`)
against `phase6/prereg.sha256`. The pass rule reads "every value within 1e-6 relative".

## Files

| file | content |
|---|---|
| `vpc2.py` | the fixture table, the probe generator, the PineTS driver, the comparison, the report and the CLI |
| `tests/test_vpc2.py` | 30 unittest cases with known answers, on synthetic data only (about 25 s) |
| `tests/fixtures/twin.pine` | a small Pine twin written from the specification. The planted-defect tests mutate copies of it |

## Usage

```
PY=<venv>/bin/python                    # e.g. $SP/apexvenv/bin/python
$PY -I apex/APEX_TESTS/phase6/vpc2/vpc2.py --pine apex/APEX_ULTIMATE.pine --out OUT.json     # Phase 6 (S20)
$PY -I apex/APEX_TESTS/phase6/vpc2/vpc2.py                     # default: the S12 snapshot, out/vpc2/vpc2.json
$PY -I apex/APEX_TESTS/phase6/vpc2/vpc2.py --pine P --out OUT.json --dry-run                 # the runner's dry form
$PY -I apex/APEX_TESTS/phase6/vpc2/vpc2.py --pine P --only primary --out OUT.json            # smoke, about 3 s
$PY -I apex/APEX_TESTS/phase6/vpc2/vpc2.py --list                                            # the fixture table
$PY -I apex/APEX_TESTS/phase6/vpc2/tests/test_vpc2.py -v
```

- **Options:**
  - `--jobs N` sets the parallel PineTS runs (default 3);
  - `--bars N` sets the synthetic bars per run (default 60);
  - `--timeout S` is per run;
  - `--work DIR` holds the synthetic data, the probes, and each run's JSON and log (default `OUT_work/`);
  - `--only` takes a comma list of run ids, for example `H60_1h,H5_4h`. `primary` means `H60_1h`.
- **Output:**
  - `OUT.json` holds `{"families": {"VP-C2": status}}` plus the full report: header, items, runs and the
    out-of-scope row;
  - `OUT.md` is a readable copy.
- **The header records:**
  - the SUT-P path and its SHA-256;
  - the PineTS, node and Python versions;
  - the SHA-256 of `run_pinets.mjs`, of `vpc2.py` and of the EX source;
  - the VP head hash and whether it matches the prereg;
  - the bar count and the command.
- **Per run, the report records:** the exact command, the SHA-256 of the synthetic data, of the probe and of the
  joined script, the PineTS ms and the runtime warnings.
- **Exit status** (runner plug-in contract, `runner/README.md`):
  - 0: VP-C2 PASS;
  - 1: FAIL, which includes a bound identifier that is absent (MISSING);
  - 3: NOT RUN, for no .pine, no node, or a partial `--only` selection;
  - 4: ERROR, for a PineTS run that did not finish, a missing probe plot, or a run whose H or B_d is not the configured one.
- **Runner registration:**
  - `runner/suite.json` already has the `vpc2` slot. Its entry is `{P6}/vpc2/vpc2.py` and its command is
    `{PY} -I {entry} --pine {PINE} --out {OUTD}/plugins/vpc2.json`. A dry run appends `--dry-run`.
  - `vpc2.py` matches that slot, so the runner was not edited.
  - `runner/README.md` (not this job's file) still lists vpc2 among the unbuilt plug-ins, and its owner should update that.

## How a fixture runs

1. **The tool never edits SUT-P.** For each run it writes a probe block and appends it to the script at run time,
   following VP §1.3's probe convention, through `run_pinets.mjs --append`. On the last bar, the probe evaluates
   one expression per item into a `var float` and plots it as `VPC2|<item id>`.
2. **Bindings.** The probe reads these S12 identifiers: `f_p0`, `f_pPrior` with `CELL_NONE`/`CELL_RES`,
   `PR_B1`, `PR_B2`, `f_calU`, `f_eta50`, `ETA_GT120`, `H`, `H_SP`, `H_DAPP`, `CAL_W`, `CAL_BD`, `CAL_WBLK`,
   `CAL_BMAX` and `CAL_QMAX`.
   - They are listed in `BINDINGS`. A global-scope scan of the .pine, with comments stripped, finds them.
   - An absent identifier reads MISSING, which is a FAIL: the formula is not implemented under that name.
   - If S16-S20 renames one, update `BINDINGS` and the item's expression. Never change the reference.
3. **Runs.** There are 42 PineTS runs:
   - H ∈ {5, 10, 20, 40, 60, 80, 100, 120} × chart TF ∈ {1m, 5m, 15m, 1h, 4h}, which are the EX-21 rows and columns;
   - plus H = 5 with Calibration Window Custom, Window Bars 20,000 on 4h and on 1D, which are EX-21's two
     W_cal 20,000 lines.
   - The inputs are set by title: `Horizon`, `Trading Style` (Custom for H 5 and 10), `Calibration Window` and
     `Window Bars`.
   - Each run checks its own `H` and `CAL_BD`. On a mismatch, for example a renamed title, every other value of
     that run is an ERROR and is not judged.
   - The function-level fixtures run in `H60_1h`.
4. **Data.** The bars are a seeded random walk of 60 bars per TF, on a 24x7 UTC grid from 2026-01-05, written
   into the work dir with the BTC preset.
   - None of the checked values depends on prices or on the symbol.
   - No file under `apex/validation/data/` is opened (VP §2.2, `phase6/DATA_TOUCH.md`). An `--out` or work dir
     inside the data lab is refused.
5. **Comparison.**
   - A float item passes when |SUT-P − ref| ≤ 1e-6·|ref|, where ref is the full-precision reference.
   - Where the VP or the EX output prints a rounded value, the SUT-P value rounded to the printed decimals must
     equal it too.
   - Integers must match exactly. An item that expects na must give na.

## The fixture table (binding = part of the VP-C2 verdict)

| VP-C2 value | SUT-P expression (run) | reference | binding |
|---|---|---|---|
| p₀(d, 60) = 0.5 at d = 3.265 | bisection of `f_pPrior(x, 0, CELL_NONE, -1)` for 0.5 (H 60); `f_pPrior` at the reference root | `crossing(p0(·, 60))` = 3.2653594621; 0.5 | yes (2 values) |
| RESEARCH (lvr 0) crosses 0.5 at 3.397 | bisection of `f_pPrior(x, 0, CELL_RES, -1)`; `f_pPrior` at the reference root | `crossing(p_curve(·, 0))` = 3.3971902877; 0.5 | yes (2) |
| d_app(60) = 3.405 | `H_DAPP` (H 60) | 0.33·60^0.57 | yes |
| d* = 0.0485 | `math.exp(-PR_B1 / (2.0 * PR_B2))` | exp(−β1/(2β2)) | yes |
| u/n = 0.0500 at n 5,180, deff 5 | `f_calU(5 * 5180 * 0.21) / 5180` | `u_cs(5,439)/5,180` = 0.0499621479 | yes |
| W_blk, B_max and pending bound of EX-21 | `CAL_WBLK`, `CAL_BMAX`, `CAL_QMAX` in each of the 42 runs | `W_blk`, `B_max`, `pending_bound` | yes (126) |
| ETA50 grid | `f_eta50(d)`: EX-12's six d; a ±1e-4 straddle of each of the eight grid edges 0.42156·√H′; d = 0.1, 6, 7.5 | `eta50(clamp(d, 0.25, 6))`, 999 for "> 120" | yes (25) |
| BE example (CRR 0.03, RR_net 0.81) = 0.553 | (none) | (none) | OUT OF SCOPE (DEV-56): never run, never counted |

The tool also reports, without binding, 238 extra values:

- p₀'s 0.5 crossing at the other seven H (EX-02);
- the RESEARCH crossings at lvr ±0.3 and its band-edge values (EX-03, EX-04);
- the RESEARCH prior strictly decreasing on 1,001 points of [0.25, 6], which is the consequence of d* < 0.25;
- d_app at the other H (EX-04);
- u(10 … 10,000), u(−5) = u(0) and u(na) = na (EX-19);
- the "> 120" code and f_eta50(na);
- S_p, W_cal and B_max·144 of each run;
- the run-configuration checks.

## Results on record (2026-12-18, synthetic bars only)

- **S12 snapshot** (`phase5/snapshots/S12.pine`, sha256 `5b5f5d78…`), the full grid:
  - VP-C2 **PASS**;
  - 158/158 binding values and 238/238 extra values PASS;
  - 42 runs, 0 runtime warnings, about 55 s at `--jobs 3` on an idle machine and 2 min under load 6;
  - PineTS 0.13.1, node v22.23.5.
- **Relative errors, largest first:**
  - p₀ root: 8.4e-8; p₀ at the reference root: 7.2e-8. Both come from SUT-P's Numerical Recipes erfc, whose
    MATH-stated fractional error is below 1.2e-7. The reference uses `math.erfc`.
  - RESEARCH root: 1.7e-10; d*: 3.6e-10; u/n: 2.1e-10; d_app: 1.1e-11;
  - EX-21 and ETA50: exact.
- **S11 snapshot** (dry form, `--only primary`): FAIL with MISSING `f_calU` and `CAL_*`. M21 arrived at S12, so
  this is the expected answer for a pre-S12 build. The runner's S11 dry run therefore reads this family as
  DRY RUN, not as a pass.
- **Not blocked by S16-S20.** S12 already has every bound identifier, so G9 is buildable and ran in full. The
  binding run in Phase 6 is the same command on the S20 release candidate, `--pine apex/APEX_ULTIMATE.pine`.

### Tests (`tests/test_vpc2.py`, 30 cases, all OK)

- **Reference table:**
  - the VP row's printed values follow from the reference;
  - every EX-21 row (W_blk, B_max, pending, S_p, W_cal) and both W_cal 20,000 lines, as parsed from
    `apex_math_examples.out.txt`, equal the fixture references;
  - EX-12's six ETA50 rows equal them too;
  - the binding count is 158.
- **Comparison:** the 1e-6 boundary on both sides, the printed-rounding check, exact integers, na, NaN, booleans
  and strings, and a zero reference.
- **Pine text:**
  - comment stripping that keeps strings;
  - the binding scan: commented, indented, string-only and `==` lines do not count;
  - every binding is present in S12;
  - the probe generation drops absent identifiers.
- **Harness pieces:** seeded bars, the verdict roll-up, the run selection, the data-lab refusal, the VP hash and
  the CLI (rc 3 with no .pine; `--list`).
- **End to end on the twin:**
  - the full grid PASSes;
  - eight planted defects each FAIL at the named items and leave the named others PASS:
    - σ₁ 0.626;
    - B_max + 2;
    - no W_blk floor;
    - floor in the pending bound;
    - a missing H′ = 80 rung;
    - β₂ −0.175;
    - α 0.1;
    - d_app exponent 0.575;
  - a renamed function reads MISSING and FAIL;
  - a `runtime.error` reads ERROR (rc 4);
  - a renamed Horizon title reads ERROR (rc 4);
  - `--only` reads NOT RUN (rc 3).
- **End to end on S12:** the primary run, and a temp copy with σ₁ = 0.6251 that FAILs at the p₀ root.

## Open interpretations (recorded here, not decided by changing a pass rule)

1. **The reference value.** "Every value within 1e-6 relative" is applied against the full-precision EX
   reference, which `apex_math_reference.py` computes with `math.erfc`, not against the 3-4 decimals the VP
   prints. The printed values are checked separately by rounding. Comparing with the printed values at 1e-6
   would fail any correct implementation (for example, 3.2653594621 against 3.265 is off by 1.1e-4 relative).
2. **"p₀(d, 60) = 0.5 at d = 3.265"** is read as two values on SUT-P's production path, the NONE cell of
   `f_pPrior` at H = 60:
   - its 0.5 crossing, found by an 80-step bisection that is harness code. Every value it compares is SUT-P's,
     and it uses the reference's `crossing` rule;
   - its value at the reference crossing.

   The RESEARCH crossing is read the same way on the RESEARCH cell, with lvr 0 and the d̃ clamp in place.
3. **SUT-P computes d\* nowhere.** It is read from SUT-P's own RESEARCH constants as exp(−PR_B1/(2·PR_B2)). Its
   consequence, monotone on the band, is reported as an extra.
4. **u(v) "at n = 5,180, deff 5"** takes v = deff·n·p(1−p) with p(1−p) = 0.21, as EX-19 prints it.
   u/n = 0.04996, which rounds to the VP's 0.0500.
5. **"W_blk, B_max and pending bounds of EX-21"** binds on every printed row (8 H × 5 TF) and on both W_cal
   20,000 lines. EX-21's sweep line "max B_max over W_cal input 5,000 / 10,000 / 20,000 × H × TF ≤ 253" is
   not re-run, because it would take 144 runs. The rows cover its maximum (253), and AC-8 / X-CAPS own the caps.
   R-113 (Custom W_cal = max(input, 100·H)) is not in S12. It leaves the two 20,000 lines unchanged
   (20,000 ≥ 500). If S20 changes the Custom path for other inputs, EX-21's rows are unaffected.
6. **"ETA50 grid"** is read as the whole mapping of d̃ onto {5, 10, 20, 40, 60, 80, 100, 120, > 120}: EX-12's six
   rows, both sides of every grid edge, and the clamp, all bind.
   - The straddles are ±1e-4 relative around 0.42156·√H′. That is far outside the NR-erfc shift of the edge,
     about 1e-7.
   - The clamp cannot be observed through ETA50, because ETA50 is monotone in d. The clamp items are output
     checks only.
   - Without the straddles, a missing H′ rung would pass the six EX-12 values. The planted "rung 80" defect shows
     this.
7. **Extras never bind.** No pass rule is added after the freeze (VP §5 rule 1). The extras are still reported,
   and any extra that does not PASS is listed under `extra_failures`.
8. **PineTS stores a user function's return value to 10 decimals** (BUILD_PLAN S15 note, ARCH §20.2 R-45). Every
   compared float is ≥ 0.048, so the effect is ≤ 2.1e-9 relative, which is far inside 1e-6. This is a named PineTS
   behaviour (class (c)), not a SUT-P defect.
9. **The break-even example is OUT OF SCOPE (DEV-56).** It sits in the report's `out_of_scope` list and is never
   counted as a pass.
10. **Dry run.** A runner `--dry-run` runs the same fixtures, because nothing here reads real data, and labels the
    report "DRY RUN, not a Phase 6 result". On a pre-S12 .pine it reads FAIL (MISSING).
