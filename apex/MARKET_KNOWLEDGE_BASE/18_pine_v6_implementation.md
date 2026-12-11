# 18 · Pine Script v6 Implementation

Role: R9, Pine Script v6 engineering. Governs APEX ULTIMATE spec §19 (and APEX ∞ Part XVII §25, Part XVIII §26).
Status: written 2026-11-28 from the local docs mirror, the completed study, the legacy inspection reports and one new measurement (§3 F23). Red-teamed by R10 on 2026-12-03 (corrections are marked *(R10 …)* in place; the change list is in the final section). Nothing here was compiled on TradingView, because tradingview.com is unreachable from this environment. Every compile claim is grounded in a quoted doc file instead.

**Citation keys.**
- `[J] path:line` is the official-manual mirror at `scratchpad/docsrc/jabez4jc_pinescriptv6/`. It is current to the October 2026 release notes (`[J] release_notes.md:9`). Every limit number in this document comes from `[J]`.
- `[M] path` is the second mirror at `scratchpad/docsrc/mmmy_pine-script-doc-v6/`. Its `pine-script-docs/` subtree copies the official manual and is used to cross-check. Its `anti-patterns/` and `decision-trees/` folders are third-party commentary, not official, and are not used for any limit.
- `study/<key>` is `scratchpad/brief/study/<key>.final.md`. Numbers quoted from these reports are the reports' own replications and carry their sample sizes.
- `v2:NNN` is a line in the frozen copy `scratchpad/brief/baseline_v2.pine` (2,448 lines; identical to commit `00a405a`). `live:NNN` is a line in the post-overhaul `indicators/dol_engine.pine` (2,682 lines at commit `48fb4d3`). It is cited only to note a change.
- `I1`, `I2` are `apex/research/inspection/I1_dol_lineage.md` and `I2_signal_lineage.md`. `WSI` is `apex/research/WORKSPACE_INSPECTION.md`.

---

## 1. Scope and role in APEX

This document is the engineering rulebook for `apex/APEX_ULTIMATE.pine`. It does not propose market features. It specifies how every market feature in docs 03–17 must be written so that the script compiles in Pine v6, does not repaint, stays inside platform limits, and behaves the same on every instrument.

It feeds these APEX ∞ modules (spec Part XIII):

| Module | What this document fixes for it |
|---|---|
| 01 Data Integrity | Bar-state gating, non-standard chart guard, volume-availability detection, history buffers, dataset start-point effects |
| 02 Instrument Normalization | Tick, point-value, ATR and percent units; rounding; FX pip caveat |
| 03–07 Structure, Liquidity DB / Clustering / Lifecycle, Imbalance | Confirmed-bar execution, UDT and collection rules, loop bounds, object lifecycle |
| 12 Session Engine | Exchange time zone versus IANA zones, DST, bar-open session semantics |
| 13 HTF Engine, 14 Intermarket | `request.security` pattern, call and tuple budgets, dynamic-request limits, lower-timeframe data |
| 20 Forecast Engine | Forward drawing limits (500 bars), polyline redraw |
| 21 Calibration Engine | Bounded-memory learned state, so reloads, alerts and replay agree |
| 23 Signal Engine, 24 Alert Engine | Confirmed versus provisional typing, alert frequencies, deduplication, server-side alert semantics |
| 25 Visual Engine | Drawing budgets, update-in-place, render-on-last-bar, z-order |
| 26 Debug and Diagnostics | Pine Logs, Data Window export, Profiler protocol |

**How the E/A/D/C scheme maps to engineering.** The scheme was written for market concepts. Here it means:
- **E**: stated by the official Pine v6 manual or reference, the platform's "exchange documentation".
- **A**: measured by a replication or a test run on data (study replications, or this document's lint run).
- **D**: practitioner convention: style guides, open-source habits, the user's earlier projects.
- **C**: contested, undocumented or third-party-only claims.

The "objectively calculable?" column becomes **verifiable offline?**:
- **yes**: a static check or offline run decides it;
- **proxy**: only the PineTS emulator can approximate it;
- **no**: it can only be confirmed inside TradingView (compile, Bar Replay, live alerts, Profiler).

---

## 2. Classification table

| Concept | E/A/D/C | Evidence grade | Verifiable offline? | One-line note |
|---|---|---|---|---|
| F1 Qualifiers (const < input < simple < series) | E | strong | yes (compiler-type rules; partly by validator) | A "simple" parameter rejects a "series" argument; `ta.atr`/`ta.ema`/`ta.rma` lengths are simple int (R10 corrected `ta.ema`) |
| F2 `na` rules (bool never `na`; `na` comparisons are false) | E | strong | yes | `na()`/`nz()` reject bool in v6; `math.max(na, x)` is `na` |
| F3 Lazy `and`/`or` and conditional history calls | E | strong | yes (lint R2/R7) | A `ta.*` call on the right of `and`/`or`/`?` misses bars |
| F4 Tuples | E | strong | yes | One qualifier for all elements; no type keywords; `_` discards |
| F5 UDTs, methods, arrays, maps, matrices | E | strong | yes | Reference semantics; 100,000 elements per collection; maps hold 50,000 pairs |
| F6 `var` / `varip` / default declarations, `once` | E | strong | proxy | `var` reverts on rollback, `varip` does not; drawings cannot be `varip` |
| F7 History references and buffers (`max_bars_back`) | E | strong | proxy | Sized from the first 244 bars; ≤ 5000 (most series); never resized in realtime |
| F8 Loops (dynamic bounds, 500 ms per bar) | E | strong | yes (lint R4) | `to_num` is re-read every iteration; guard `0 .. size−1` |
| F9 Function scope (no `:=` on globals, no nesting, no recursion) | E | strong | yes (lint R1) | The user's XAUUSD script fails to compile on exactly this |
| F10 Declaration order (no forward references) and other v6 breaking changes | E | strong | yes (lint R5/R6) | Functions see only globals declared above them |
| F11 Non-repainting HTF read (`expr[1]` + `lookahead_on`) | E + A | strong (E) / moderate (A) | proxy | A leaked daily read inflates a no-edge win rate from 49.6% to 59.5% (6 CME futures 1H, about 33k signals) |
| F12 Request budget, tuple merge, UDT requests, dynamic requests | E | strong | yes (count) | 40 unique calls (64 on Ultimate); 127 tuple elements in total |
| F13 Lower-timeframe data (`request.security_lower_tf`) | E | strong | proxy | Arrays of intrabars; empty arrays where no data exist; 100K–200K intrabar cap, reached only with an explicit `calc_bars_count` (R10) |
| F14 Feed, time-axis and chart-type contexts | E | strong (mechanism) | no | Heikin Ashi context leaks into `syminfo.tickerid` requests; EOD and intraday feeds differ |
| F15 Drawing budgets and `max_*_count` | E | strong | yes (count) | 500 lines, boxes and labels; 100 polylines; 9 tables; default about 50 |
| F16 Object lifecycle and update-in-place | E | strong (mechanism) / moderate (cost) | proxy | Rollback deletes objects created on the open bar; setters cost about half of `*.new` |
| F17 Alerts (`alert()` / `alertcondition()`) and deduplication | E | strong | no (live only) | Server "mirror image" of script and inputs; `{{plot_0..19}}` placeholders |
| F18 Bar states and realtime rollback | E | strong | proxy | `isconfirmed` is the only state that reproduces on history |
| F19 Dataset start point and reload / alert / replay parity | E (+ A for v2's magnitude) | moderate | proxy | Path-dependent state differs between chart, alert and replay; v2 fails start-point parity in PineTS (R10, from OFFLINE_TOOLCHAIN §4.4) |
| F20 Execution, compile, size and plot budgets; Profiler | E (C for plan time budgets) | strong / weak | no | 64 plot counts; 100,256 tokens; 1,000 variables per scope; plan time budget undocumented |
| F21 Inputs (`display`, `active`, `inline`, enums) | E | strong | yes (count) | Non-bool and non-colour inputs print in the legend by default |
| F22 Instrument-agnostic units, sessions, time zones, DST | E (design constants D) | strong (platform facts) / none–weak (constants) | proxy | Use IANA zones; `time(tf, session)` tests the bar's *open* time; arithmetic overlap test; a unit family, not one ATR (R10) |
| F23 Offline verification toolchain (validator, parser, PineTS, R9 lint) | A | moderate | yes | The validator passed a script that cannot compile; the new lint caught it; see `apex/research/OFFLINE_TOOLCHAIN.md` for the full matrix (R10) |
| F24 Diagnostics (Pine Logs, Data Window export) | E | strong (logs) / weak (CSV export) | no | 10,000 historical log lines shown |

---

## 3. Features

### F1 · Type qualifiers and the qualifier hierarchy
- **Classification:** E; strong.
- **Definition:** Every value carries a type and a qualifier. The qualifiers are "const" (compile time), "input" (input time), "simple" (fixed from the first bar) and "series" (may change on every bar). "Any variable, parameter, or operation that accepts a value with a specific qualifier also allows a value of the same type with a *weaker* qualifier, but **not** one that is stronger" (`[J] language/type_system.md:17-52`). Reference types (UDTs, collections, drawings) are always "series" (same section, Note). In v6, mutable variables are always "series" (`[J] migration_guides/to_pine_version_6.md:359`).
- **Market mechanism:** Not a market effect. Qualifier errors are the most common way a correct algorithm fails to compile. The cost lands on the user, who sees a red error instead of a chart. APEX is assembled from many specialists' formulas, so any "series" length that reaches a "simple" parameter breaks the build.
- **Mathematical implementation:** The rule: the qualifier of an expression is the strongest qualifier among its operands. Engineering checks:
  1. Look up each built-in parameter in `[J] reference/*.md`. `ta.atr(length)`, `ta.ema(source, length)` and `ta.rma(source, length)` take **simple int** (`[J] reference/ta.md:229, 650, 1333`). `ta.sma`, `ta.wma`, `ta.highest`, `ta.stdev` and `ta.percentrank` take **series int** (`ta.md:1508, 1899, 707, 1541, 1166`). Adaptive ATR, EMA and RMA lengths are therefore impossible without a hand-written recursion (e.g. a `var float` updated with α = 1/len or 2/(len+1)). *(R10 correction: the original listed `ta.ema` as series int; the reference says simple int.)*
  2. `indicator()` arguments are const; `max_bars_back(var, num)` needs a const `num` ≤ 5000 (`[J] reference/core.md:163-202, 248-313`).
  3. `input.*(display = …)` takes **const plot_display**. `plot(display = …)` takes **input plot_display**, so an input bool may switch a plot's display but not an input's (study `ux_design` §2.6, citing `input.md:27` and `plot.md:243`).
  4. Function parameters without a qualifier keyword are inferred: "series" first, "simple" if a call inside needs it (`[J] language/user_defined_functions.md:382`). All elements of a returned tuple share one qualifier (`:289`).
  - Known at compile time; no confirmation bar applies.
- **Required data:** none.
- **Pine v6 availability:** keywords `const`, `simple`, `series`. Feasible.
- **Proxy limitations:** The offline validator checks some signatures but not the full qualifier inference (F23).
- **Useful when:** Wiring user inputs into `ta.*` lengths, `request.*` contexts, `max_bars_back`, `plot` styles.
- **Fails when:** A length computed from the regime (series) is passed to `ta.atr`; or a v5-era idiom (`var len = 0; len += 1` then `ta.ema(close, len)`) is ported. That one now fails, as the migration guide shows (`to_pine_version_6.md:359-391`).
- **Validation experiment:** V-F1. Hypothesis: every built-in call in the final script receives arguments whose qualifier is no stronger than the reference allows. Outcome: a per-call table (function, parameter, required qualifier, argument qualifier). Sample: every built-in call. Horizon: each integration step. Baseline: none (a correctness check). Metric: number of violations. Test: manual review plus a TradingView compile. Pass: 0 violations and 0 compile errors.
- **Existing evidence:** v2 compiles its `f_tfSafe(simple string tf)` request pattern (study `pine_eng` §6; CONTEXT list of verified constructs). No measured failure rate exists.
- **APEX recommendation:** INCLUDE-CORE (rule). Overlaps with F9, F10 and F21 (compile hygiene).
- **Sources:** `[J] language/type_system.md:17-60`; `[J] reference/ta.md`; `[J] reference/core.md:163-313`; `[J] migration_guides/to_pine_version_6.md:359-391`; study `pine_eng`, study `ux_design`.

### F2 · `na` handling: bool is never `na`; int and float `na` propagate
- **Classification:** E; strong.
- **Definition:**
  - "Values of the 'bool' type are *never* `na`. Any expression or structure with the 'bool' return type returns `false` instead of `na`" (`[J] language/type_system.md:431`).
  - In v6, int and float values are no longer implicitly cast to bool, and `na()`, `nz()` and `fixnan()` no longer accept bool (`[J] migration_guides/to_pine_version_6.md:15-16, 108, 130`).
  - Comparison operators "always return `false` if at least one of the operands is a variable with an `na` value". Writing `x == na` is a compile error (`type_system.md:907`).
  - `math.max()` "cannot compare `na`", so a `var float` initialised to `na` and updated with `math.max(x, high)` stays `na` forever (`type_system.md:931`).
  - Some `ta.*` functions skip `na`; check each function's Remarks (same page, Note).
  - Unique-type parameters (plot styles and similar) cannot be `na`; a `switch` returning them needs a default branch (`to_pine_version_6.md:253ff`).
- **Market mechanism:** Spec §19 requires "Do not confuse `na` handling with valid zero values". A missing volume bar, a missing HTF value or an unformed pivot is *unknown*, not zero. If `nz()` turns it into 0, a module silently contributes a normal score, which spec §13.2 forbids.
- **Mathematical implementation:**
  - Three-valued logic needs an int: −1 / 0 / +1 for bias, plus a separate `bool xKnown`. Never use a bool for a three-state quantity (`to_pine_version_6.md:128-251` shows the exact v5→v6 failure).
  - Use `nz(x, fallback)` only where 0 (or the fallback) is the *semantically correct* value. Otherwise carry `na` through and add a data-quality weight `q ∈ {0, 1}` with `q = na(x) ? 0 : 1`. The feature contributes `c = q == 1 ? w · f(x) : 0.0`, **not** `q · w · f(x)`: `na` propagates through arithmetic (`[J] language/type_system.md:914`, "prevent them from propagating"), so `0 · w · na` is `na`, not 0. The module renormalises over available features, `M = Σc / Σ(q·w)`, and only when `Σ(q·w) > 0`. Otherwise the module output is `na` with a "no data" reason code, never 0 (spec §13.2). *(R10 correction.)*
  - `var float hi = na` followed by `hi := math.max(nz(hi, high), high)` (the doc fix).
  - `x[1]` on a bool on bar 0 is `false`, not `na`. Any "previous state was true" logic must also check `bar_index > 0`.
  - Evaluated on every bar; no lag.
- **Required data:** none.
- **Pine v6 availability:** `na()`, `nz()`, `fixnan()` (int, float, colour only). Feasible.
- **Proxy limitations:** None. These are language semantics.
- **Useful when:** Every optional feed (volume, intermarket symbols, HTF tuples on the first HTF bar), and every `var` that starts empty.
- **Fails when:** An `if` returning bool with no `else` silently returns `false`; a `na` comparison makes a guard always false. For example, `if price > level` with `level = na` never fires. That is correct, but a `not (price <= level)` rewrite would fire.
- **Validation experiment:** V-F2. Hypothesis: with volume forced to `na` (a synthetic volume-less series in PineTS) and intermarket symbols invalid, every volume or intermarket module reports data-quality 0 and contributes 0 weight, while no score is `na` and no runtime error occurs. Outcome: module weights and final scores per bar. Sample: 5,000 synthetic bars plus an FX symbol known to lack volume. Horizon: whole run. Baseline: the same run with volume present. Metric: the count of bars where a module with `q = 0` has non-zero weight. Test: exact count. Pass: 0.
- **Existing evidence:** v2 tuples return `[1]`-shifted bools safely (study `pine_eng` §1.3). v2 falls back to a neutral path cost without volume (`v2:1417-1424`), but the LVN layer silently shows nothing (study `pine_eng` G23).
- **APEX recommendation:** INCLUDE-CORE (rule plus the data-quality weight pattern). Overlaps with F22 (volume detection) and the Feature Registry (Module 15).
- **Sources:** `[J] language/type_system.md:420-440, 873-970`; `[J] migration_guides/to_pine_version_6.md:102-325`.

### F3 · Lazy `and`/`or` evaluation and history-dependent calls in conditional scopes
- **Classification:** E; strong.
- **Definition:**
  - "The `and` and `or` conditions are now evaluated *lazily*" (`[J] migration_guides/to_pine_version_6.md:777`). A `ta.rsi()` call on the right of `and` is then not executed on bars where the left side is false, "which interferes with the internal history that the RSI function stores" (same section).
  - Compiler warning CW10003 covers any history-dependent call inside a conditional structure, loop, ternary or `and`/`or` (`[J] errors/CW10003.md`).
  - Local variables and function parameters keep a separate, *inconsistent* history buffer when their scope is not evaluated on every bar: "the result of using the `[]` operator on a *local* variable **does not** represent the value from a specific number of bars back" (`[J] language/execution_model.md:779-800`).
- **Market mechanism:** A silently wrong RSI, ATR or pivot corrupts every feature downstream. Nothing crashes, so the failure is invisible. The doc's own fix: "extract calls that rely on historical context to the *global scope* and assign them to a variable".
- **Mathematical implementation:**
  - **Rule H1.** Every `ta.*`, `math.sum`, `request.*` and stateful UDF call (any function using `[]` or `var` internally) is evaluated once per bar at global scope and stored in a global. Conditions then reference the variable.
  - **Rule H2.** History references (`x[k]`) are taken only on global series. Inside a confirmed-bar `if` block, `high[k]`, `atr[H]` and `htfBias[H]` are fine because they read *global* series (v2 does this, `v2:1529-1530`; study `pine_eng` §1.3 verified).
  - **Rule H3.** Exploit laziness deliberately for guards: `arr.size() > 0 and arr.first() > x` is safe in v6 (`to_pine_version_6.md:777ff`).
  - Static; no lag.
- **Required data:** none.
- **Pine v6 availability:** Native. Feasible.
- **Proxy limitations:** None.
- **Useful when:** Every signal condition that combines a gate with an indicator.
- **Fails when:** Ported v5 code. The user's XAUUSD script has 10 such lines; for example `bool brkUp = not na(lastSwingHigh) and ta.crossover(close, lastSwingHigh)` (legacy `XAUUSD_Fast_Balanced_Pro.pine:297`, found by lint R2, F23).
- **Validation experiment:** V-F3. Hypothesis: the final script has zero history-dependent calls in conditional positions. Outcome: lint R2 and R7 counts, plus CW10003 warnings at TradingView compile. Sample: the whole file. Horizon: each integration. Baseline: v2 (lint R2 = 0, R7 = 0). Metric: count. Test: exact. Pass: 0 lint findings and 0 CW10003 warnings.
- **Existing evidence:** v2 has no `ta.*`, `request.*` or stateful UDF on the right of `and`/`or`/`?` (study `pine_eng` §1.3, grep; confirmed by lint R2 = 0 in F23). The legacy XAUUSD script has 10 R2 hits and 2 R7 hits (F23).
- **APEX recommendation:** INCLUDE-CORE (rule plus lint gate). Overlaps with F7 (history buffers) and F23 (lint).
- **Sources:** `[J] migration_guides/to_pine_version_6.md:777-830`; `[J] errors/CW10003.md`; `[J] language/execution_model.md:779-900`.

### F4 · Tuples
- **Classification:** E; strong.
- **Definition:**
  - A tuple is a bracketed list returned by a function or structure, destructured by a tuple declaration (`[J] language/type_system.md:1038ff`).
  - Tuple declarations "do not support type keywords". `_` discards an element.
  - Elements can have different types, but "all items in a returned tuple automatically inherit the *same qualifier*" (`[J] language/user_defined_functions.md:289`).
  - `request.security` accepts a tuple expression, "excluding other tuples" (`[J] concepts/other_timeframes_and_data.md:764-806`).
  - A wrapper that applies `[1]` to its `expression` parameter "cannot use a tuple as the `expression` argument". Use a UDT instead (`[J] concepts/repainting.md:190`).
- **Market mechanism:** None. Tuples are how APEX returns several confirmed HTF values with one request (F12).
- **Mathematical implementation:**
  - Put the `[1]` shift **inside** the requested function's return tuple, as v2 does: `[bias[1], ibias[1], …]` (`v2:782`, `v2:796`). Do not try to shift a tuple from outside.
  - Destructure with names that state the source timeframe (`htfBias`, `stfBias`).
  - Avoid destructuring values that are never read. v2 destructures 12 never-read values (I1 §2.7). The compiler discards unused code (`[J] writing_scripts/limitations.md:318`), so this costs readability, not tokens. It still uses tuple-element budget (F12).
- **Required data:** none.
- **Pine v6 availability:** Native. Feasible.
- **Proxy limitations:** None.
- **Useful when:** Multi-value HTF or STF requests, and functions returning [value, reason code, quality].
- **Fails when:** A mixed simple/series tuple is expected to keep "simple" elements; it cannot.
- **Validation experiment:** Covered by V-F12 (tuple-element budget) and V-F1 (qualifiers).
- **Existing evidence:** v2's tuple requests compile (CONTEXT verified list).
- **APEX recommendation:** INCLUDE-CORE. Overlaps with F12.
- **Sources:** `[J] language/type_system.md:1038-1168`; `[J] language/user_defined_functions.md:289`; `[J] concepts/repainting.md:184-191`.

### F5 · UDTs, methods, arrays, maps and matrices
- **Classification:** E; strong.
- **Definition:**
  - UDTs are reference types. Assigning an object to a new variable shares it ("objects are assigned by reference", `[J] language/objects.md:227ff`).
  - Fields are changed with `obj.field := v`, which is allowed inside functions and methods because it modifies the *object*, not the global variable (`[J] language/type_system.md:1199-1260`; `user_defined_functions.md:762`).
  - Collections hold at most 100,000 elements; maps hold at most 50,000 key-value pairs (`[J] writing_scripts/limitations.md:367`). Map keys must be value types (fundamental or enum); maps cannot directly hold other collections (`[J] language/maps.md:13-15`).
  - v6 `array.get/set/insert/remove` accept negative indices (−1 is the last element), still bounded by the size (`[J] migration_guides/to_pine_version_6.md:909-945`).
  - Variables initialised to `na` hold no collection: calling `array.*` on them is an error. An *empty* array is a valid ID (`[J] language/arrays.md:1297`).
  - v6 forbids `[]` directly on a UDT field. Use `(obj[10]).field` (`to_pine_version_6.md:625-733`).
  - A map cannot change size while a `for…in` loop iterates over it (`[J] language/loops.md:906`).
- **Market mechanism:** The liquidity database (Module 04) is a collection of pool objects. Reference semantics decide whether "consumed pools" (spec §4.5) are really removed or are still shared by another list.
- **Mathematical implementation:**
  - Each pool is one UDT instance with an immutable `id` and mutable state fields.
  - Cross-references between lists use ids (`map<int,int>` from id to index, or a search), never duplicated objects. Copying uses `copy()` only when an independent snapshot is intended. Shallow copies of collections that hold references share the objects (`maps.md:561`).
  - Bounded collections: each `var array<T>` has a documented cap and a FIFO or "evict weakest" rule. v2 does this (`pool ≤ poolMax`, `extReg ≤ 60`, `ifvgs ≤ ifvgMax`, ghosts ≤ `ghostMax`; `v2:1816, 1954, 1622`).
  - Methods mutate only `this`. They may read globals declared above them but never reassign them (F9).
- **Required data:** none.
- **Pine v6 availability:** `type`, `method`, `array<T>`, `map<K,V>`, `matrix<T>`, `enum`. Feasible.
- **Proxy limitations:** None.
- **Useful when:** Pools, zones, trials (ledger), forecast paths, reason-code lists.
- **Fails when:** A `for…in` loop over a map removes keys; an array grows without a cap until it hits 100,000 elements; an object stored in two arrays is "deleted" from one and still scored from the other (double counting, spec §5).
- **Validation experiment:** V-F5. Hypothesis: no collection exceeds its documented cap, and no pool id appears in more than one live collection, over 40,000 bars at maximum settings. Outcome: per-bar max sizes and duplicate-id counts (debug log). Sample: 3 symbols × 1-minute data × maximum pool settings, in PineTS. Horizon: whole run. Baseline: the declared caps. Metric: max size versus cap; duplicates. Test: exact. Pass: size ≤ cap and 0 duplicates.
- **Existing evidence:** v2 peak sizes are far below the limits: the `lv*` arrays ≤ 5 × 1000 elements, `tfOpenBar` ≤ 4,000 pairs (study `pine_eng` §1.18; I1 "Memory").
- **APEX recommendation:** INCLUDE-CORE. Overlaps with F8 (loops) and F16 (object lifecycle).
- **Sources:** `[J] language/objects.md`; `[J] language/maps.md:5-80, 561, 675`; `[J] language/arrays.md:1248-1335`; `[J] language/type_system.md:1199-1300`; `[J] writing_scripts/limitations.md:365-367`.

### F6 · `var`, `varip`, default declarations and `once`
- **Classification:** E; strong.
- **Definition:**
  - Default declarations re-initialise on every execution.
  - `var` initialises once and persists across bars, but "rollback reverts all variables declared with `var` … to the last committed states" on every unconfirmed tick (`[J] language/execution_model.md:385-397`; `language/variable_declarations.md:975ff`).
  - `varip` persists across *every tick* and is not rolled back (`variable_declarations.md:1154ff`). It accepts only fundamental types, enums, `chart.point`/`footprint`/`volume_row` IDs, UDTs and collections of those. **Drawing IDs (line, box, label, table) are not allowed** (same section, list).
  - The `once` structure (August 2026) runs its block the first time its condition is true *on a closed bar* and never again (`[J] release_notes.md:127-129`).
  - The style guide: do not use `var` for constants; "using `var` … incurs a minor penalty" (`[J] writing_scripts/style_guide.md`, constant_declarations).
- **Market mechanism:** `var` plus rollback is what makes confirmed-bar state machines reproducible: the realtime path converges to the historical path at every bar close. `varip` state "cannot be reproduced on historical bars", which is repainting by the manual's definition (`[J] concepts/repainting.md:222-225`).
- **Mathematical implementation:**
  - All engine state is `var` and is mutated only inside `if barstate.isconfirmed` blocks.
  - `varip` is reserved for diagnostics (tick counters) and is **excluded** from any signal, score, lifecycle or alert decision.
  - Per-bar scratch values use default declarations.
  - `once` may be used for one-time initialisation keyed on a closed-bar condition. It is optional; `barstate.isfirst` blocks do the same.
- **Required data:** none.
- **Pine v6 availability:** Native. Feasible.
- **Proxy limitations:** PineTS lists rollback as implemented (study `pine_eng` §1.17), but it is an emulator. The installed 0.13.1 has a measured rollback defect: in streaming mode, `request.security` secondary contexts read stale slots (51 of 60 live bars wrong for a `D high[1]` probe; register R-6 in `apex/research/OFFLINE_TOOLCHAIN.md` §5). Offline `var`/rollback evidence therefore comes from the `fresh` live engine only, and is an approximation. *(R10 addition.)*
- **Useful when:** Lifecycle states, ledgers, pools (`var`); live tick-count debug (`varip`).
- **Fails when:** A `varip` "touched" latch is set intrabar and survives a bar that closed back inside the level. On reload, that bar becomes historical and the latch never sets: repaint.
- **Validation experiment:** V-F6 = EXP-P1 (prefix-truncation repaint test) restricted to state variables. Pass: every `var` state matches between the full run and the streamed run at each confirmed bar.
- **Existing evidence:** v2 correctly uses no `varip` (study `pine_eng` G30; competitors and pine_eng "Considered and not proposed": `varip` latches would break reload parity).
- **APEX recommendation:** INCLUDE-CORE (`var` for state); EXCLUDE `varip` from decision logic. Overlaps with F18 (rollback).
- **Sources:** `[J] language/variable_declarations.md:911-1291`; `[J] language/execution_model.md:365-482`; `[J] concepts/repainting.md:222`; `[J] release_notes.md:127`.

### F7 · History references, historical buffers and `max_bars_back`
- **Classification:** E; strong.
- **Definition:**
  - The runtime sizes each series' buffer from references made during "the dataset's first **244 bars**". If a later historical bar exceeds it, the script restarts with a larger buffer (`[J] language/execution_model.md:714-716`). The Profiler demo needed 8× the executions, 162,560 on 20,320 bars (`[J] writing_scripts/profiling_and_optimization.md:1616`).
  - Buffers are **never** resized on realtime bars; an overrun raises RE10143 (`execution_model.md:718`; `[J] errors/RE10143.md`).
  - Limit: "a maximum of 5000 bars for most series"; `open`, `high`, `low`, `close` and `time` "can reference up to 10,000 bars" (`[J] writing_scripts/limitations.md:373`).
  - `max_bars_back(var, num)`: num is const, at most 5000 (`[J] reference/core.md:248-313`). The `indicator(max_bars_back)` parameter accepts 0–5000 (`core.md:163ff`).
  - The reference discourages the global form: "setting each buffer to the same size can substantially increase memory use … using the `max_bars_back()` function to set the sizes for only the specific buffers that require manual sizing is typically more optimal" (`core.md`, `max_bars_back` Remarks). Oversized buffers "can cause a script to exceed its memory limits" (`profiling_and_optimization.md:1674-1676` Notice).
  - Drawings convert `bar_index` to `time` internally, so `time` needs a buffer as deep as the oldest anchor; `bar_index[300]` in a realtime-only branch fails without `max_bars_back(time, 300)` (`[J] visuals/lines_and_boxes.md:1260-1300`).
  - v6 forbids `[]` on literals and constants (`to_pine_version_6.md:584`).
- **Market mechanism:** Liquidity anchors (PWH on a 1-minute chart sits about 7,000 bars back) and long excursion windows need deep references. A buffer error in realtime halts the script for the trader at exactly the moment it matters.
- **Mathematical implementation:**
  1. Keep every history reference ≤ a documented maximum `Kmax` per series. For APEX: `Kmax(OHLC, time) ≤ 5000` by policy, even though the platform allows 10,000 for those series.
  2. Make the deepest reference happen inside the first 244 bars. Either use a fixed offset from bar 0, or call `max_bars_back(series, K)` for each series that is first referenced late (only in realtime or only on the last bar).
  3. Do **not** set the global `max_bars_back` unless the Profiler shows restarts (global execution count > bar count).
  4. Clamp drawing x-coordinates: `x = math.max(x, bar_index − (Ktime − 1))`, where `Ktime` is the `time` buffer size (v2 `f_x`, `v2:404-405`). On 24/7 symbols a 1-minute chart's PWH can sit up to 10,080 bars back (7 × 1,440), beyond both `Ktime` ≤ 5000 and the 10,000-bar drawing limit. The clamp then draws the anchor at the buffer edge, so the drawn left edge is approximate and must not be read as the anchor time (study `pine_eng` §1.5). *(R10 addition.)*
  - Buffer sizing is decided while history loads; it does not lag any signal.
- **Required data:** none.
- **Pine v6 availability:** `max_bars_back()`; `indicator(max_bars_back = …)`. Feasible.
- **Proxy limitations:** PineTS does not reproduce TradingView's buffer-restart mechanics. Only the Profiler's execution count proves "no restarts".
- **Useful when:** Excursion windows (`atr[H]`), anchor scans, ledgers that look back H bars.
- **Fails when:** A loop over `high[k]` with k chosen at runtime exceeds the buffer in realtime; or a far anchor exceeds the `time` buffer.
- **Validation experiment:** V-F7. Hypothesis: the final script's global execution count equals the number of chart bars (no buffer restarts) on four reference charts, with and without the global `max_bars_back`. Outcome: Profiler execution count and total ms. Sample: BTCUSD 1m (20k bars), ES 5m, EURUSD 1h, SPY 4h; 3 runs each. Horizon: one load. Baseline: v2 with `max_bars_back = 500`. Metric: executions / bars; median ms. Test: exact for the ratio; median comparison for ms. Pass: ratio = 1.00 on all four, and no RE10143 in a 200-bar Bar Replay forward run.
- **Existing evidence:**
  - v2's real dynamic offsets are all ≤ 450 bars, so the global 500 covers them (study `pine_eng` §1.4: `atr[H]` ≤ 450; OB scans ≤ 66; anchor scan ≤ 32; `time[lim]` ≤ 450).
  - Whether targeted buffers are measurably faster is unmeasured (study `pine_eng` PENG-2).
- **APEX recommendation:** INCLUDE-CORE: targeted `max_bars_back()` for late-referenced series, a `time` buffer sized to the anchor policy, and an x-clamp. The global parameter only if V-F7 shows restarts. Overlaps with F16 (drawing x-limits).
- **Sources:** `[J] language/execution_model.md:634-777`; `[J] writing_scripts/limitations.md:371-381`; `[J] reference/core.md:248-313`; `[J] errors/RE10143.md`; `[J] writing_scripts/profiling_and_optimization.md:1560-1676`; `[J] visuals/lines_and_boxes.md:1260`.

### F8 · Loops: dynamic bounds, guards and the per-bar time limit
- **Classification:** E; strong.
- **Definition:**
  - "If the script modifies the `to_num` during a loop iteration, the loop header uses the new value" (`[J] language/loops.md:256`). The v6 migration guide confirms that `for` loops re-evaluate their stopping criteria before each iteration (`[J] migration_guides/to_pine_version_6.md:980ff`).
  - **Doc inconsistency:** `[J] language/arrays.md:223` still says "the `to` value is only evaluated once upon entry". The newer loops page and migration guide govern. Write code that is correct under both readings: never mutate the bound inside the loop.
  - "`for` loops do not execute if the `to` expression is `na`" (`arrays.md:223`). That gives the documented guard `for i = 0 to (array.size(a) == 0 ? na : array.size(a) - 1)` (`arrays.md:1276`).
  - The count direction is fixed from the *initial* from/to values (`loops.md:244-260, 280, 425`). `for i = 0 to -1` therefore counts **down**, through 0 and −1, which is the classic empty-array crash.
  - "The execution time for any loop on any single bar is limited to 500 milliseconds. The outer loop of embedded loops counts as one loop" (`[J] writing_scripts/limitations.md:29`).
  - A `for…in` over an array may change the array's size; a `for…in` over a map may not (`loops.md:563, 906`).
- **Market mechanism:** Liquidity clustering and target ranking iterate over pools on every confirmed bar. A loop that is quadratic in pools, run on 40,000 bars, is the most likely cause of a timeout, which the user would experience as "it doesn't run".
- **Mathematical implementation:**
  - **Guard rule:** every ascending `0 .. size−1` loop sits under `size > 0` in the same or the enclosing block, or uses the `na` bound idiom.
  - **Removal rule:** remove elements only in descending loops ending at the constant 0 (`for i = a.size() - 1 to 0`), guarded by `a.size() > 0`.
  - **Complexity budget:** per confirmed bar, keep the work at O(P log P) or below for P ≤ 80 pools. Sort once (`array.sort_indices`), then use two-pointer sweeps for clustering. v2's stacked-liquidity pass is O(n log n) (`v2:1227`).
  - **Last-bar-only loops** (rendering, reach bands, secondary targets) run only under `barstate.islast`.
  - Loops never compute `ta.*` (F3). Hoist loop-invariant code (`profiling_and_optimization.md:1494`).
- **Required data:** none.
- **Pine v6 availability:** `for`, `for…in`, `while`. Feasible.
- **Proxy limitations:** The total time budget per plan is not documented (F20). Only the Profiler measures loop cost.
- **Useful when:** Pool ranking, clustering, ledger updates, profile building.
- **Fails when:** An empty array reaches an unguarded loop (runtime error "Index −1 is out of bounds"); or a `while` loop's exit condition depends on floating-point equality.
- **Validation experiment:** V-F8. Hypothesis: (a) lint R4 reports 0 unguarded loops after adjudication; (b) the Profiler's slowest loop costs < 50 ms per bar on the worst bar. Outcome: lint report; Profiler per-line ms. Sample: final script; four reference charts at maximum pool settings. Horizon: one load. Baseline: v2. Metric: count; max ms per bar. Test: exact; maximum. Pass: 0 unguarded loops, and the worst loop is under 10% of the documented 500 ms.
- **Existing evidence:** B inspected all 40+ v2 loops: none mutates its bound, and every `0..size−1` loop is guarded (study `pine_eng` §1.3). This document's lint flags 2 loops as lacking a *nearby* guard (`v2:1393`, `v2:1908`). On inspection both are guarded implicitly:
  - `f_profile` only runs when `lvV.size() >= 12` (`v2:1901`), and an empty array would make `step` `na`, so `if step > 0` would skip the loop;
  - `vSm` has a fixed size equal to `lvnRows`.
  Implicit guards are fragile. APEX should guard locally.
- **APEX recommendation:** INCLUDE-CORE (guard, removal and complexity rules; lint R4). Overlaps with F5 and F20.
- **Sources:** `[J] language/loops.md:5-110, 240-430, 529-912`; `[J] language/arrays.md:200-232, 1248-1300`; `[J] writing_scripts/limitations.md:27-29`; `[J] writing_scripts/profiling_and_optimization.md:1284-1560`.

### F9 · Function scope rules: no `:=` on globals or parameters, no nested definitions, no recursion, global-only built-ins
- **Classification:** E; strong.
- **Definition:**
  - "User-defined functions and methods *cannot* use the reassignment or compound assignment operators on global variables" (`[J] language/type_system.md:1291`). The same applies to parameters (`[J] language/user_defined_functions.md:1044`).
  - Definitions must be at global scope; no nested definitions; no self-calls (`user_defined_functions.md:26-35, 1048`).
  - Functions cannot call `indicator()`, `plot*()`, `hline()`, `fill()`, `bgcolor()`, `barcolor()` or `alertcondition()` (`:1028-1036`). These calls also cannot sit inside conditional blocks (`[J] language/conditional_structures.md:13`).
  - Each written call to a function has its own scope and history, and must keep consistent argument and return types (`user_defined_functions.md:31-34, 1038-1042`).
  - **Workaround:** a function *can* modify the object a global refers to, through setters or field reassignment (`:762`).
- **Market mechanism:** None; this is a compile rule. It bites real projects: the user's XAUUSD strategy cannot compile because `f_killLines()` reassigns five global line variables (`legacy/XAUUSD_Fast_Balanced_Pro.pine:731-746`; I2 D1 "Blocker").
- **Mathematical implementation:**
  - Pattern A (pure function): inputs in, tuple out, caller assigns: `[a, b] = f_x(...)`.
  - Pattern B (state object): `var State st = State.new()` at global scope; methods mutate `st.field`.
  - Pattern C (drawing holder): `var array<line> lines`; a function deletes and clears it through `array.clear()` and `line.delete()` without reassigning the global.
  - Lint R1 enforces the rule (F23).
- **Required data:** none.
- **Pine v6 availability:** Native. Feasible.
- **Proxy limitations:** The offline validator and PineTS both missed the XAUUSD blocker (I2 §2 item 2; reproduced in F23).
- **Useful when:** Always.
- **Fails when:** A helper "resets" global state. This happens most often when porting from Python or JavaScript.
- **Validation experiment:** V-F9. Hypothesis: lint R1 recall is 100% on a known-positive corpus, and the final script has 0 R1 findings. Outcome: R1 hits. Sample: known positives (XAUUSD `f_killLines`, 5 lines; plus planted cases) and the final file. Horizon: each integration. Baseline: validator (0 of 5 detected). Metric: recall; count in the final file. Test: exact. Pass: recall 5/5 and 0 in the final file.
- **Existing evidence:** Lint R1 detected 5/5 known lines; the validator reported "0 errors" on the same file (F23, run in this session).
- **APEX recommendation:** INCLUDE-CORE (rule plus lint gate). Overlaps with F10.
- **Sources:** `[J] language/user_defined_functions.md:20-35, 680-830, 1024-1060`; `[J] language/type_system.md:1261-1300`; `[M] pine-script-docs/language/user-defined-functions.md:811`; I2 D1; WSI S7.

### F10 · Declaration order (no forward references) and other v6 breaking changes
- **Classification:** E; strong.
- **Definition:**
  - "The function *can* access any global variables declared *above* its definition" (`[J] language/user_defined_functions.md:719`). A variable must be declared before a compound assignment is used on it (`[J] language/operators.md:251`). So nothing can be referenced before its declaration line.
  - The style guide: functions that depend on globals "must follow the global variable declarations in the code" (`[J] writing_scripts/style_guide.md`, function_declarations).
  - Other v6 breaking changes that APEX code must respect (`[J] migration_guides/to_pine_version_6.md`):
    - int division gives fractional results (`5/2 = 2.5`); use `int()`, `math.floor`, `math.round` (:330);
    - `timeframe.period` always has a multiplier (`"1D"`, not `"D"`) (:734);
    - no repeated parameters (:831);
    - `offset` must be simple (:849);
    - `linewidth ≥ 1` (:873);
    - `transp` is removed (:946);
    - no `[]` on literals or UDT fields (:584, :625).
  - **Duplicate declarations (spec §19).** A local variable that reuses an outer-scope name *shadows* it. The compiler gives only a **warning**, and the manual notes that shadowing is usually an unintended `=` where `:=` was meant (`[J] language/variable_declarations.md:766-770`). APEX treats every shadowing warning as a defect. *(R10 addition: spec §19 "No duplicate declarations" was not covered. No current lint detects shadowing; the TradingView compile warning list is the check.)*
- **Market mechanism:** None. The ordering rule forces a dependency-ordered file, which happens to match the APEX ∞ requirement of no circular dependencies (spec Part XIII).
- **Mathematical implementation:** The file order in §7.4 is a topological sort of the module graph. Each function lists the globals it reads in its doc comment (style guide). Lint R5 flags calls to user functions or methods before their definition; R6 flags function bodies that read globals declared below them.
- **Required data:** none.
- **Pine v6 availability:** Native. Feasible.
- **Proxy limitations:** None.
- **Useful when:** Always, and especially when several specialists contribute code.
- **Fails when:** A helper written for one module needs a global from a later module. Fix it by passing the value as a parameter.
- **Validation experiment:** V-F10. Hypothesis: lint R5 = R6 = 0 in the final file, and the TradingView compile shows no "undeclared identifier" errors. Pass: both 0.
- **Existing evidence:** Lint R5 = 0 and R6 = 0 on v2 and on the post-overhaul live file (F23). v2's `f_msg`-style helpers are already placed after their globals (study `competitors` COMP-2 Part C notes the same constraint).
- **APEX recommendation:** INCLUDE-CORE. Overlaps with F9 and with §7.4 (file layout).
- **Sources:** `[J] language/user_defined_functions.md:719`; `[J] language/operators.md:251`; `[J] writing_scripts/style_guide.md`; `[J] migration_guides/to_pine_version_6.md`.

### F11 · Non-repainting higher-timeframe read: `expr[1]` inside the request plus `lookahead_on`
- **Classification:** E (mechanism), strong; plus A (cost of getting it wrong), moderate (one own replication with a deliberately simple signal).
- **Definition:**
  - "The most reliable approach to achieve non-repainting results is to use an `expression` argument that only references past bars (e.g., `close[1]`) while using `barmerge.lookahead_on`" (`[J] concepts/other_timeframes_and_data.md:1398`). "The `[1]` offset … and the use of `lookahead = barmerge.lookahead_on` are interdependent. *Neither* can be removed" (`[J] concepts/repainting.md:189`).
  - Without the offset, `lookahead_on` "will return data from the future on historical bars" (`repainting.md:202-220`).
  - `lookahead_off` without the offset returns unconfirmed values on realtime bars and repaints after reload (`other_timeframes_and_data.md:192-250, 1378-1392`).
  - `lookahead_off` *with* `[1]` does not leak, but it updates at the HTF bar's *end* on history and at the start in realtime. Historical bars therefore lag one extra HTF bar compared with live (I2 §2.10, citing the same doc section).
  - `barstate.isconfirmed` "will not work when used in a `request.security()` call" (`[J] concepts/bar_states.md:102`).
- **Market mechanism:** HTF bias, prior-period levels and HTF FVGs feed target selection. A leaked HTF value makes historical statistics look prescient and invalidates every calibration in docs 12–13.
- **Mathematical implementation:**
  - `f_htfPack(params) => […computations…; [v1[1], v2[1], …]]`, requested as `request.security(tkr, f_tfSafe(tf), f_htfPack(params), lookahead = barmerge.lookahead_on)`.
    - `f_tfSafe(tf) = timeframe.in_seconds() > timeframe.in_seconds(tf) ? timeframe.period : tf` (v2 `v2:564-565`).
    - `tkr` is `syminfo.tickerid`, or the standard-chart ticker (F14).
  - **Knowable at:** the first chart bar of HTF bar N+1, for the final values of HTF bar N.
  - **Freshness variant (validated by logic, not yet by replay):** also return the *unshifted* value `v` and accept it only when `barstate.isconfirmed and time_close == time_close(tf)`, i.e. on the chart bar that closes the HTF bar. On history the unshifted `lookahead_on` value is the HTF bar's final value, and it is final at that close. On a realtime closing tick it carries the final developing value. `==` returns false on `na` (holidays, gaps), so those bars fall back to `[1]` (study `pine_eng` §5 struct-F2; integrated into v2 by the overhaul).
    - Caveat: on non-time-based charts `time_close` is `na` on the open realtime bar (`[J] concepts/time.md:740`), so the variant falls back safely.
    - Caveat: chart and requested feeds are independent processes, and "races" can occur on realtime bars (`other_timeframes_and_data.md:473-500`). V-F11b must test this.
- **Required data:** Chart symbol on the requested timeframe.
- **Pine v6 availability:** `request.security`, `barmerge.lookahead_on`, `time_close(tf)`. Feasible. One request per (symbol, timeframe) context.
- **Proxy limitations:** None for history. Realtime behaviour can only be confirmed by Bar Replay "Forward" or live (F18).
- **Useful when:** All HTF context: bias, dealing range, pivots, FVGs, prior-period OHLC.
- **Fails when:** A timeframe input below the chart timeframe is not clamped. Requests below the chart timeframe return a single intrabar and repaint (`repainting.md:192-200`).
- **Validation experiment:**
  - V-F11a = EXP-P1 (prefix-truncation, PineTS), restricted to the HTF tuple values.
  - V-F11b (TradingView, user step): Bar Replay Forward across 3 HTF closes on ES 5m with Day mode. The table bias must update on the closing chart bar of each HTF bar, equal the value seen after a reload, and never flicker on non-closing ticks.
  - Pass: 100% equality.
- **Existing evidence:**
  - Study `pine_eng` §2.2 (own replication; 6 CME futures, 1H bars, 2025-03 to 2026-04, about 33k signals): a daily-direction signal read honestly (`[1]` + `lookahead_on`) wins **49.6%** (range 47.6–51.3%) on a 1-ATR/10-bar first-touch test. The leaked read (`lookahead_on`, no offset) wins **59.5%** (58.6–60.8%). That is a +10 pp illusory edge. Grade: moderate (simple signal; it shows the size of the error class).
  - v2 uses the correct pattern in every call (`v2:782, 796, 923-925, 939, 981`; I1 §2.7 PASS).
- **APEX recommendation:** INCLUDE-CORE (one wrapper per context; the freshness variant is included only after V-F11b passes). Overlaps with F12 (budget) and F18 (bar states).
- **Sources:** `[J] concepts/other_timeframes_and_data.md:192-250, 473-500, 527-578, 1378-1455`; `[J] concepts/repainting.md:136-220`; `[J] concepts/bar_states.md:102`; study `pine_eng` §1.1, §2.2, §5.

### F12 · Request budget, tuple merging, UDT requests and dynamic requests
- **Classification:** E; strong.
- **Definition:**
  - Limits:
    - "up to 40 *unique* calls … or up to 64 unique calls" on Ultimate (`[J] writing_scripts/limitations.md:206`). Identical calls reuse data. Library calls always count (`:221`);
    - "All the `request.*()` function calls in a script taken together cannot return more than 127 tuple elements". A UDT object returns more values through one ID (`:275-306`);
    - `request.footprint` is limited to one unique call, on Premium and Ultimate only (`:219`).
  - The docs recommend staying "far *below*" 40 and merging same-context requests into one tuple. That "improve[s] the runtime … reduce[s] the script's memory usage and compiled size". The demo: 9→1 calls, 340.8 → 228.3 ms (`[J] writing_scripts/profiling_and_optimization.md:991-1070`).
  - Dynamic requests (the v6 default) can run in local scopes and loops with "series" contexts. But "scripts must request all required datasets while executing on **historical bars** … they **cannot** request a new context or evaluate a new expression" on realtime bars (`[J] concepts/other_timeframes_and_data.md:251-302`). The requested expression "**cannot** depend on" loop variables (`:368`).
  - `calc_bars_count` on a request limits its history and runtime (`profiling_and_optimization.md`, Note after :1064).
- **Market mechanism:** Every optional context (intermarket symbols, extra HTFs) spends budget. The Pine Screener caps requests at 5 (TradingView help 43000742437, as quoted by study `pine_eng` §1.22 and study `competitors` COMP-9; moderate, via search summary, not opened in this session).
- **Mathematical implementation:** The budget ledger is kept as a comment block at the top of Module 13. One row per call: context, elements, condition.
  - **Core (default on):**
    1. chart symbol × HTF (structure + FVG + prior-period OHLC merged into one UDT or tuple);
    2. × confirmation TF;
    3. × execution TF. When it equals the chart TF, skip the request: call the same series function on the chart and use its `[1]`-shifted outputs, which are equivalent and save one call;
    4. the 1H volume feed, or `security_lower_tf` above 1H.
    - Target: ≤ 5 unique calls with defaults.
  - **Optional:** each intermarket symbol adds 1 call (Module 14) with ≤ 4 elements; cap at 4 symbols.
  - **Tuple total:** Σ elements ≤ 100, leaving 27 elements of headroom under 127. Switch to a UDT request when one context exceeds about 20 elements.
  - **Merge rule:** two calls with identical (symbol, timeframe, lookahead, gaps, currency) are merged into one wrapper function (study `pine_eng` PENG-2: v2 lines 923 and 939 share a context).
  - Budget is fixed at compile and load time; no lag.
- **Required data:** none beyond F11.
- **Pine v6 availability:** Native. Feasible. Merging is S effort.
- **Proxy limitations:** The gain from a 2→1 merge is unquantified (study `pine_eng`, correction 2).
- **Useful when:** Adding any context.
- **Fails when:**
  - Requesting a new symbol only in realtime: runtime error (`:302`).
  - Requesting from a loop whose expression uses the loop index: compile error.
  - Exceeding 127 elements: compile error.
- **Validation experiment:** V-F12. Hypothesis: the final script uses ≤ 5 unique requests with defaults, ≤ 9 with all optional contexts on, and ≤ 100 tuple elements in total. Outcome: a static count (lint counter) confirmed by compile. Pass: all three bounds.
- **Existing evidence:**
  - v2 uses 6 calls (`v2:923, 924, 925, 939, 981, 982`) with 52 tuple elements (study `pine_eng` §1.7; re-counted by the lint, F23).
  - The post-overhaul live file uses 8 calls: it adds daily and weekly `[high[1], low[1]]` requests for the partial-period fix (`live:1019-1020`). Total about 62 elements (lint count).
  - Both are well under 40 and 127, but above the screener's 5.
- **APEX recommendation:** INCLUDE-CORE (budget ledger, merge rule). Pine Screener compatibility is RESEARCH-ONLY: the screener calculates only 500 bars, too few for calibrated components (study `pine_eng` §1.22). Overlaps with F11 and F13.
- **Sources:** `[J] writing_scripts/limitations.md:202-306`; `[J] writing_scripts/profiling_and_optimization.md:991-1070`; `[J] concepts/other_timeframes_and_data.md:48-90, 251-472, 952-1023`; study `pine_eng` §1.7, §1.22; study `competitors` COMP-9.

### F13 · Lower-timeframe data: `request.security_lower_tf`
- **Classification:** E; strong.
- **Definition:**
  - Returns an **array** of the expression for *all* available intrabars of each chart bar, sorted by time (`[J] concepts/other_timeframes_and_data.md:1024-1098`). A tuple expression returns a tuple of arrays.
  - Valid only for timeframes ≤ the chart's. Otherwise it raises an error, or returns `na` with `ignore_invalid_timeframe = true`.
  - Chart bars without intrabar data get an *empty array* (`:1094`).
  - Plan caps: 100K intrabars (non-professional plans), 125K (Expert), 200K (Ultimate). `calc_bars_count` limits a request (`[J] writing_scripts/limitations.md:261-271`).
  - `request.security` to a lower timeframe returns one intrabar, and on realtime bars "the last available value … as the realtime intrabar information … is not yet sorted" (`other_timeframes_and_data.md:583`).
  - Lower-timeframe requests are "**not** immune to repainting": the historical and realtime feeds differ and providers can revise data (`:1455-1504`).
- **Market mechanism:** Intrabar arrays let APEX resolve which of high or low came first inside a bar (the same-bar race in the ledger), approximate volume at price, and estimate intrabar path. These are still candle data, not ticks; spec Part XVII §25.4 forbids "exact tick-by-tick reconstruction" claims.
- **Mathematical implementation:**
  - Use: `[iH, iL] = request.security_lower_tf(tkr, ltf, [high, low], ignore_invalid_timeframe = true, calc_bars_count = ltfBarsIn)`, read only under `barstate.isconfirmed`.
    - **Pass `calc_bars_count` explicitly** (a simple int, e.g. an input defaulting to 100,000, the smallest plan cap). Without it, the request retrieves only "the number of chart bars available for the symbol and timeframe", i.e. the plan's chart-bar count, not the intrabar cap (`[J] reference/request.md:300`; `writing_scripts/limitations.md:269`). On a Basic plan and a 1H chart with 1-minute intrabars, that is about 5,000 / 60 ≈ 83 chart bars. This reading of the reference is unverified on TradingView. *(R10 addition.)*
  - Choose `ltf = timeframe.from_seconds(int(math.max(60, timeframe.in_seconds() / k)))` with k chosen so that chart bars × k ≤ intrabar cap / 2 over the calibration window. The `int()` is required: in v6, int ÷ int gives a fractional result (`to_pine_version_6.md:330-358`), and `timeframe.from_seconds()` takes an int (`[J] reference/timeframe.md:137-143`). The original formula without `int()` would not compile. *(R10 correction.)*
    - Worked sizing (R10, arithmetic): a 1H chart with a 5,000-bar window gives k ≤ 10 (6-minute intrabars) on the 100K cap, k ≤ 12 (5-minute) on Expert's 125K and k ≤ 20 (3-minute) on Ultimate's 200K. With a 10,000-bar window the Basic plan gets k ≤ 5 (12-minute intrabars).
  - Race resolution: first index j where `iH[j] ≥ target`, versus first index where `iL[j] ≤ stop`. Ties within one intrabar remain "ambiguous" and are counted (study `pine_eng` PENG-9).
  - Coverage flag: `ltfOK = iH.size() > 0`. When it is false, fall back to the candle-colour rule.
  - Knowable at the chart bar's close.
- **Required data:** Intrabar OHLC (and volume for profiles).
- **Pine v6 availability:** Native; costs one request and the intrabar budget. Feasible, with partial coverage on long histories.
- **Proxy limitations:** Intrabars are candles. Two levels touched in the same intrabar stay ambiguous. Older history may have no intrabars at all, so coverage differs by bar age and statistics mix two regimes.
- **Useful when:** Ledger race resolution; volume-at-price approximation on charts above 1H (v2 `v2:982, 999-1008`).
- **Fails when:** The chart timeframe is at or below the requested lower timeframe (`na` everywhere); or the intrabar cap leaves the older part of the calibration window uncovered.
- **Validation experiment:** V-F13. Hypothesis: with intrabar resolution on, the share of ledger trials resolved by assumption ("ambiguous") falls below 1% on 1H charts, and hit-rate estimates change by less than their 95% CI half-width compared with the colour rule. Outcome: AMBIG share; hit % with and without. Sample: 6 CME futures, 1H, 1 year (local data, Python replica). Horizon: trials of H = 30 bars. Baseline: colour rule. Metric: AMBIG %; Δhit. Test: two-proportion z-test. Pass: AMBIG < 1% and |Δhit| below the CI half-width. If Δhit is large, the colour rule biases the ledger and resolution becomes core.
  - **R10 caveat: the AMBIG < 1% bar is plan-dependent.** R10 measured the share of chart bars whose high and low print inside the same intrabar, by intrabar size. Data: 6 CME futures (ES, NQ, YM, RTY, GC, CL), 1-minute ground truth, 2026-01-20 to 2026-04-15; script `scratchpad/r10_18/ltf_ambig.py`.

    | Chart TF | Intrabar | Bars | Same-intrabar share |
    |---|---|---|---|
    | 5m | 1m | 97,254 | 3.93% |
    | 1H | 1m | 8,092 | 0.06% |
    | 1H | 5m | 8,125 | 0.84% |
    | 1H | 6m | 8,134 | 1.08% |
    | 1H | 10m | 8,162 | 2.99% |
    | 4H | 1m / 5m / 15m | 2,110-2,133 | 0.05% / 0.24% / 1.36% |

    - With the sizing rule above, the Basic plan's 6-minute intrabars (5,000-bar window) give about 1.1%, so the pass bar is met only with intrabars of 5 minutes or less (Expert/Ultimate, or a shorter window).
    - On 5m charts, even 1-minute intrabars leave about 3.9% ambiguous.
    - Report AMBIG per plan and timeframe against these offline rates instead of one universal 1% threshold.
    - These counts are of chart bars (high and low in the same intrabar), not ledger trials. A trial is ambiguous whenever *one intrabar spans both of its levels*. That can happen even when the bar's high and low print in different intrabars, so trial-level AMBIG can be *higher* than these shares. It is unmeasured; V-F13 must measure it directly.
- **Existing evidence:** Study `pine_eng` §2.1 (own replication; CME ES, NQ, YM, RTY, GC, CL 1-minute bars, 2026-01-20 to 2026-04-15):
  - the colour rule orders high and low correctly **88.1%** (5m, n = 97,230 bars) to **88.6%** (1H, n = 8,092), versus 80.5–81.8% for the open-proximity rule;
  - both extremes print inside the same 1-minute bar on 3.9% of 5m bars and ≤ 0.1% of 1H bars.
  - **R10 extension (open question 8), own replication this session, same method** (`scratchpad/r10_18/order_rules_lab2.py`; data lab files `apex/validation/data/{ES,6E,BTC}_1m.csv.gz`). Values are the share of unambiguous bars where each rule orders high and low correctly, colour vs TradingView:
    - ES (control), 2026-01-20 to 2026-04-15: 5m 0.881 vs 0.809 (n = 16,055), reproducing the study;
    - 6E (an FX future), 2026-03-08 to 2026-04-15: 5m 0.878 vs 0.829 (n = 7,151); 1H 0.886 vs 0.814 (n = 639); 4H 0.940 vs 0.837 (n = 166);
    - BTC (crypto), 2025-06-01 to 2026-11-29: 5m 0.910 vs 0.822 (n = 150,059); 15m 0.894 vs 0.808 (n = 52,233); 1H 0.883 vs 0.795 (n = 13,103); 4H 0.871 vs 0.797 (n = 3,277).
    - The colour rule wins in every cell. Grade: moderate (one crypto pair; one FX future over 5 weeks). Spot FX remains untested, because the data lab has no 1-minute spot FX.
- **APEX recommendation:** INCLUDE-OPTIONAL (off by default): race resolution in the ledger and calibration; the volume-profile feed above 1H as in v2. Overlaps with F12 (budget) and doc 08 (volume at price).
- **Sources:** `[J] concepts/other_timeframes_and_data.md:579-614, 1024-1246, 1455-1504`; `[J] writing_scripts/limitations.md:261-271`; study `pine_eng` §1.14, §2.1, PENG-9.

### F14 · Feeds, time axes, chart types and ticker contexts
- **Classification:** E; strong (mechanism), unknown prevalence.
- **Definition:**
  - Intraday and EOD feeds can differ in volume (block or OTC trades in EOD) and slightly in price; EOD feeds exclude extended hours (`[J] concepts/other_timeframes_and_data.md:473-498`).
  - Requested series are aligned to the chart's time axis: BTC requested on SPY "will contain gaps" (same section).
  - `syminfo.tickerid` "can also include information about data modifications such as dividend adjustment, non-standard chart type" (`[J] reference/syminfo.md:807-819`). A Heikin Ashi chart's requests therefore inherit synthetic candles.
  - `chart.is_standard` is false on Renko, Kagi, Line break, Point & figure, Range and Heikin Ashi (`[J] reference/chart.md:71-75`).
  - `ticker.new` / `ticker.modify(tickerid, session, adjustment, backadjustment, settlement_as_close)` build explicit contexts. Back-adjustment and settlement default to *inherit* (`[J] reference/ticker.md:130-196`).
  - The manual classes "strategies that execute on non-standard charts" as an "unacceptable" form of repainting (`[J] concepts/repainting.md:5-27`).
  - `syminfo.main_tickerid` keeps the chart's ticker even inside a request context (`syminfo.md:102-108`).
- **Market mechanism:** Futures continuous contracts gap at rolls unless back-adjusted. HA closes are (O+H+L+C)/4, which distorts close-based structure rules (study `pine_eng` §1.12: BOS/CHoCH, reclaim, iFVG inversion and breaker flip are "distorted", not "fiction").
- **Mathematical implementation:**
  - `stdChart = chart.is_standard` (simple bool).
  - `tkr = stdChart ? syminfo.tickerid : ticker.new(syminfo.prefix, syminfo.ticker, syminfo.session)` is the FAQ pattern (`[J] faq/general.md`). Caveat: adjustment and back-adjustment then follow the *symbol default*, not the user's chart setting (`ticker.md:177-178`).
  - On non-standard charts: show a warning row, suppress confirmed BUY/SELL and the calibration ledger, and keep context display only (study `pine_eng` PENG-3).
  - The chart's own `ta.atr` and OHLC remain synthetic on HA. Rebuilding true range from requested real OHLC is possible but invasive (same source); APEX warns instead.
- **Required data:** Chart type; ticker modifiers.
- **Pine v6 availability:** Native. Feasible.
- **Proxy limitations:** No Pine variable reports whether the chart uses back-adjusted continuous data, beyond what `ticker.modify` sets explicitly.
- **Useful when:** Futures roll handling; non-standard chart guard; intermarket gaps.
- **Fails when:** Distances measured across an unadjusted roll gap (ATR and pivot geometry jump); intermarket correlations computed on misaligned sessions.
- **Validation experiment:** V-F14 (TradingView, user step): load ES1! with back-adjustment on and off, and HA versus candles. Hypothesis: with HA, the guard suppresses all confirmed signals and the ledger; with candles, outputs match the standard run exactly. Pass: 0 confirmed signals on HA; identical outputs on candles before and after the toggle.
- **Existing evidence:** v2 has no `chart.is_standard` guard; all 6 requests inherit the HA context (study `pine_eng` G22).
- **APEX recommendation:** INCLUDE-CORE (guard plus warning); EXCLUDE an HA real-OHLC rebuild (cost greater than value). Overlaps with Module 01.
- **Sources:** `[J] concepts/other_timeframes_and_data.md:473-526, 1247-1377`; `[J] reference/syminfo.md`; `[J] reference/chart.md:71-75`; `[J] reference/ticker.md`; `[J] faq/general.md`; `[J] concepts/non_standard_charts_data.md`; study `pine_eng` §1.12, PENG-3.

### F15 · Drawing budgets and `max_*_count` declarations
- **Classification:** E; strong.
- **Definition:**
  - "The maximum number of `line`, `box`, and `label` IDs is 500, and the maximum number of `polyline` IDs is 100". The default is about 50 each, set with `max_lines_count`, `max_boxes_count`, `max_polylines_count` and `max_labels_count` (`[J] writing_scripts/limitations.md:133-135`). The reference calls the limits "approximate; the script might display more drawings than specified" (`[J] reference/core.md:163ff`).
  - Objects whose properties are `na` still count (`limitations.md:145`).
  - Beyond the limit the oldest objects are garbage-collected (`[J] visuals/lines_and_boxes.md:1217-1248`).
  - Tables: at most nine, one per position; a new table at the same position replaces the old one (`limitations.md:198-200`).
  - A polyline connects up to 10,000 points (9,999 segments) and has **no setters** (`lines_and_boxes.md:819, 913, 1140`).
  - `hline`, `line.new`, `label.new`, `table.new` and `box.new` do not use plot counts (`limitations.md:48-55`).
  - Drawings cannot be created inside `request.*()` contexts or with `indicator(timeframe = …)` (`lines_and_boxes.md:1254-1258`).
- **Market mechanism:** Spec §17 forbids "dozens of liquidity boxes" by default. The budget is also a correctness issue: garbage collection silently deletes the *oldest* object, which can be the active target box if it was created long ago and many newer objects exist.
- **Mathematical implementation:**
  - Declare `max_lines_count = 500, max_boxes_count = 500, max_labels_count = 500, max_polylines_count = 100` (or the worst-case need plus a margin). Then enforce *script-side* caps far below them, so that garbage collection never runs.
  - Per-layer caps (sum ≤ 80% of each budget):
    - Clean default: target box 1, glow lines 5, tether 1, label 1, forecast polyline 1, signal labels capped at N_sig ≤ 50 (FIFO);
    - Optional layers: each "show last N per side".
  - Worst-case audit: lines_max = Σ over layers of (max objects per layer). Recompute it whenever a layer is added.
  - BUY/SELL markers use `plotshape` (plot counts, no drawing budget, the full history visible). They are not labels, unless tooltips are needed.
- **Required data:** none.
- **Pine v6 availability:** Native. Feasible.
- **Proxy limitations:** None.
- **Useful when:** Every visual layer.
- **Fails when:** Signal labels are created on every historical signal without a cap. Garbage collection then deletes the active target's objects. Or `na`-coordinate "hidden" objects pile up and consume the budget.
- **Validation experiment:** V-F15. Hypothesis: with every optional layer on, on BTCUSD 1m with 20k bars, the peak live object count per type is ≤ 80% of the declared maximum, and the active target's objects are never garbage-collected. Outcome: per-type counts from `line.all`, `box.all` and `label.all` sizes logged on the last bar; a check that the active target's box ID is still valid. Sample: 4 reference charts × all layers on. Pass: all counts ≤ 0.8 × budget; the target is always present.
- **Existing evidence:** v2 declares 500/500/500 (`v2:31-32`). The overhaul audit estimated the worst case at about 163 boxes, 150 lines and 108 labels (study `pine_eng` G28).
- **APEX recommendation:** INCLUDE-CORE. Overlaps with F16.
- **Sources:** `[J] writing_scripts/limitations.md:31-200`; `[J] visuals/lines_and_boxes.md:5-25, 815-1260`; `[J] visuals/tables.md:5-30`; `[J] reference/core.md:163-202`.

### F16 · Object lifecycle: rollback, deletion, update-in-place and coordinates
- **Classification:** E; strong (mechanism), moderate (cost magnitudes).
- **Definition:**
  - On realtime bars, objects created before the closing tick are deleted at rollback; "Only the last label created before the realtime bar's close will be committed" (`[J] visuals/text_and_shapes.md:466-478`; `[J] visuals/lines_and_boxes.md:1199-1215`). For objects referenced by `var` variables, rollback "reverts any changes … that occur on the open bar" (`[J] language/execution_model.md:399-409`).
  - Setters are "typically less computationally expensive" than delete plus new. In the Profiler demo, `box.new()` took "close to **double**" the combined time of two setters (`[J] writing_scripts/profiling_and_optimization.md:1072-1118`).
  - Historical drawing updates are "never visible", so update only on the last bar (`:1120ff`; `[J] visuals/tables.md:620-635` for tables).
  - x-limits: `xloc.bar_index` "no further than 500 bars into the future or 10,000 bars into the past" (`lines_and_boxes.md:1250-1252`; `limitations.md:377-381`). `xloc.bar_time` avoids the past limit. `time(tf, bars_back = −1 … −500)` gives expected future timestamps (`[J] concepts/time.md:720-735`).
  - Reassigning a reference-type variable does **not** delete the old object (`[J] language/type_system.md:1203-1225`).
- **Market mechanism:** None directly. Users judge quality partly by stability: a label that blinks or loses its tooltip each tick reads as "jumpy" (study `ux_design` §1.14: tooltip loss is a hypothesis, unverified).
- **Mathematical implementation:**
  - **Fixed-count visuals** (target box, glow lines, tether, label, table): `var` objects created once (on `barstate.isfirst` or at declaration with `na` coordinates). On `barstate.islast`, move and restyle them with setters. Hide them by setting transparent colours or empty text, never by deleting. The open-source "hide pattern" is `label.new(na, na, "", style = label.style_none)` (study `ux_design` §1.14, seen in 10 of 24 surveyed files).
  - **Variable-count visuals** (zones, signal labels): `var array<T>` pools with FIFO caps. Delete exactly when the domain object dies (mitigated, expired). The object handle is stored on the domain UDT (v2's `Zone.bx`, `Zone.ce`; `v2:351-361, 1622-1623, 1638-1639`).
  - **Polylines** (forecast path, cone): delete and recreate on `barstate.islast` only, because there are no setters (`lines_and_boxes.md:1140`).
  - **Coordinates:** past x is clamped by `f_x` (F7); future x = `bar_index + h` with h ≤ 500 enforced by the input's `maxval` (the forecast horizon input's maximum is 500 at most; spec §14 asks 20–120). If absolute time anchoring is needed, use `xloc.bar_time` with `time("", bars_back = −h)`.
  - **Confirmation timing:** objects tied to confirmed events are created on the confirmed bar, at the bar where the event became known. "Plotting in the past" at the pivot bar is optional and labelled (`[J] concepts/repainting.md:238-266`).
- **Required data:** none.
- **Pine v6 availability:** `*.set_*`, `*.delete`, `*.all`, `chart.point`. Feasible.
- **Proxy limitations:** The visual benefit (no flicker, persistent tooltip) can only be judged on TradingView.
- **Useful when:** Every on-chart object.
- **Fails when:**
  - Setter code forgets a style switch, so stale objects remain visible (risk named by study `pine_eng` PENG-5).
  - A future x beyond +500 raises an error.
  - An anchor older than the `time` buffer raises RE10143 in realtime.
- **Validation experiment:** V-F16. Hypothesis: per realtime tick, the setter design creates 0 new objects for fixed-count visuals, and its rendered output is pixel-identical to the delete-and-recreate design on the last bar. Outcome: count of `*.new` calls per tick (Profiler execution counts on the creation lines); screenshot diff. Sample: 200 Bar Replay Forward ticks on ES 1m. Baseline: v2 (8 objects recreated per tick in Clean; study `pine_eng` §1.6). Pass: 0 creations per tick, and visual identity confirmed by the user.
- **Existing evidence:**
  - v2 deletes and recreates 8 Clean objects per tick (`v2:2132-2141, 2214-2226`). That is functionally correct under rollback (study `pine_eng` §1.2).
  - iFVG boxes already use `box.set_right` on tail bars (`v2:1639-1641`).
  - No backpainted objects exist (study `smc_impl` §1.14).
- **APEX recommendation:** INCLUDE-CORE: persistent objects with setters for fixed-count visuals; pools for variable-count; polyline redraw on the last bar; render only on the last bar. Overlaps with F15 and F18.
- **Sources:** `[J] visuals/lines_and_boxes.md`; `[J] visuals/text_and_shapes.md:196-480`; `[J] visuals/tables.md:567-640`; `[J] writing_scripts/profiling_and_optimization.md:1072-1198`; `[J] language/execution_model.md:399-409`; `[J] concepts/repainting.md:238-266`; study `ux_design` §1.4, §1.14; study `pine_eng` PENG-5.

### F17 · Alerts: `alert()` versus `alertcondition()`, frequencies and deduplication
- **Classification:** E; strong.
- **Definition:**
  - "Alerts only trigger in the realtime bar" (`[J] concepts/alerts.md:22`).
  - When an alert is created, "TradingView saves a mirror image of the script and its inputs, along with the chart's main symbol and timeframe to run the alert on its servers. Subsequent changes to your script's inputs or the chart will thus not affect running alerts" (`:23`).
  - `alert(message, freq)`: series string message; `freq` ∈ `alert.freq_once_per_bar` (default), `alert.freq_once_per_bar_close`, `alert.freq_all`. It is allowed in local scopes and uses no plot count (`[J] reference/core.md:46-79`).
  - `alertcondition(condition, title, message)`: const strings, global scope only, one plot count each, frequency chosen by the user. Dynamic values come only through placeholders: `{{plot_0}}`…`{{plot_19}}` ("only one of the first 20 plots can be used") or `{{plot("title")}}` with the message in single quotes (`alerts.md:336-385`; `core.md:81-105`).
  - "The simplest way to avoid this type of repainting is to configure the triggering frequency of alerts so they only trigger on the close of the realtime bar" (`alerts.md:387-396`).
  - The platform throttle "If a script alert triggers more than 15 times in 3 minutes, it automatically stops" is quoted by study `competitors` §1.7 from TradingView support 43000690939. That is moderate evidence, via search summary, not opened in this session.
- **Market mechanism:** Spec §18 requires alerts that "correspond to actual confirmed conditions" and "do not trigger duplicate alerts on every candle". Alert fatigue is a documented human-factors cost; study `competitors` §1.7 cites medical-domain meta-analyses (override rates about 80–90%), with transfer to trading assumed.
- **Mathematical implementation:**
  - **Event model.** Each alert event is `e = (class, entityId, barTime)`. Fire when the event's condition becomes true on a **confirmed** bar and `lastAlertId[class] != entityId` (or a state transition occurs). Then set `lastAlertId[class] := entityId` (a `var` int).
  - **Frequency.**
    - Confirmed events use `alert.freq_once_per_bar_close`.
    - One live event class is allowed: a trade-through of an already-announced level. It may use `alert.freq_once_per_bar` *only if the condition is intrabar-monotone*: once `high > L` is true during a bar it stays true, because the bar's high cannot decrease, and L is a committed value from the previous bar.
    - Close-based conditions (reclaim, acceptance, signal states) are not monotone and must never fire intrabar.
    - Never use `alert.freq_all` (throttle).
  - **Gating.** Live alerts only for targets that were announced (study `competitors` COMP-2 Part A found v2's sweep alert fires for never-shown targets when Minimum PoT > 0).
  - **Message.** It includes `syminfo.tickerid`, `timeframe.period`, the event, prices rounded with `str.tostring(x, format.mintick)`, and the score kind ("Draw Score", never "probability" unless calibrated). JSON option: build numbers with `str.tostring`, never `str.format`, whose default pattern adds thousands separators (study `competitors` §1.7).
  - **alertcondition set.** One per spec §18 event class (BUY, SELL, STRONG BUY, STRONG SELL, NEUTRAL transition, new target, target reached, sweep, reclaim, forecast changed, forecast invalidated) = 11 plot counts. Messages are const, with `{{plot("…")}}` referring to stable plot titles among the first 20 plots.
    - *(R10 note.)* The mirror documents the 20-plot restriction only for the indexed `{{plot_0}}`…`{{plot_19}}` form. For `{{plot("title")}}` it states no index limit (`alerts.md:303, 362-365`). Keeping title placeholders within the first 20 plots is a conservative design choice, not a documented limit.
  - **Duplicate prevention between mechanisms.** Document that users should create *either* one "Any alert() function call" alert (filtered by per-class input toggles) *or* individual alertcondition alerts. Both fire on the same bar if both exist.
- **Required data:** none.
- **Pine v6 availability:** Native. Feasible. alertcondition calls cost plot counts (F20).
- **Proxy limitations:** Alert behaviour exists only in realtime and on the server. Offline tests can only verify the condition series.
- **Useful when:** All spec §18 alerts.
- **Fails when:**
  - The user changes inputs without recreating the alert: the server keeps the old mirror (`alerts.md:23`).
  - The server's alert history grows from creation and diverges from a reloaded chart (F19).
  - An intrabar, non-monotone condition fires and later disappears (the user's earlier buy/sell indicator did this, I2 §3 "realtime repaint").
- **Validation experiment:** EXP-P6 (§8). Outline: in Bar Replay or live, over 3 sessions, count alerts per (class, entity, bar). Pass:
  - ≤ 1 per event;
  - 0 alerts for unannounced targets;
  - 0 intrabar alerts from close-based conditions;
  - every alert's (class, entity) also appears in the confirmed historical series after a reload.
- **Existing evidence:**
  - v2: 4 `alert()` calls (3 at bar close; the live sweep at once-per-bar) and 4 `alertcondition()` calls (`v2:2079-2093`).
  - Gaps: no timeframe in messages, the ungated sweep, static messages (study `competitors` COMP-2).
  - The early DOL engine used 13 alertconditions and 12 `alert()` calls (I1; lint count in F23).
- **APEX recommendation:** INCLUDE-CORE (the event model above). Overlaps with Module 23 (only confirmed signals reach Module 24) and F20 (plot counts).
- **Sources:** `[J] concepts/alerts.md:1-396`; `[J] reference/core.md:44-106`; study `competitors` §1.7, COMP-2; study `pine_eng` §1.10, PENG-12; I2 §3.

### F18 · Bar states and realtime rollback semantics
- **Classification:** E; strong.
- **Definition** (`[J] concepts/bar_states.md:13-110`):
  - `barstate.isconfirmed`: true on all historical bars and on a realtime bar's closing update. It does not work inside `request.security`.
  - `barstate.isrealtime`: true for realtime updates.
  - `barstate.islast`: true on the chart's last bar, including every realtime tick.
  - `barstate.isnew`: true on all historical bars but only on the *opening* tick in realtime. The manual: "on historical bars, `barstate.isnew` is `true` on the bar's `close`, yet in realtime, it is `true` on the bar's `open`" (`[J] concepts/repainting.md:228`).
  - `barstate.islastconfirmedhistory`: the last historical bar.
  - `barstate.ishistory`.
  - An indicator executes once per realtime update. After each unconfirmed execution, rollback restores committed state (`[J] language/execution_model.md:365-480`). Exceptions to rollback: `varip`, Pine Logs, alert logs and runtime errors (`:411-418`).
- **Market mechanism:** The spec's "confirmed-bar signals by default" (§19.1) equals: every decision that becomes a historical record is computed under `barstate.isconfirmed`. That state is the only one that "**will** reproduce on historical bars" (`repainting.md:228`). Lag versus repaint: a pivot drawn late at its true bar is lag; a drawn level that changes is repaint (study `competitors` §1.10).
- **Mathematical implementation:**
  - Two output types.
    - **Confirmed:** `xC` is updated only inside `if barstate.isconfirmed`. It feeds signals, lifecycle, the ledger and confirmed alerts.
    - **Provisional:** `xLive` is recomputed every tick from committed state plus the open bar. Display only; it is visibly marked (a hollow marker, "live" in the tooltip) and is OFF by default where it could look like a signal.
  - The engine gate is `if barstate.isconfirmed and dataOK` (v2: `v2:1518`).
  - Rendering runs under `if barstate.islast` (v2: `v2:2111, 2132`). Historical drawing updates are skipped except on tail bars (v2 `tailBar`, `v2:1525`).
  - Never use `barstate.isnew` or `barstate.isrealtime` in decision logic. Counters and cooldowns use `bar_index` arithmetic (I2 §2.10 found a legacy cooldown on `isnew`).
  - Heavy one-off work runs on `barstate.islastconfirmedhistory` (`bar_states.md:104-108`).
- **Required data:** none.
- **Pine v6 availability:** Native. Feasible.
- **Proxy limitations:** PineTS's changelog lists rollback and "`isrealtime` false when the market is closed" (study `pine_eng` §1.17), but that changelog describes 0.14.0. The installed 0.13.1 reads `barstate.isrealtime = true` and `ishistory = false` on the last bar of a closed dataset (R-4). It also has the streaming rollback defect (R-6), and it has no "confirmed realtime" state for HTF requests (R-12) (`apex/research/OFFLINE_TOOLCHAIN.md` §5). The `barstate.isconfirmed` gate is unaffected. It is still an emulator; Bar Replay is the official realtime reproduction (study `pine_eng` §1.21, citing RE10143.md). *(R10 correction.)*
- **Useful when:** Always.
- **Fails when:**
  - A live metric decides visibility. v2's `dolShown` comes from the live PoT; it matters only when Minimum PoT > 0 (study `pine_eng` PENG-4).
  - A confirmed alert reads a provisional value.
- **Validation experiment:** EXP-P1 (prefix-truncation repaint test) and EXP-P3 (Bar Replay parity); see §8.
- **Existing evidence:** v2: the engine is gated (`v2:1518`). Live by design: the PoT readout (`v2:2062-2068`) and the sweep alert (`v2:1504-1509, 2084-2085`). I1 §2.7 lists v2 as PASS with known lag (bias one HTF candle stale; fixed by struct-F2).
- **APEX recommendation:** INCLUDE-CORE (confirmed and provisional typing, naming suffix `Live`, §7.4). Overlaps with F6, F11 and F17.
- **Sources:** `[J] concepts/bar_states.md`; `[J] language/execution_model.md:125-480`; `[J] concepts/repainting.md:55-135, 222-237`; study `pine_eng` §1.2; study `competitors` §1.10.

### F19 · Dataset start point and reload / alert / replay parity
- **Classification:** E; moderate (mechanism documented). Magnitude for v2: A, moderate, measured offline in PineTS after this document was first written (see Existing evidence). *(R10 update.)*
- **Definition:**
  - Chart history starts at plan-dependent bar counts (40,000 Ultimate; 25,000 Expert; 20,000 Premium; 10,000 Essential and Plus; 5,000 others) and aligns to period boundaries:
    - 1–14 min to the week;
    - 15–29 min to the month;
    - 30–1439 min to the year;
    - daily and above to the first data point.
    - "Changes in calculation results in early bars can ripple through all the other bars" (`[J] concepts/repainting.md:268-297`; `[J] writing_scripts/limitations.md:412-420`).
  - Providers revise realtime bars once they become historical (`[J] language/execution_model.md:562`).
  - A running alert's bar count grows from creation (TradingView support 43000773984, via study `pine_eng` §1.10, search summary; moderate).
  - `calc_bars_count` (const int) adds a "Calculated bars" input and starts calculation that many bars before the last bar (`[J] reference/core.md:163ff`).
- **Market mechanism:** Path-dependent state makes the chart, the server alert and Bar Replay start from different bars. Examples: pools carried from early history, cumulative calibration multipliers, challenger hysteresis. They can then pick different targets from the same prices. The user would see "the alert named a target my chart does not show".
- **Mathematical implementation:**
  - (a) Every learned quantity uses exponentially decayed sums: `S_t = λ·S_{t−1} + x_t`, with λ = 0.99. The effective memory is 1/(1−λ) ≈ 100 events. Two runs that start at different points converge geometrically once they share about 3/(1−λ) = 300 events (study `pine_eng` PENG-10).
    - **R10 correction: λ = 0.99 conflicts with the calibration documents' minimum samples, so it cannot be the default.** A decayed learner's sum of weights is W = 1/(1−λ) and its Kish effective sample is n_K = (1+λ)/(1−λ); a start-point difference shrinks as λⁿ after n shared events. R10 recomputed these (`scratchpad/r10_18/decay_ess.py`):

      | λ | W | n_K | n for 5% residual | n for 1% |
      |---|---|---|---|---|
      | 0.99 | 100 | 199 | 298 | 458 |
      | 0.998 | 500 | 999 | 1,496 | 2,300 |
      | 0.999 | 1,000 | 1,999 | 2,994 | 4,603 |

      - With λ = 0.99 the learner can never hold the ≥ 2,000 resolved outcomes that doc 13 requires before showing an ECE (`13_probability_calibration.md` §3.8, display rule), nor the ≥ 1,000 outcomes E4 requires for a learned % (HANDOFF, E4 minimum-n).
      - Reaching n_K ≥ 2,000 needs λ ≥ 0.999, which then needs about 3,000 shared events to converge to a 5% residual. At doc 13's probe density (2,477-3,473 probes per 5,000 bars) that is about 4,300-6,000 bars, more than the 5,000-bar Basic-plan history.
      - So start-point parity and the display minima cannot both be met by one decayed sum. Module 21 must set λ per quantity from doc 13's minimum-n. Learned quantities must enter plotted values only through doc 13's shrinkage to the prior (m = 30), so that residual start-point differences move plotted values by less than display resolution. Ledger and calibration displays that cannot converge are labelled "history-dependent".
    - A 5% residual is not agreement: a residual difference still flips any decision whose margin is smaller than it (near-ties in target ranking).
  - (b) **R10 correction: a `last_bar_index`-relative window is itself a source of reload dependence.** The original rule was `inCalc = bar_index ≥ last_bar_index − calcBars`. That window's start moves with the end of the loaded history, so a reload changes past outputs. Measured on frozen v2 in PineTS (NQ 1h, N = 6,271, default `calcBars = 5000`): reloading 13 to 500 bars later changed DOL Price on 186-779 past bars and DOL Score on 4,165-4,618 bars. With `calcBars = 20000` (window covering all bars) the same runs were identical (`apex/research/OFFLINE_TOOLCHAIN.md` §4.4 a-b). Rule:
    - confirmed state that feeds plotted values, signals or alerts is computed on every bar (bounded memory, warm-up counted from bar 0) and never gated by `last_bar_index`;
    - a `last_bar_index` window may scope only rendering and *displayed* window statistics, which are labelled "last N bars" (d);
    - the platform's `calc_bars_count` moves the start point with each load in the same way, so it is a performance lever only, not a parity fix.
  - (c) Cross-run identities are keyed on (kind, price, anchor time), never on run-local ids (study `pine_eng` G35).
  - (d) Displayed statistics state their window ("last N bars").
- **Required data:** none.
- **Pine v6 availability:** Native. Feasible.
- **Proxy limitations:** The server-alert start point cannot be reproduced offline.
- **Useful when:** Calibration (Module 21), the ledger, and every hysteresis or commitment rule.
- **Fails when:** Cumulative, unbounded learners are used (v2 `f_calMult`, `f_raceAdj`; `v2:1366-1382`).
- **Validation experiment:** EXP-P2 (§8): start-point parity with N versus N−1000 calculated bars. Pass: ≥ 98% of the last 1,000 confirmed bars agree on (kind, price, anchor time) of the active target, and the first disagreement dies out within 2·H bars. The harness exists: `apex/validation/pine/repaint_test.mjs --mode start` (OFFLINE_TOOLCHAIN §9).
- **Existing evidence:** *(R10 update: now measured; the original said "mechanism only, none measured" (study `pine_eng` PENG-10, I1 §2.7).)* `apex/research/OFFLINE_TOOLCHAIN.md` §4.4c ran PENG-10 Step 1 on frozen v2 in PineTS 0.13.1 (NQ 1h, N = 6,271; DOL Price as the target proxy):
  - start 250 / 1,000 bars later: target-price agreement over the last 1,000 bars 99.7% / 96.4%; DOL Score 0% / 0%. Disagreements persist for 5,611 / 5,013 bars, not the ≤ 60 allowed. **v2 fails the rule.**
  - Calibration off: 99.9% / 99.6% target agreement and 98.3% / 95.3% DOL Score, but disagreements still persist. A second path-dependent component remains. The candidates (race adjustment, challenger hysteresis, pool trimming before `inCalc`, the empirical PoT) are hypotheses, not isolated.
  - Grade: moderate (one instrument, one timeframe, PineTS semantics). Classification of the magnitude: A.
- **APEX recommendation:** INCLUDE-CORE (bounded memory plus the parity test as a release gate). Overlaps with Module 21 and F18. *(R10: bounded memory is necessary but, per the calibration-off run above, not sufficient; every path-dependent rule (hysteresis, pool trimming, windows) must be either memory-bounded or removed from plotted outputs, and EXP-P2 isolates them one at a time.)*
- **Sources:** `[J] concepts/repainting.md:268-303`; `[J] language/execution_model.md:482-632`; `[J] reference/core.md:163ff`; study `pine_eng` §1.16, PENG-10.

### F20 · Execution, compile, size, plot and log budgets; the Pine Profiler
- **Classification:** E; strong for the documented numbers; C/weak for plan time budgets (undocumented).
- **Definition:** Documented numbers in `[J] writing_scripts/limitations.md`, unless noted:
  - **Total execution time:** "varies with account types". No number is given (:25). The "20 s / 40 s / 100 s" figures circulating come from older docs and a third-party library: graded weak, do not rely on them (study `pine_eng` §1.8).
  - **Loops:** 500 ms per loop per bar (:29).
  - **Compilation:** 2-minute limit; "after three consecutive warnings a one-hour ban on compilation attempts is enforced" (:21).
  - **Size:** ≤ 100,256 IL tokens after optimisation, and unused code is discarded (:314-318); imported libraries ≤ 1 million tokens (:314); ≤ 1,000 variables per scope, and ternary branches are not scopes (:348-350); compilation request ≤ 5 MB, where "script inputs are counted separately" (:354-361).
  - The scope-count limit (550) was removed in February 2025 (`[J] release_notes.md:592`).
  - **Plots:** ≤ 64 plot counts (:35).
    - Counted: `plot`, `plotarrow`, `plotbar`, `plotcandle`, `plotchar`, `plotshape`, `alertcondition`, `bgcolor`, `barcolor`, and `fill` only with a series colour.
    - One call can use up to 7 counts, e.g. `plot` with a series colour uses 2 (:56-131).
  - **Strings:** up to 40,960 characters (`[J] concepts/strings.md:7`).
  - **Pine Logs:** 10,000 historical logs displayed (`[J] writing_scripts/debugging.md:1053`).
  - **Inputs:** the mirror states **no** numeric cap on the number of inputs. They count toward the 5 MB request (:361). No input limit is asserted here.
  - **Profiler:** per-line and per-block runtime and execution counts. Its overhead can push a near-limit script over, so profile on fewer bars (`calc_bars_count`) (`[J] writing_scripts/profiling_and_optimization.md:17-760, 1678-1740`).
- **Market mechanism:** A timeout is the worst possible user experience ("it doesn't run"). A token overflow blocks compilation entirely.
- **Mathematical implementation:**
  - **Plot budget:** visible BUY/SELL markers (4 `plotshape`, simple colours) + data-window outputs (≤ 20; the first 20 plots form the stable alert-placeholder contract) + 11 alertconditions = ≤ 35 of 64. Every plot colour must be simple or input-qualified. Use `display = display.data_window` for export plots.
  - **Time budget:** the estimated operations per confirmed bar are O(P log P) with P ≤ 80 pools, plus O(H) ledger updates. Last-bar-only work is excluded from per-bar cost.
  - **Release gate** (EXP-P4): on the slowest reference chart, total Profiler time ≤ 50% of the time at which a timeout is observed on a Basic-plan account. That number must be measured, because it is undocumented. A fallback test is to run the script with `calc_bars_count` raised until it fails.
  - **Token budget:** no tool measures IL size; only overflow is visible (:314). Mitigations, if hit: shorten large constant strings, loop over repeated statements (:316).
- **Required data:** none.
- **Pine v6 availability:** Profiler (Pine Editor). Feasible.
- **Proxy limitations:** Offline wall time in PineTS is a relative proxy only (study `pine_eng` PENG-7).
- **Useful when:** Before each integration merge; before release.
- **Fails when:** Profiler runs are taken once. "The computational resources available to a script **fluctuate**", so profile several times (`profiling_and_optimization.md`, Note after :1064).
- **Validation experiment:** EXP-P4 (§8).
- **Existing evidence:**
  - v2 uses 9 plot counts (5 data-window plots + 4 alertconditions; study `pine_eng` §2.3, re-counted by the lint).
  - Static cost estimate: 5–8×10⁷ primitive operations on 20k 1-minute bars ("weak; code count, not measured"; study `pine_eng` §1.8).
  - No Profiler measurement exists.
- **APEX recommendation:** INCLUDE-CORE (budgets as release gates). Overlaps with F8, F12 and F15.
- **Sources:** `[J] writing_scripts/limitations.md`; `[J] writing_scripts/profiling_and_optimization.md`; `[J] writing_scripts/debugging.md:1053`; `[J] concepts/strings.md:7`; `[J] release_notes.md:592`; study `pine_eng` §1.8, §2.3.

### F21 · Inputs: `display`, `active`, `inline`/`group`, bounds and enums
- **Classification:** E; strong.
- **Definition** (`[J] concepts/inputs.md:63-140`):
  - Common parameters are `defval`, `title`, `tooltip`, `inline`, `group`, `display` and `active`. Most require "const" arguments; `active` takes an "input bool".
  - `display`: "The default is `display.all` for all input types except 'bool' and 'color' inputs". Non-default inputs therefore print in the status line.
  - `active = false` greys an input out.
  - Inline rows align only when the first input has the title and the rest have empty titles; otherwise warning CW10026 (`[J] errors/CW10026.md`).
  - On an inline row only the last tooltip shows.
  - Values from `input.*` (except source) are "input"-qualified (`inputs.md:74`).
  - Publishing guidance: the status line should show the script name (`[J] writing_scripts/publishing.md`, quoted in study `ux_design` §1.1).
- **Market mechanism:** None. Settings hygiene is the most visible quality gap: 76 of v2's 104 inputs printed about 411 characters in the legend (study `ux_design` §0.2; study `pine_eng` PENG-1).
- **Mathematical implementation:**
  - Every non-bool, non-colour input gets the literal `display = display.none`.
  - Every numeric input has `minval` and `maxval` that keep downstream limits valid, e.g. forecast horizon `maxval ≤ 500` (F16) and lookbacks `maxval ≤ Kmax` (F7) (`[J] language/arrays.md:1283-1293` recommends this for array sizes).
  - `active =` follows the exact read-dependency map. Study `pine_eng` §1.9 shows that wrong maps grey out inputs that still matter.
  - Inline rows put titles on the first input only.
  - Mode dropdowns use `input.enum` with enum declarations placed before the inputs (`[J] language/enums.md`), or string options with a `switch … => default`.
  - Group order follows "simple settings first, internals last" (study `ux_design` §1.2).
- **Required data:** none.
- **Pine v6 availability:** Native. Feasible.
- **Proxy limitations:** None.
- **Useful when:** Always.
- **Fails when:** An input without `maxval` lets a user request a forward drawing beyond +500, or a history deeper than the buffer: a runtime error.
- **Validation experiment:** V-F21. Static: count inputs without `display`, numeric inputs without `minval`/`maxval`, and CW10026 rows. Pass: 0 / 0 / 0, and a clean legend ("APEX ULTIMATE" only) on a default chart (user screenshot).
- **Existing evidence:**
  - v2: 104 inputs, 76 without `display` (lint confirms: 76).
  - The post-overhaul live file: 105 inputs, 0 without `display` (lint, F23).
  - Study `ux_design` OSS survey: 0 of 24 recent v6 files hide inputs; 1 uses `active`.
- **APEX recommendation:** INCLUDE-CORE. Overlaps with the Visual Engine (Module 25) and the user guide.
- **Sources:** `[J] concepts/inputs.md`; `[J] reference/input.md`; `[J] errors/CW10026.md`; `[J] language/enums.md`; study `ux_design` §1.1-1.2; study `pine_eng` §1.9.

### F22 · Instrument-agnostic calculation: ticks, point value, ATR units, sessions, time zones, DST
- **Classification:** E; strong for the platform facts. *(R10:)* the design constants below are D with evidence grade none or weak, and remain unvalidated: the ATR floor κ, the volume rule (0.9 over 200 bars), the FX pip heuristic and the default session zone.
- **Definition** (`[J] reference/syminfo.md`):
  - `syminfo.mintick` (simple float) and `syminfo.mintick = syminfo.minmove / syminfo.pricescale`.
  - `syminfo.pointvalue`: chart price × point value = actual price. It is usually 1 except futures; e.g. GC is 100 oz.
  - `syminfo.type`: "stock", "fund", "forex", "futures", "crypto", "index", "spot", "swap", and others.
  - `syminfo.volumetype` ∈ {base, quote, tick, n/a}. It is reported "on some symbols only, mostly in the crypto sector", so `"n/a"` does **not** prove a symbol lacks volume.
  - `syminfo.timezone`: the exchange's IANA zone. Calendar variables and default `timezone` arguments use it (`[J] concepts/time.md:5-245, 662-710`).
  - IANA zone strings "adjust automatically for … daylight saving time (DST)"; fixed "UTC-4" strings do not (`time.md:207-232`).
  - `time(tf, session, timezone)` returns `na` unless the bar **opens** within the session; `time_close(...)` uses the bar's close (`time.md:720-800`).
  - `time_tradingday` marks the trading day of overnight sessions (`time.md:370-420`).
  - `session.isfirstbar` / `session.islastbar` (the latter may never be true on thin data) (`[J] concepts/sessions.md:342-381`).
  - `math.round_to_mintick()` and `str.tostring(x, format.mintick)` give tick-grid rounding (`[J] reference/math.md:338`).
- **Market mechanism:** Spec §2.1 and §13.1 demand universality ("Never hardcode calculations for XAUUSD or NQ"). Tick size, volatility, session structure and volume quality differ by venue. ES ticks are 0.25; EURUSD ticks are 0.00001 on many feeds; BTC trades 24/7.
- **Mathematical implementation:** Module 02 outputs:
  - `tick = syminfo.mintick`.
  - `dTicks(p) = math.round((p − close) / tick)`, an integer distance.
  - `dATR(p) = (p − close) / atrE`, where `atrE = math.max(ATR(14), κ · ATR(200))` and κ = 0.5. That floor keeps quiet sessions from inflating distances (study `smc_impl` SMC-5: on 5m, ATR14/ATR200 ranges from about 0.55 to 1.6 across the day).
    - **R10 corrections:**
      1. **κ = 0.5 has no source.** SMC-5 specifies `atrE = max(ATR14, ATR200)`, i.e. κ = 1. Its evidence grade is *weak*, and it is scoped to pool geometry (EQ tolerance, stack window, test band), not to every distance. The 0.55-1.6 range is SMC-5's *hour-of-day medians* (`smc_impl` E15), not the bar-level range.
      2. **κ changes the unit on most bars.** R10 measured how often each floor binds, with Wilder ATR (`scratchpad/r10_18/math_checks.py`; data `study/amt_data/cme`; 6 futures; 5m from 1m, 2026-01-20 to 2026-04-15, about 95k bars; 1H 2025-03-21 to 2026-04-15, about 33k bars):
         - κ = 0.5 binds on 8.1% of 5m bars and 1.1% of 1H bars;
         - κ = 1 binds on 59.9% (5m) and 58.7% (1H).
         - The bar-level ATR14/ATR200 runs from 0.31-0.51 (1st percentile) to 1.7-2.4 (99th) by symbol.
      3. **One unit cannot serve every consumer.** Docs 09, 11 and 13 fit and calibrate the probability surfaces in √(ATR14·ATR100) or clock units, and show ATR14 for display (`09_volatility.md` rec. 1; `11_statistical_mathematics.md` rec. 3; `13_probability_calibration.md` §3.4). So Module 02 exposes a **unit family**: ATR14, ATR200, `atrE` (geometry only) and the blended unit u = √(ATR14·ATR100). Each consumer uses the unit its rule or calibration was fitted in, and a feature must never be silently re-expressed in another unit.
      4. **Warm-up.** `math.max` returns `na` if either argument is `na` (`[J] language/type_system.md:942`), so `atrE` is `na` until ATR(200) exists (about 200 bars). Use `atrE = na(atr200) ? atr14 : math.max(atr14, κ·atr200)`, and gate every division on `unit > 0` (flat or illiquid data can give ATR = 0).
  - `dPct(p) = 100 · (p / close − 1)`. *(R10: guard `close > 0`; continuous futures, spreads and synthetic symbols can print zero or negative prices. Front-month CL settled below zero in April 2020 (general market knowledge, unverified here), so `dPct` must return `na` there.)*
  - `cashPerContract(p) = |p − close| · syminfo.pointvalue`. Label it "per 1 contract or unit"; no spread or commission data exist. *(R10: the result is in the symbol's quote currency, `syminfo.currency`, not the account currency; label it with that currency.)*
  - FX "pips" (`10 · mintick` when `type == "forex"`) is a **heuristic**: correct for 5-digit and 3-digit (JPY) quotes, wrong for 4-digit feeds. Prefer ticks and ATR.
  - Tolerances are always max(n_ticks · tick, f · atrE). Never use absolute price constants.
  - Price equality on raw prices may use `==` (same tick grid). Derived prices (midpoints, averages) compare with `|a − b| ≤ 0.5 · tick`.
  - **Volume availability** (data-quality flag): `volOK = ta.sma(volume > 0 ? 1.0 : 0.0, 200) ≥ 0.9` and `not na(volume)`, evaluated each bar. Tick volume on FX feeds is a *proxy* of activity, not traded size, and must be labelled.
  - **Sessions:** session strings live in an input IANA zone. The default is "America/New_York" for ICT-style windows, as v2 does at `v2:219`. Membership uses an *overlap* test on sub-session charts: `inS = not na(time(timeframe.period, s, tz)) or not na(time_close(timeframe.period, s, tz))`. Session features are disabled when the chart timeframe is ≥ the session length; v2 uses `intraOK ≤ 1H`, `v2:947`. The overlap test fixes the 1H NY AM membership error found by the study (HANDOFF "Time" item).
    - **R10 correction: the OR-test's correctness depends on an undocumented boundary rule, so the arithmetic test below replaces it.**
      - The manual says `time_close()` returns `na` "if the time point is outside the session" (`[J] reference/time.md:380`) and that the functions test bars that "open/close within" the session (`concepts/time.md:752`). It never states whether a close timestamp *equal to the session start* counts as inside.
      - R10 worked example (`scratchpad/r10_18/session_overlap.py`, deterministic, v2's default windows): if the start is inclusive, the OR-test adds one wrong bar per session per day on 5m, 15m and 1H charts, namely the bar that *ends* exactly at the session start (e.g. 01:55-02:00 for London 02:00-05:00). That bar's high or low would leak into session ranges. The OR-test still fixes the 1H misses for 09:30 and 13:30 starts.
      - The arithmetic test is correct by construction: build the session's `S` and `E` for the bar's trading day with `timestamp(tz, year(time, tz), month(time, tz), dayofmonth(time, tz), hh, mm)` (E + 1 day when the session wraps midnight; also test the previous day's window), then `inS = time < E and time_close > S`. In the worked example it had 0 errors on every timeframe and session; the bar-open test missed bars on 1H and 4H.
      - A one-line TradingView check settles the OR-test question: on a 5m chart, is `time_close(timeframe.period, "0200-0500", tz)` non-`na` on the 01:55 bar?
  - **Day boundaries:** use `timeframe.change("D")` (exchange session) for prior-day levels. Midnight-NY anchors use `time("D", "0000-0000", "America/New_York")` style windows. Never use the chart's or the user's local time (APEX ∞ §14; reconciliation table).
  - **DST:** IANA zones handle shifts. Validation must include the weeks where the US and Europe change on different dates (March and October/November).
  - All of these are known on the current bar; session membership is known at bar open.
- **Required data:** Symbol metadata, which is always available.
- **Pine v6 availability:** Native. Feasible.
- **Proxy limitations:**
  - `pointvalue` is per chart unit and says nothing about margin or fees.
  - `volumetype` is incomplete.
  - Continuous futures roll gaps are not flagged by any documented variable. `syminfo.current_contract` and `syminfo.expiration_date` exist (`syminfo.md:29, 76`), but using them for roll detection is unverified.
  - *(R10)* Offline session tests: in PineTS 0.13.1, `time_tradingday` returns the bar-open calendar date for overnight sessions (R-2), and `session.isfirstbar/islastbar` split at midnight (R-3) (`apex/research/OFFLINE_TOOLCHAIN.md` §5). Offline session tests must therefore use `time("D")` / `timeframe.change("D")` or the arithmetic window, not these built-ins.
- **Useful when:** Every distance, tolerance, threshold and session feature.
- **Fails when:**
  - Fixed-offset time zones ("UTC-5") break at DST.
  - Session tests on bar open misclassify 1H bars; the time()/time_close() OR-test may add the bar that ends at the session start (R10, above).
  - A sub-dollar stock has a different real tick than `mintick`. Unverified; treat as a known risk.
- **Validation experiment:** EXP-P8 (§8): an instrument matrix. Pass:
  - no runtime errors;
  - integer tick distances;
  - session windows aligned in exchange time across DST weeks;
  - identical ATR-unit statistics on a price-rescaled copy of the same series (×100, with `mintick` scaled by the same factor, otherwise tick rounding breaks exact equality), demonstrating scale invariance on the tested series.
- **Existing evidence:**
  - v2 computes in ATR units, uses IANA `tz` and clamps intraday features (`v2:219, 874-947`).
  - Study `session_stats` and HANDOFF report the bar-open session misclassification on 1H.
  - Study `pine_eng` G23: volume-less symbols give a silent empty LVN layer.
- **APEX recommendation:** INCLUDE-CORE (Module 02 and Module 12 as specified). Overlaps with F2 (data-quality weights) and F14 (futures context).
- **Sources:** `[J] reference/syminfo.md`; `[J] concepts/time.md`; `[J] concepts/sessions.md`; `[J] reference/math.md:338`; `[J] reference/timeframe.md:109`; study `smc_impl` SMC-5; study `pine_eng` G23; study `competitors` COMP-7.

### F23 · Offline verification toolchain, measured
- **Classification:** A (measured in this session); moderate.
- **Definition:** No TradingView compiler is reachable (SPEC_RECONCILIATION §5). Available tools:
  1. `pinescript-v6-validator` 0.4.3 (static; `scratchpad/pine_harness/validate.cjs`);
  2. `pynescript` (syntax only; `dev-notes/tools/pine_parse.sh`);
  3. PineTS (an offline v6 runtime; native v6 "experimental"; 0.13.1 in `scratchpad/pine_harness`; 0.14.0 per study `pine_eng` §1.17);
  4. **new:** an R9 heuristic lint for the v6 rules in F3 and F8–F10 (`scratchpad/r9_lint/pine_lint.py`, rules R1–R7, written for this document).
- **Market mechanism:** None. The point is to catch compile and repaint defects before the user does.
- **Mathematical implementation:** The lint is line-based (strings and comments stripped). Rules:
  - R1: `:=`/`+=` on a global inside a function body, with locals and parameters excluded;
  - R2: `ta.*`/`request.*`/`math.sum` after `and`/`or`/`?`;
  - R3: `request.security` without `lookahead_on` and a `[1]`-shifted expression (it follows a function expression to its returned tuple);
  - R4: a `0..size−1` loop without a size guard within 12 lines;
  - R5: a function or method called before its definition line;
  - R6: a function body reading a global declared below it;
  - R7: `ta.*` inside an indented global-scope block.
  - It also counts inputs and `display` usage, request calls, tuple elements, plot-count calls, alert frequencies and drawing calls.
- **Required data:** source files.
- **Pine v6 availability:** n/a (external tooling, never shipped).
- **Proxy limitations:** Heuristic: no type inference, line-based. Multi-line conditions can hide R2 hits. R4 gives false positives on implicit guards. None of these tools proves that TradingView compiles the script.
- **Useful when:** As a gate before every integration, alongside the validator and parser.
- **Fails when:** Code patterns outside the regexes (e.g. a global modified through an alias). Each lint hit must be adjudicated by a human.
- **Validation experiment:** V-F23, run in this session (`python3 -I pine_lint.py …`; `node validate.cjs …`):

  | File | Validator errors | R1 | R2 | R3 | R4 | R5 | R6 | R7 | Requests / tuple elements | Inputs / without `display` |
  |---|---|---|---|---|---|---|---|---|---|---|
  | v2 frozen (2,448 lines) | 0 (2 warnings) | 0 | 0 | 0 | 2* | 0 | 0 | 0 | 6 / 52 | 104 / 76 |
  | v2 live post-overhaul (2,682 lines) | 0 (2 warnings) ‡ | 0 | 0 | 0 | 2* | 0 | 0 | 0 | 8 / ≈62 | 105 / 0 |
  | Legacy XAUUSD strategy (1,248 lines) | **0** (6 warnings) | **5** | 10 | 5 | 0 | 0 | 0 | 2 | 5 / 5 | 86 / 58 |
  | Legacy early DOL engine | 0 (1 warning) ‡ | 0 | 0 | 0 | 4† | 0 | 0 | 0 ‡ | 6 / ≈33 | 186 / 107 |

  - \* Adjudicated as implicit guards (F8): false positives under the strict rule.
  - † Not adjudicated (legacy, out of scope).
  - ‡ R10 re-run (2026-12-03): the original table said "not run" for these validator cells and "—" for R7. All other cells were re-run by R10 and reproduce exactly. Outputs: `scratchpad/r10_18/rerun/validator.txt`, `lint.txt`.
  - **Result:** the validator reports **0 errors** on the XAUUSD script, which cannot compile on TradingView because `f_killLines()` reassigns globals (I2 D1, doc-confirmed). Lint R1 flags all 5 offending lines.
  - Lint R3 flags the script's 5 `lookahead_off` HTF requests, which I2 §2.10 independently classified "Partial" (lag on history).
  - On v2, R1/R2/R3/R5/R6/R7 = 0, consistent with v2's documented compile status and study `pine_eng`'s manual review.
- **Existing evidence:** As above. I2 also reports that PineTS missed the XAUUSD blocker. PineTS has not been run on v2: `npm install` was denied in an earlier session (study `pine_eng` §1.17). The `pine_harness` folder now contains it, but no v2 run is recorded.
  - **R10 update: superseded by the toolchain deliverable `apex/research/OFFLINE_TOOLCHAIN.md`** (written after this document).
    - **PineTS on v2.** PineTS 0.13.1 runs frozen v2 on real CME data with no runtime error (NQ 1h, GC 1h, ES 5m; §0.3, §4.1). R10 re-ran the NQ 1h case with `apex/validation/pine/run_pinets.mjs`: 6,271 bars, 0 runtime warnings, 5 plots, 3,354 alert events, 148 s wall time on this machine (the deliverable reports 54.6 s; wall time is load-dependent). Output: `scratchpad/r10_18/rerun/pinets_nq60.log`.
    - **PineTS limits.** Its support matrix has 34 construct groups and a 12-item parity register (§3, §5). The register shows PineTS accepts invalid code (R-8) and has rollback and session defects (R-2 to R-6, R-12), so a PineTS run is never a compile or a realtime test.
    - **Project lints.** The project gate now has seven lints, APX1-APX7, in `apex/validation/pine/validate.cjs`. R10 re-ran them:
      - XAUUSD: APX1 = 5 errors (the `f_killLines` lines); APX2 = 8 warnings (lines 297, 298, 452, 458, 459, 469, 475, 476); APX7 = 5 warnings (lines 360-364);
      - v2: 0 errors, 0 warnings, 8 info.
    - **Lint overlap and gaps.**
      - APX1, APX2 and APX7 overlap R9's R1, R2 and R3.
      - R9's R4 (loop guards), R5 and R6 (forward references) and R7 have no APX equivalent.
      - APX6 (negative plot `offset`, i.e. back-dating) has no R9 equivalent.
      - R9 R2's 10 XAUUSD hits include the two ternary lines 395-396 (`… ? (close − ta.lowest(low, 10)) / atrVal : 0.0`). Those calls sit in a conditional ternary branch, which CW10003 covers, so the hits are valid, though APX2 checks only `and`/`or`.
    - **Gate.** Validator + APX1-APX7 + R9 R4-R7 (until merged) + parser + the PineTS smoke, prefix and start tests. `pine_lint.py` sits in the scratchpad, which cleanup can erase; it must be copied next to `validate.cjs` before Phase 5.
- **APEX recommendation:** INCLUDE-CORE as process: validator + parser + R9 lint (adjudicated) + PineTS smoke and prefix tests before each integration; a TradingView compile by the user before release. The lint lives under `apex/APEX_TESTS/` once Phase 5 starts (this document writes nothing there).
- **Sources:** this session's runs; I2 §2, D1; WSI S7; study `pine_eng` §1.17, PENG-7.

### F24 · Diagnostics: Pine Logs and Data Window export
- **Classification:** E; strong (logs), weak (CSV inclusion of Data-Window-only plots).
- **Definition:**
  - `log.info/warning/error(format, args…)`. Logs survive rollback (`[J] language/execution_model.md:411-418`). The pane shows the most recent 10,000 historical logs (`[J] writing_scripts/debugging.md:1053`).
  - Opening the Logs pane reloads the script (`execution_model.md:482-520`).
  - `plot(..., display = display.data_window)` exposes values without drawing them.
  - Whether "Download chart data" includes Data-Window-only plots is undocumented (study `pine_eng` §1.15, weak).
- **Market mechanism:** None. Diagnostics let the ledger and calibration (doc 13) be audited on what the user actually saw.
- **Mathematical implementation:**
  - A `dbgLog` input (default off) logs, on confirmed bars inside the calc window: target changes with a reason code, sweeps, lifecycle transitions and signal-state changes. These are capped by a "last N bars" input so the 10,000-log window covers the period of interest.
  - Export plots (default `display.none` unless `dbgExport`) sit *after* the stable first-20 placeholder contract (F17).
- **Required data:** none.
- **Pine v6 availability:** Native. Feasible.
- **Proxy limitations:** Logs exist only in TradingView. PineTS runs give the offline equivalent.
- **Useful when:** EXP-P2 parity tests; user support ("why did the target change?").
- **Fails when:** Ungated logging floods the 10,000-line window.
- **Validation experiment:** Verify once (user step) that Data-Window-only plots appear in the CSV export. If they do not, use fully transparent plots with `display.all`.
- **Existing evidence:** v2 has 5 Data-Window plots and no decision log (study `pine_eng` G25).
- **APEX recommendation:** INCLUDE-OPTIONAL (off by default). Overlaps with Module 26.
- **Sources:** `[J] reference/log.md`; `[J] writing_scripts/debugging.md`; `[J] language/execution_model.md:411-520`; study `pine_eng` §1.15, PENG-6.

---

## 4. Interactions and redundancy

Several of these rules protect the same property. Implement each mechanism once and test it once.

| Shared property | Mechanisms that overlap | Consolidation |
|---|---|---|
| "Historical equals live" | F6 (`var`), F11 (`[1]` + lookahead), F18 (`isconfirmed` gate), F17 (close-frequency alerts), F16 (create at confirmation) | One test checks them together: EXP-P1 (prefix truncation), plus EXP-P3 (Bar Replay). Do not write separate repaint tests per module. A pass shows no difference on the tested datasets under PineTS semantics; it does not prove the property in general. *(R10 wording.)* |
| History consistency of `ta.*` | F3 (lazy eval), F7 (buffers), F8 (no `ta.*` in loops) | One rule, H1: all history-dependent calls are evaluated at global scope every bar. Lint R2 and R7 check it. |
| Compile safety of declarations | F1, F9, F10, F21 | One static gate: validator + lint R1/R5/R6 + parser. The user's TradingView compile is the final arbiter. |
| Request cost | F11 (one wrapper per context), F12 (budget), F13 (LTF) | One budget ledger in Module 13. Prior-day and prior-week levels can come from the chart-timeframe trackers (`v2` `f_rangeTrack`) *or* from D/W requests. Keep one source per level and add the other only to repair partial first periods, as the live file does (`live:1015-1020`). |
| Visual load | F15 (budgets), F16 (lifecycle), F20 (plot counts) | BUY/SELL markers are `plotshape` (plot counts, full history). Zones and labels are drawings (budget). Never draw the same event both ways. |
| Freshness versus repaint | F11 freshness variant versus plain `[1]` | The variant replaces `[1]` only on the HTF-closing chart bar. It is one code path with a fallback, not two parallel bias series. |
| Alert duplicates | `alert()` "any call" alert versus per-event `alertcondition()` | The same event can fire through both. The user guide states "use one or the other". Inside the script, one event decision variable feeds both (`evtNewTarget` feeds `alert()` and `alertcondition()`), so they can never disagree. |
| Unit normalisation | F22 ticks, ATR, % | Module 02 computes each unit once. Features consume Module 02 outputs, never `syminfo.mintick` or `ta.atr` directly. *(R10 correction: not "the slow-floored ATR everywhere". Module 02 exposes a unit family (ATR14, `atrE` for geometry, √(ATR14·ATR100) for probabilities), and each consumer uses the unit its calibration was fitted in; see F22.)* |

---

## 5. Data requirements and assumptions

- **Data the script can observe:** chart OHLCV and time; symbol metadata (`syminfo.*`); the chart type; any (symbol, timeframe) context through `request.security` within the budget; intrabar arrays within plan caps; session and time-zone calendars.
- **Data it cannot observe:**
  - bid/ask, order-book depth, true aggressor volume (except via `request.footprint`, which is Premium/Ultimate only and limited to one call, `limitations.md:219`; unused by APEX by default);
  - plan-specific time budgets;
  - IL token size;
  - the server-side alert's start bar;
  - the visible chart range without reloads (`chart.left/right_visible_bar_time` trigger reloads, `execution_model.md:497`).
- **Assumptions:**
  1. The `[J]` mirror reflects the current manual (October 2026 release notes). It contains one internal inconsistency (loop bounds, F8); the newer pages govern.
  2. TradingView help-page facts (screener caps, alert throttle, alert-history growth) are taken from the study reports' search summaries and were not opened in this session. They are graded moderate.
  3. The colour rule for same-bar ordering generalises beyond the 6 CME futures it was measured on. Crypto and FX are untested (study `pine_eng` §2.1). *(R10: now measured on BTC and the 6E FX future, where it wins in every cell (F13). Spot FX and equities remain untested.)*
  4. PineTS's v6 support is experimental. Disagreements with TradingView are triaged against TradingView.

---

## 6. Limitations and failure modes (including asset class and session/DST issues)

- **No compiler.** Every compile claim is doc-grounded only. The validator demonstrably misses at least one compile-blocking class (F23). The user's first TradingView compile is the real test, and compile errors must be fixed immediately (SPEC_RECONCILIATION §5).
- **Realtime cannot be reproduced offline exactly.** Rollback, feed races (`other_timeframes_and_data.md:473-500`) and revised realtime bars (`execution_model.md:562`) need Bar Replay and live observation. Tests that cannot run are marked NOT RUN in `APEX_REPAINT_AUDIT.md`.
- **Futures:**
  - Continuous-contract rolls create price gaps unless back-adjusted. `syminfo.tickerid` inherits the chart setting; `ticker.new` inherits the symbol default (`ticker.md:144, 177-178`).
  - Settlement-as-close changes D closes.
  - for many futures symbols ETH is the default "regular" session, so `session.ismarket` is true during ETH (`sessions.md:358`).
  - Distances spanning a roll are distorted.
- **FX:**
  - The trading day is Sunday 17:00 to Friday 17:00 New York; `time_tradingday` marks the day.
  - Volume is often tick volume (a proxy).
  - Pip conventions vary (F22).
- **Equities and ETFs:**
  - Extended hours depend on the chart's session setting (`syminfo.session`).
  - EOD and intraday volume differ (block trades in EOD, `other_timeframes_and_data.md:473-498`).
  - Dividend adjustment changes history.
  - Sub-dollar tick sizes may differ from `mintick` (unverified).
- **Crypto (spot and perpetuals):**
  - 24/7, so "session" levels are clock windows only.
  - Day boundaries follow the exchange zone, often UTC.
  - Volume type varies (base/quote, `syminfo.volumetype`).
  - Perpetual funding and open interest are not in OHLCV; any such context is an external-symbol request at best.
- **Session and DST:**
  - `time(tf, sess)` tests bar open, so 1H bars are misclassified for sessions that start on the half hour. Use the overlap test (F22).
  - Fixed UTC offsets break at DST.
  - US and EU DST change on different dates, which shifts the London/NY overlap by an hour for 2–3 weeks a year. IANA zones handle each region separately, but session *definitions* written in one zone keep their meaning only in that zone.
- **Non-standard charts** (HA, Renko and others): synthetic OHLC. Guarded (F14).
- **Thin data:** `session.islastbar` may never fire (`sessions.md:371`); `request.security_lower_tf` can return empty arrays (F13).
- **Plan differences:** chart depth 5k–40k bars (F19), intrabars 100K–200K, requests 40 vs 64. APEX must work on the smallest plan's limits by default (5,000 bars), so the ledger warm-up must fit within 5,000 bars. *(R10:)* A decayed learner large enough for doc 13's display minima (λ ≥ 0.999) needs about 4,300-6,000 bars to converge across start points (F19), which does not fit within 5,000 bars. Intrabar coverage also needs an explicit `calc_bars_count` (F13).

---

## 7. Recommendations for APEX

### 7.1 Ranked recommendations (each mapped to a module)

| Rank | ID | Recommendation | Decision | Module |
|---|---|---|---|---|
| 1 | R9-01 | Confirmed-bar engine gate. Every decision, state transition, ledger update and signal sits under `barstate.isconfirmed`. Provisional values are typed `…Live` and kept out of signals and confirmed alerts | INCLUDE-CORE | 01, 03–07, 16–23 |
| 2 | R9-02 | One HTF wrapper per context: `[1]` inside the requested function + `lookahead_on` + `f_tfSafe`. The freshness variant is added after V-F11b | INCLUDE-CORE | 13, 14 |
| 3 | R9-03 | Static gate before every integration: validator + parser + R9 lint (R1–R7, adjudicated) + PineTS smoke and prefix tests. TradingView compile by the user before release | INCLUDE-CORE | process / 26 |
| 4 | R9-04 | Alert event model: confirmed events at `freq_once_per_bar_close`; one live class only if intrabar-monotone and announced; dedup by (class, entity); 11 alertconditions sharing the same event variables; never `freq_all` | INCLUDE-CORE | 24 |
| 5 | R9-05 | Drawing lifecycle: persistent setter-updated objects for fixed visuals; capped FIFO pools for variable visuals; polyline redraw and all rendering on `barstate.islast`; script-side caps ≤ 80% of declared budgets | INCLUDE-CORE | 25 |
| 6 | R9-06 | Instrument normalisation module (ticks; a unit family of ATR14, slow-floored `atrE` for geometry only and √(ATR14·ATR100) for probabilities; %; cash per contract in `syminfo.currency`; volume-availability flag) and an IANA-zone session engine with an *arithmetic* overlap membership test (R10-corrected) | INCLUDE-CORE | 02, 12 |
| 7 | R9-07 | Request budget ledger: ≤ 5 unique requests by default; ≤ 100 tuple elements; merge same-context calls; intermarket capped at 4 symbols | INCLUDE-CORE | 13, 14 |
| 8 | R9-08 | Bounded-memory learned state (decay λ set per quantity from doc 13's minimum-n; λ = 0.99 is too short) and the start-point parity release gate; confirmed state never gated by `last_bar_index` (R10-corrected) | INCLUDE-CORE | 21 |
| 9 | R9-09 | History-buffer policy: targeted `max_bars_back()` for late-referenced series; `time` buffer sized to the anchor policy; x-clamp; global parameter only if the Profiler shows restarts | INCLUDE-CORE | 01 |
| 10 | R9-10 | Settings hygiene: `display.none` on all non-bool/colour inputs; bounds on every numeric input; exact `active` map; CW10026-safe rows; enums for mode dropdowns | INCLUDE-CORE | 25 (inputs) |
| 11 | R9-11 | Non-standard chart guard (`chart.is_standard`): warning, confirmed signals and ledger suppressed | INCLUDE-CORE | 01 |
| 12 | R9-12 | `na`-aware data-quality weights (no silent zeros) | INCLUDE-CORE | 15 |
| 13 | R9-13 | Plot-count plan: ≤ 35 of 64; stable first-20 output contract for placeholders (the 20-plot limit is documented for `{{plot_N}}` only) | INCLUDE-CORE | 24, 26 |
| 14 | R9-14 | Profiler release gate (execution count = bars; time budget measured; 3 runs) | INCLUDE-CORE | process |
| 15 | R9-15 | Intrabar race resolution with `request.security_lower_tf` | INCLUDE-OPTIONAL | 21 |
| 16 | R9-16 | Diagnostics: gated `log.info` decision trail; export plots | INCLUDE-OPTIONAL | 26 |
| 17 | R9-17 | Pine Screener compatibility (≤ 5 requests, 500 bars) | RESEARCH-ONLY | 26 |
| 18 | R9-18 | `varip` in decision logic; `lookahead_on` without offset; `request.security` below the chart TF; `barstate.isnew` in logic; `chart.*_visible_bar_time` for layout; `alert.freq_all` | EXCLUDE | all |
| 19 | R9-19 | Imported libraries in production (the deliverable must be one file; library requests count separately, `limitations.md:221`) | EXCLUDE | all |
| 20 | R9-20 | Heikin Ashi real-OHLC engine rebuild | EXCLUDE | 01 |

### 7.2 Repaint checklist (each item must be answered "yes", with evidence, in `APEX_REPAINT_AUDIT.md`)

1. Is every structural, lifecycle, ranking, signal and ledger update inside `if barstate.isconfirmed`?
2. Does every `request.security` use an expression shifted by `[1]` *inside* the requested function, with `lookahead = barmerge.lookahead_on`? (lint R3 = 0)
3. Is every requested timeframe clamped to ≥ the chart timeframe (`f_tfSafe`), and is every lower-timeframe need served by `request.security_lower_tf`, read on confirmed bars only?
4. Is every pivot-based object created at its confirmation bar (pivot bar + right strength), with "plot in the past" optional, off by default and labelled?
5. Is `varip` absent from all decision logic, and `barstate.isnew` / `barstate.isrealtime` / `timenow` absent from all decision logic?
6. Do confirmed alerts use `alert.freq_once_per_bar_close`, and does every live alert fire only on intrabar-monotone conditions against committed (previous-bar) levels?
7. Are provisional (live) outputs named `…Live`, visually distinct, off by default where they could look like signals, and excluded from confirmed alerts?
8. Do visibility decisions use confirmed values with hysteresis, never a live metric (study `pine_eng` PENG-4)?
9. Is learned state bounded in memory, and does EXP-P2 pass (start-point parity ≥ 98%)?
10. Does EXP-P1 pass: confirmed outputs identical between a full run and a truncated-plus-streamed run, on every confirmed bar?
11. Does EXP-P3 pass in TradingView: Bar Replay Forward output equals the reloaded chart's output at every confirmed bar?
12. Are non-standard charts guarded (signals and ledger suppressed)?
13. Is the forecast path rebuilt only from confirmed state, with its live update (if any) labelled a scenario?
14. *(R10 addition)* Is every confirmed output that feeds a plot, signal or alert independent of `last_bar_index` (and of `calc_bars_count`), so that a reload cannot change past values? A `last_bar_index` window may scope only rendering and labelled "last N bars" display statistics (F19 (b); OFFLINE_TOOLCHAIN §4.4b measured 186-779 changed past DOL Price bars on v2).
15. *(R10 addition)* Does no plot use a negative `offset` that back-dates a value (APX6; APEX ∞ §26)?

### 7.3 Engineering checklist (pre-merge gate for every module)

1. `//@version=6`; one `indicator()` with `overlay = true`, `max_lines_count`, `max_boxes_count`, `max_labels_count` and `max_polylines_count` set from the worst-case audit (F15). No global `max_bars_back` unless V-F7 shows restarts.
2. File order follows §7.4. Lint R5 = R6 = 0 (no forward references). No shadowing warnings (spec §19 "no duplicate declarations"; F10, R10 addition).
3. No `:=` or compound assignment on globals or parameters inside functions (lint R1 = 0).
4. All `ta.*`, `math.sum`, `request.*` and stateful UDF calls are at global scope, unconditional (lint R2 = R7 = 0). No CW10003 at compile.
5. Every loop: guarded bounds, bound not mutated, removals in descending loops, no `ta.*` inside, last-bar-only where possible.
6. Every collection has a documented cap and eviction rule. No collection over 100,000 elements; maps ≤ 50,000 pairs.
7. `na` policy: no bool `na`; no `nz()` on quantities where 0 is not the true value; data-quality weights.
8. Every numeric input has `minval`/`maxval`; every non-bool/colour input has `display = display.none`; inline rows are CW10026-safe.
9. Request ledger updated: unique calls (≤ 5 default), tuple elements (≤ 100).
10. Plot ledger updated: ≤ 35 counts; plot colours simple or input; the first 20 plots are the stable output contract.
11. Drawing ledger updated: worst-case objects per type ≤ 80% of declared.
12. Units: all distances via Module 02 (ticks, the ATR unit family, %); each consumer states which unit it was calibrated in; no instrument constants. A grep for literal prices and tick sizes returns nothing.
13. Sessions: IANA zone input, arithmetic overlap membership test (`time < E and time_close > S`), disabled above session length.
14. No dead or experimental code paths; no destructured-but-unused tuple values.
15. Comments on every non-trivial formula (spec §19.2); the function header lists the globals read.
16. Validator 0 errors, APX1-APX7 lints clean or suppressed with a reviewed `// apex-ignore`, parser OK, R9 lint R4-R7 adjudicated, PineTS smoke run without runtime errors on the instrument matrix (EXP-P8).

### 7.4 Single-file module organisation and naming conventions

The order is a topological sort of the APEX ∞ module graph, so no forward reference is possible. It follows the official style-guide order: license, version, declaration, constants, inputs, functions, calculations, visuals, alerts (`[J] writing_scripts/style_guide.md`).

```
§00 HEADER        license · //@version=6 · indicator(...) · non-repaint statement · budget ledgers (requests, plots, drawings)
§01 CONSTANTS     SNAKE_CASE consts · enum declarations (modes, states, reason codes)
§02 INPUTS        grouped G_* ; suffix `In` ; display.none ; bounds ; active map
§03 TYPES         PascalCase UDTs: Pool, Zone, Pivot, Trial, Signal, Forecast, Reason
§04 PURE HELPERS  f_* functions that read no globals (math, normalisation, formatting)
§05 METHODS       methods on §03 types; mutate `this` only
§06 SERIES FUNCS  f_* stateful functions called unconditionally at global scope and inside request.security
§07 M01–M02       data integrity (stdChart, volOK, dataOK) · instrument units (tick, atrE, dTicks, dATR)
§08 M13–M14       ALL request.* calls (one wrapper per context) · HTF/STF/EXE tuples · intermarket
§09 M12           session engine (time()/time_close() overlap tests, day/week boundaries)
§10 M08–M11       trend, volatility, volume, auction series (global, unconditional ta.*)
§11 STATE         var collections and var scalars (all engine state)
§12 STATE HELPERS functions that read §11 globals (declared after them)
§13 ENGINE-C      if barstate.isconfirmed: M03 structure → M04–M06 liquidity DB/cluster/lifecycle → M07 imbalance →
                  M15 feature registry → M16 regime → M17 DOL ranking → M18 direction → M19 setup → M20 forecast →
                  M21 calibration → M22 risk → M23 signal
§14 LIVE          provisional readouts (…Live), never written back to §11
§15 M24 ALERTS    event variables → alert() calls → alertcondition() calls (global scope)
§16 M25 VISUALS   plotshape markers (global) · if barstate.islast: persistent objects via setters, pools, polyline
§17 M26 DEBUG     data-window plots (stable contract first), gated logs, table
```

**Naming:**
- camelCase for variables and functions, SNAKE_CASE for constants, both per the style guide.
- PascalCase for UDTs (v2 practice: `Level`, `Zone`, `Ext`, `Trial`).
- The `f_` prefix on user functions is kept from v2. It avoids collisions with built-in names and makes lint R5 simpler.
- Module prefixes on globals: `ms` (structure), `lq` (liquidity), `im` (imbalance), `vo` (volatility), `tr` (trend), `vl` (volume), `se` (session), `htf`/`stf`/`exe` (timeframe sources), `rg` (regime), `dl` (DOL ranking), `sg` (signal), `fc` (forecast), `ca` (calibration).
- Suffixes:
  - `In` for inputs;
  - `Live` for provisional values;
  - `C` only where a confirmed copy of a live value is also kept;
  - `Bar` for bar indices and `T` for timestamps (v2 practice: `anchorBar`, `pivHT`);
  - `Atr`, `Tk` and `Pct` for unit-bearing distances (`dAtr`, `dTk`).
- Group constants as `G_*` (v2 practice). Tooltip constants as `TT_*` (style guide).

### 7.5 How DOL Engine v2 does these things, and what to keep

| Topic | v2 implementation (frozen copy) | Verdict for APEX |
|---|---|---|
| HTF requests | `f_structure` and `f_htfFvg` return `[1]`-shifted tuples; requested with `lookahead_on` through `f_tfSafe` (`v2:701-796, 923-939, 564-565`) | **KEEP** unchanged (study `pine_eng`: "do not touch"). Add the struct-F2 freshness variant as integrated by the overhaul, gated on V-F11b. Merge 923 and 939 (same context) |
| Confirmed engine | One `if barstate.isconfirmed and not na(atr) and atr > 0` block (`v2:1518`) with `inCalc` and `tailBar` (`v2:1519-1525`) | **KEEP** the gate pattern; split the block into the module sub-sections of §7.4. *(R10:)* **CHANGE** `inCalc`: v2's `last_bar_index − calcBars` window made reloads change past DOL Price on 186-779 bars (OFFLINE_TOOLCHAIN §4.4b), so it must not gate state that feeds plotted values (F19 (b)) |
| Live items | Live sweep against the committed target (`v2:1504-1509`); live PoT readout (`v2:2062-2068`) | **KEEP** the sweep (intrabar-monotone); gate it to announced targets (COMP-2A). Replace the PoT readout with a confirmed Draw Score; any live number is labelled live |
| State | `var` UDT arrays and scalars (`v2:1022-1079`); no `varip` | **KEEP** |
| Buffers | Global `max_bars_back = 500` (`v2:31`); `max_bars_back(time, 5000)` (`v2:37`); `f_x` clamp (`v2:404-405`) | **KEEP** the time buffer and clamp. Replace the global 500 with targeted calls *if* V-F7 shows no restarts without it |
| Loops | Guarded; removals descend to 0; O(n log n) stacking (`v2:1227`) | **KEEP**; make the implicit guards at `v2:1393, 1908` explicit |
| Drawings | 500/500/500 declared; iFVG boxes stored on `Zone` and updated by `box.set_right` on tail bars; Clean objects deleted and recreated each last-bar tick (`v2:1611-1641, 2132-2141`) | **KEEP** the zone-owned handles. **REPLACE** recreate-per-tick with persistent setters (F16). Add `max_polylines_count` for the forecast |
| Table | `var table`, cleared and rebuilt on `barstate.islast` (`v2:2291-2311`) | **KEEP** last-bar-only updates; overwrite cells instead of clearing (PENG-5, low priority) |
| Alerts | 4 `alert()` (3 close, 1 live), 4 static `alertcondition` (`v2:2079-2093`) | **IMPROVE** to the F17 event model: timeframe in messages, gating, 11 spec classes, placeholders |
| Inputs | 104 inputs, 76 printing in the legend (`v2:59-237`); CW10026 ×4 (`v2:230-237`) | **REPLACE** with the F21 hygiene. The overhaul fixed `display` in the live file (lint: 0 without `display`) |
| Units and sessions | ATR-normalised distances; IANA `tz` default "America/New_York" (`v2:219`); session membership by `time()` on bar open (`v2:970-975`) | **KEEP** the ATR normalisation and IANA zone; **IMPROVE** to the arithmetic overlap membership test and the unit family (slow-floored ATR for geometry only) (R10-corrected) |
| Same-bar ordering | Candle-colour rule in `f_step` (`v2:1440-1441`) | **KEEP** (measured better than TradingView's convention: 88.1% vs 80.6% at 5m on 6 CME futures, n = 97,230; R10 also: BTC 91.0% vs 82.2% at 5m, n = 150,059; 6E 87.8% vs 82.9%, n = 7,151); add an ambiguity counter |
| Learned state | Cumulative `f_calMult`, `f_raceAdj`; ledger from `last_bar_index − calcBars` (`v2:1366-1382, 2038`) | **REPLACE** with bounded memory (F19). *(R10:)* measured in PineTS: DOL Score start-point agreement 0% over the last 1,000 bars, rising to 95-98% with calibration off, so the learners dominate, but a second path-dependent component remains (OFFLINE_TOOLCHAIN §4.4c) |
| Non-standard charts | No guard | **ADD** the F14 guard |
| Data window | 5 plots, `display.data_window` (`v2:2444-2448`) | **KEEP** the pattern within the first-20 output contract |

---

## 8. Open questions and Phase 6 experiments

**Pre-registered experiments** (mirrored in the structured output; the data and tools are named so each can be run as written):

- **EXP-P1 · Prefix-truncation repaint test (PineTS).**
  - Hypothesis: for every confirmed bar t, all confirmed outputs (signal state, target identity (kind, price, anchor time), Draw Score, lifecycle states, alert event flags) computed by a full run equal those from a run on bars 1..N−k followed by k streamed updates (with intrabar ticks synthesised from 1-minute data).
  - Sample: ES, NQ, GC, CL (local CME 1m/5m/1h), BTC 1h; 20 truncation points each; k ∈ {1, 50, 500}.
  - Baseline: none (an invariance test).
  - Metric: the share of (bar, output) pairs that are identical.
  - Test: exact equality (floats within 1e-9 relative).
  - Pass: 100% for confirmed outputs; any mismatch is a defect.
  - Live outputs are excluded and reported separately.
  - *(R10)* The harness exists: `apex/validation/pine/repaint_test.mjs --mode prefix`. Its controls show it can fail: it flags leaks, `lookahead_off`, `last_bar_index` windows and negative offsets (OFFLINE_TOOLCHAIN §4.3). Frozen v2 passes it on NQ 1h (3 cuts) and GC 1h (6 cuts) only with `calcBars = 20000`; with the default window, reloads change past values (§4.4 a-b). Use at least 6 cuts: with 2 cuts, a leak control passed by chance (§0.5).
- **EXP-P2 · Start-point parity.**
  - Hypothesis: the active target and signal state agree on ≥ 98% of the last 1,000 confirmed bars between runs started at N and N−1000 calculated bars, and the first disagreement disappears within 2·H bars.
  - Sample: the 5 datasets above × 3 timeframes.
  - Baseline: v2's cumulative learners. *(R10: no longer only expected. Measured to fail in PineTS: 99.7% / 96.4% target agreement, DOL Score 0%, disagreements persisting for more than 5,000 bars; OFFLINE_TOOLCHAIN §4.4c.)* Phase 6 also toggles each path-dependent rule separately (race adjustment, challenger hysteresis, pool trimming, empirical PoT) to isolate the residual component.
  - Metric: agreement %; convergence lag.
  - Test: exact count.
  - Pass: ≥ 98% and lag ≤ 2·H.
- **EXP-P3 · Bar Replay parity (TradingView, user step).**
  - Hypothesis: outputs seen while stepping Bar Replay Forward over 200 bars equal the outputs after a reload at every confirmed bar, and no RE10143 occurs.
  - Sample: ES 5m (Day mode), BTCUSD 1m (Scalping), EURUSD 1h (Swing).
  - Metric: mismatches; runtime errors.
  - Pass: 0 and 0.
  - Status until the user runs it: NOT RUN.
- **EXP-P4 · Runtime budget (TradingView Profiler, user step).**
  - Hypothesis: the global execution count equals the bar count on 4 reference charts, and the median of 3 runs is below 50% of the observed failure point.
  - Sample: BTCUSD 1m 20k bars, ES 5m, EURUSD 1h, SPY 4h; Clean and Debug styles; `calcBars` at 5,000 and the maximum.
  - Baseline: v2.
  - Metric: executions / bars; median ms; top-5 lines.
  - Pass: ratio 1.00; median ≤ 0.5 × the failure point (the failure point is measured by raising `calc_bars_count` until a timeout, or by the observed plan limit).
- **EXP-P5 · Lint validity.**
  - Hypothesis: the R9 lint has 100% recall on a known-positive corpus (XAUUSD `f_killLines` 5 lines; a planted file with ≥ 3 cases per rule R1–R7), and every finding on the final script is adjudicated.
  - Baseline: the validator.
  - Metric: recall; adjudicated false-positive rate.
  - Pass: recall = 100% on the corpus; 0 unadjudicated findings.
  - Partial result this session: R1 recall 5/5 on XAUUSD versus the validator's 0/5. *(R10 re-run: reproduced. The project's APX1 also catches 5/5, and OFFLINE_TOOLCHAIN's negative control P9 adds one planted case.)*
- **EXP-P6 · Alert deduplication and gating.**
  - Hypothesis: across ≥ 3 live or replayed sessions, alerts per (class, entity, bar) ≤ 1; 0 alerts for unannounced targets; 0 intrabar alerts from close-based conditions; every fired (class, entity) reappears in the reloaded historical event series.
  - Metric: counts from the TradingView alert log versus the script's event plots.
  - Pass: all four hold.
- **EXP-P7 · Live-condition monotonicity.**
  - Hypothesis: each condition allowed to alert intrabar is monotone within a bar (once true it stays true at close), given committed levels.
  - Method: proof by construction plus a PineTS tick-stream test on 1m-synthesised ticks.
  - Pass: 0 true-then-false transitions within a bar.
- **EXP-P8 · Instrument matrix smoke and scale invariance.**
  - Hypothesis: no runtime errors and identical ATR-unit outputs on a ×100 price-rescaled copy of each series. Tick distances are integers. Session windows stay aligned in exchange time across the 2026 US/EU DST transition weeks.
  - Sample: ES, NQ, GC, CL, 6E (CME), EURUSD, USDJPY, BTCUSD spot, a BTC perpetual, SPY, an equity (TradingView for the last four; local data for the rest).
  - Pass: all hold. Instruments without data are marked NOT RUN.
- **EXP-P9 · Drawing budget stress.** V-F15 as specified.
- **EXP-P10 · Compile (user step).**
  - Hypothesis: 0 errors; warnings listed and justified.
  - Pass: 0 errors; no CW10003 or CW10026.

**Open questions:**
1. What is the actual total execution budget per plan? It is undocumented (F20); EXP-P4 measures a failure point instead.
2. Does the struct-F2 freshness variant behave identically in realtime given feed races? This is V-F11b.
3. Does `display.price_scale` on a plot enter autoscale? (study `competitors` COMP-7, unverified)
4. Are Data-Window-only plots included in the CSV export? (F24)
5. What is TradingView's exact `ta.pivothigh` tie rule? Study `smc_impl` §1.15 reports "newest equal bar wins" from two emulators; a one-line TradingView check remains.
6. Does a never-executed dynamic request still load its dataset? Undocumented (study `pine_eng` "considered").
7. Which `syminfo` field, if any, reliably flags continuous-futures rolls? `current_contract` is unverified.
8. How far does the colour rule for same-bar ordering hold on crypto and FX? Untested. *(R10: partly answered. It holds on BTC (2025-06 to 2026-11, 5m to 4H) and on the 6E future (5 weeks); see F13. Spot FX and equities remain open.)*
9. *(R10)* Does `time_close(tf, session, tz)` treat a bar close equal to the session start as inside the session? The answer decides whether the time()/time_close() OR-test adds a pre-session bar (F22). It is a one-line TradingView check; until it is done, use the arithmetic test.
10. *(R10)* Which λ (or window) per learned quantity reconciles start-point parity with doc 13's display minima? Neither λ = 0.99 nor λ = 0.999 satisfies both (F19). The answer is Module 21's decision, informed by EXP-P2 runs at several λ.

---

## 9. Sources

**Official manual mirror `[J]`** (`scratchpad/docsrc/jabez4jc_pinescriptv6/`; mirrored from tradingview.com/pine-script-docs; opened this session):
- `writing_scripts/limitations.md` (all limit numbers); `writing_scripts/profiling_and_optimization.md`; `writing_scripts/debugging.md`; `writing_scripts/style_guide.md`; `writing_scripts/publishing.md`.
- `language/type_system.md`; `language/execution_model.md`; `language/variable_declarations.md`; `language/user_defined_functions.md`; `language/loops.md`; `language/arrays.md`; `language/maps.md`; `language/objects.md`; `language/methods.md`; `language/enums.md`; `language/operators.md`; `language/conditional_structures.md`.
- `concepts/other_timeframes_and_data.md`; `concepts/repainting.md`; `concepts/bar_states.md`; `concepts/alerts.md`; `concepts/inputs.md`; `concepts/time.md`; `concepts/sessions.md`; `concepts/strings.md`; `concepts/non_standard_charts_data.md`.
- `visuals/lines_and_boxes.md`; `visuals/tables.md`; `visuals/text_and_shapes.md`.
- `reference/core.md`; `reference/ta.md`; `reference/syminfo.md`; `reference/ticker.md`; `reference/chart.md`; `reference/math.md`; `reference/timeframe.md`; `reference/input.md`; `reference/log.md`.
- `errors/CW10003.md`; `errors/CW10026.md`; `errors/RE10143.md`.
- `migration_guides/to_pine_version_6.md`; `release_notes.md`; `faq/general.md`.

**Second mirror `[M]`** (`scratchpad/docsrc/mmmy_pine-script-doc-v6/`): `pine-script-docs/language/user-defined-functions.md:811` and `pine-script-docs/concepts/other-timeframes-and-data.md`, opened this session as cross-checks. Its `anti-patterns/` folder was opened only to confirm it is unofficial third-party commentary; it is not cited for any claim.

**Study reports (verified by their B passes; numbers quoted with their samples):**
- `study/pine_eng.final.md`: §1.1–1.22, §2.1 same-bar ordering on 6 CME futures 1m, about 140k bars; §2.2 lookahead leak, about 33k signals; PENG-1 to PENG-12.
- `study/ux_design.final.md`: §1.1, §1.2, §1.4, §1.13, §1.14, §2.6.
- `study/competitors.final.md`: §1.7, §1.10, COMP-2, COMP-7, COMP-9.
- `study/smc_impl.final.md`: §1.14–1.16, SMC-5, SMC-8, SMC-10, §5.

**TradingView help pages:** cited only as quoted by those reports, via search summaries; not opened in this session. Graded moderate:
- 43000742437 (Pine Screener);
- 43000690939 (alert throttle);
- 43000773984 (alert history);
- 43000537255 (chart data export).

**Project files:**
- `scratchpad/brief/baseline_v2.pine` (frozen v2) and `indicators/dol_engine.pine` (live, `48fb4d3`);
- `apex/research/inspection/I1_dol_lineage.md`, `I2_signal_lineage.md`; `apex/research/WORKSPACE_INSPECTION.md`;
- `apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`;
- `dev-notes/brief/APEX_ULTIMATE_SPEC.md` §19 and `dev-notes/brief/APEX_INFINITY_SPEC.md` Parts XIII, XVII and XVIII;
- legacy `apex/legacy/XAUUSD_Fast_Balanced_Pro.pine`, `DOL_Engine_early.pine`, `liquidity-flow-pro.pine`, `mnq_orb/MNQ_5m_ORB_Signals.pine`.

**Measurements run in this session:**
- `scratchpad/r9_lint/pine_lint.py` (written for this document) on v2 frozen, v2 live and four legacy files;
- `scratchpad/pine_harness/validate.cjs` (`pinescript-v6-validator` 0.4.3) on v2 frozen and the XAUUSD legacy script.
- Results are in F23.

**Added by the R10 review (2026-12-03; opened or run in the review session):**
- `apex/research/OFFLINE_TOOLCHAIN.md` (§0, §2.2, §4.4, §5, §6, §9): the toolchain deliverable, PineTS runs of v2, the parity register.
- `[J] reference/request.md:300` (`calc_bars_count` default); `reference/timeframe.md:132-164`; `reference/time.md:378-410`; `concepts/time.md:752`; `language/variable_declarations.md:766-770`; `concepts/alerts.md:303, 362-365`; `language/type_system.md:914, 942`; `reference/ta.md` (ema 650, rma 1333, wma 1899).
- `apex/MARKET_KNOWLEDGE_BASE/09_volatility.md`, `11_statistical_mathematics.md`, `13_probability_calibration.md` (§3.3, §3.4, §3.8) for the unit and minimum-n rules.
- Scripts and outputs in `scratchpad/r10_18/`:
  - `session_overlap.py`, `decay_ess.py`, `math_checks.py`, `ltf_ambig.py`, `order_rules_lab2.py`, `cite_extract.py`, `fields_check.py`;
  - outputs in `scratchpad/r10_18/rerun/`: validator, lint, the PineTS NQ 1h log, session overlap, decay/ESS, ATR floor, intrabar ambiguity, order rules.

---

## Red-team review (R10)

Reviewer: R10, independent red team and QA. I did not write this document. Review date: 2026-12-03. An earlier R10 attempt was interrupted by the usage limit before it wrote anything into this file. Every number below was recomputed in this session; none is carried over from that attempt.

**Verdict: PASS WITH FIXES.**
- The document is well sourced. All 181 `[J] file:line` citations resolve in the mirror; a 182nd regex match was the `[M]` cite, which also exists. The quoted passages I read support their claims.
- The 36 `v2:NNN` ranges I checked point at the cited code. The study numbers match their reports. All 24 features carry the 13 template fields, which cover the spec's 10 required fields.
- I found and fixed in place:
  - two Pine errors (a wrong qualifier claim and a formula that would not compile);
  - one arithmetic bug (`na` propagation);
  - one new correctness risk (the session OR-test);
  - two cross-document conflicts (the ATR unit; the decay λ versus doc 13's minimum-n);
  - one recommendation that measurably causes reload repaint (the `last_bar_index` window);
  - stale toolchain evidence superseded by `apex/research/OFFLINE_TOOLCHAIN.md`.

### What was checked
- **Citations.** `scratchpad/r10_18/cite_extract.py` printed every cited mirror range (181 `[J]` plus 1 `[M]`). I read the load-bearing ones directly: limits, qualifiers, `time`/`time_close`, `timeframe.from_seconds`, `calc_bars_count`, placeholders, rollback, `varip`, shadowing, loops and the migration guide.
- **Study claims.**
  - `pine_eng`: §1.1-1.22, §2.1 (88.1-88.6% vs 80.5-81.8%; n = 97,230 / 8,092), §2.2 (49.6% vs 59.5%, about 33k signals) and §2.3. All match.
  - `ux_design`: about 411 legend characters, 0 of 24 files hide inputs, the hide pattern in 10 of 24 files, §2.6. All match.
  - `competitors`: the 15-in-3-minutes throttle, alert-fatigue override rates of 79.8-90%, `str.format` separators, COMP-2A, COMP-7, COMP-9. All match.
  - `smc_impl`: SMC-5, the tie rule, backpainting. These match, except for κ (change 8).
  - `session_stats` / `ict_time`: the 1H NY AM range is wrong on 76.2% of days. Matches.
- **Toolchain re-run (R10, 2026-12-03).**
  - `pinescript-v6-validator` 0.4.3 on 4 files: v2 frozen 0 errors / 2 warnings; live 0 / 2; XAUUSD 0 / 6; early DOL 0 / 1.
  - `pine_lint.py` on the same 4 files: every cell of the F23 table reproduces.
  - Project APX lints (`apex/validation/pine/validate.cjs`): XAUUSD APX1 = 5 errors, APX2 = 8, APX7 = 5; v2 = 0 / 0 / 8 info.
  - PineTS 0.13.1 `run_pinets.mjs` on v2 NQ 1h: 6,271 bars, 0 runtime warnings.
  - The F23 support matrix matches reality. Its "not run" cells and its statement that "PineTS has not been run on v2" were stale and are corrected (changes 13-14).
- **Worked examples recomputed (Python; scripts and outputs in `scratchpad/r10_18/`).**
  1. Platform arithmetic: 162,560 / 20,320 = 8.00× restarts; (228.3 − 340.8)/340.8 = −33.0% from the merge; v2 tuple elements 12×3 + 5 + 6 + 5 = 52, live 52 + 6 + 4 = 62; plot plan 4 + 20 + 11 = 35 of 64; tuple headroom 127 − 100 = 27; λ = 0.99 gives λ³⁰⁰ = 0.049. All as stated.
  2. Decayed-learner effective sample versus doc 13's minimum-n (`decay_ess.py`). This produced change 10.
  3. ATR-floor binding rates on 6 CME futures (`math_checks.py`). This produced change 8.
  4. Same-intrabar ambiguity by intrabar size (`ltf_ambig.py`). This produced change 15.
  5. Session membership under four rules (`session_overlap.py`). This produced change 7.
  6. The colour rule versus TradingView's rule on BTC and 6E (`order_rules_lab2.py`). This answered open question 8 in part.
  7. FX pip heuristic: 10 × mintick is right for 5-digit and 3-digit (JPY) quotes and wrong for 4-digit feeds, as stated.

### Changes made (in place)
1. **F1, §2.** `ta.ema` (and `ta.rma`) take **simple int**, not series int (`ta.md:650, 1333`). Corrected the list and the consequence: adaptive EMA and RMA lengths also need hand-written recursions.
2. **F2.** `q · w · f(x)` is `na`, not 0, when `x` is `na`, because `na` propagates (`type_system.md:914`). Replaced with `c = q == 1 ? w·f(x) : 0.0` and renormalisation guarded by `Σ(q·w) > 0`; otherwise "no data", never 0.
3. **F13.** `timeframe.from_seconds(math.max(60, timeframe.in_seconds()/k))` passes a float in v6 (int ÷ int is fractional), and the function takes an int, so it would not compile. Wrapped it in `int()`.
4. **F13.** Without `calc_bars_count`, `request.security_lower_tf` retrieves only the plan's chart-bar count, not the intrabar cap (`request.md:300`; `limitations.md:269`). Added the explicit argument and a worked sizing per plan.
5. **F6.** Added the PineTS 0.13.1 streaming rollback defect R-6 (51 of 60 live bars wrong for a `D high[1]` probe).
6. **F18.** "PineTS reports `isrealtime` false when the market is closed" describes 0.14.0's changelog. The installed 0.13.1 does the opposite on the last bar (R-4) and has no confirmed-realtime HTF state (R-12). Corrected.
7. **F22, §6, §7.3, §7.5.** The `time() or time_close()` OR-test depends on an undocumented boundary rule. If a close timestamp equal to the session start counts as inside, the OR-test adds one wrong pre-session bar per session per day on 5m, 15m and 1H charts (worked example). Replaced it with the arithmetic overlap `time < E and time_close > S`, which had 0 errors on every timeframe and session in the example. Added open question 9.
8. **F22, §2.** κ = 0.5 has no source: SMC-5 specifies κ = 1, graded weak, for pool geometry only. The binding rates are 8.1% of 5m bars and 1.1% of 1H bars at κ = 0.5, versus about 59-60% at κ = 1 (6 CME futures, about 95k 5m and 33k 1H bars). The "0.55-1.6" range is SMC-5's hour-of-day medians. Added the warm-up `na` guard and the ATR > 0 guard.
9. **§4, §7.1 R9-06, §7.3 item 12, §7.5.** "The slow-floored ATR applies everywhere" conflicts with docs 09, 11 and 13, which fit the probabilities in √(ATR14·ATR100) or clock units. Replaced it with a Module 02 **unit family**: each consumer uses the unit its calibration was fitted in.
10. **F19 (a), §7.1 R9-08, §6, §8 Q10.** λ = 0.99 gives W = 100 and Kish n = 199, below doc 13's ECE display minimum (≥ 2,000 outcomes, §3.8) and E4's ≥ 1,000. λ ≥ 0.999 meets that minimum but needs about 3,000 shared events (about 4,300-6,000 bars) to converge to a 5% residual, which exceeds the Basic plan's 5,000 bars. Recorded the trade-off: λ is set per quantity from doc 13, learned terms reach plotted values only through shrinkage, and non-converging displays are labelled history-dependent. Also noted that a 5% residual still flips near-tie decisions.
11. **F19 (b), §7.2 new item 14, §7.5.** The recommended `inCalc = bar_index ≥ last_bar_index − calcBars` is itself a reload-repaint source. Measured on v2 in PineTS: 186-779 past DOL Price bars changed on reload; the runs were identical with the window covering all bars (OFFLINE_TOOLCHAIN §4.4 a-b). Rewrote the rule so confirmed state never depends on `last_bar_index` or `calc_bars_count`. Changed §7.5's "KEEP `inCalc`" to CHANGE.
12. **F19 evidence, classification, recommendation; §8 EXP-P2.** "Magnitude unmeasured" is superseded. v2 fails start-point parity: 99.7% / 96.4% target agreement, DOL Score 0%, disagreements persisting for more than 5,000 bars. With calibration off it is 99.9% / 99.6% but still persistent, so bounded memory is necessary but not sufficient. Added the existing harness commands.
13. **F23 evidence.** "PineTS has not been run on v2" is superseded by OFFLINE_TOOLCHAIN (runs of NQ 1h, GC 1h and ES 5m; a 10-run smoke matrix). Added R10's re-run, the APX1-APX7 lints and their overlap with and gaps against R1-R7, the R2 ternary hits (valid under CW10003), and the risk that `pine_lint.py` is erased from the scratchpad.
14. **F23 table.** Filled the validator cells marked "not run" (live 0/2, early DOL 0/1) and R7 "—" → 0, all R10 re-runs.
15. **F13 V-F13.** "AMBIG < 1% on 1H" is plan-dependent. Measured: 0.06% with 1m intrabars, 0.84% with 5m, 1.08% with 6m (the Basic plan's sizing), 2.99% with 10m; 3.93% on 5m charts even with 1m intrabars. Added the table. Noted that trial-level ambiguity can exceed these bar-level shares and is unmeasured.
16. **F13, §5 assumption 3, §7.5, §8 Q8.** Partly answered open question 8: the colour rule beats TradingView's convention in every cell on BTC (5m 0.910 vs 0.822, n = 150,059; 1H 0.883 vs 0.795, n = 13,103) and on 6E (5m 0.878 vs 0.829, n = 7,151). The ES control reproduces the study. Grade moderate; spot FX is untested.
17. **F17, §7.1 R9-13.** The 20-plot limit is documented only for `{{plot_N}}`; `{{plot("title")}}` has no stated limit. Kept the policy and corrected the wording.
18. **F11, §2.** The grade was split: E strong (mechanism) and A moderate (leak magnitude, one simple-signal replication).
19. **§4, EXP-P8.** "Proves" became "checks" and "demonstrating on the tested series". EXP-P8's ×100 rescale must scale `mintick` too.
20. **F10, §7.3 item 2 (spec gap).** Spec §19 "No duplicate declarations" was not covered. Added: shadowing is only a compiler warning (`variable_declarations.md:766-770`); APEX treats it as a defect.
21. **Additions.**
    - F7: on 24/7 1-minute charts a PWH anchor can sit 10,080 bars back, so the clamped left edge is approximate.
    - F22: `dPct` guards against prices ≤ 0; cash is labelled in `syminfo.currency`; the design constants are marked D, unvalidated; offline session tests must avoid the PineTS-broken `time_tradingday` and `session.*` built-ins (R-2, R-3).
    - §7.2 item 15: negative plot offsets (APX6).
    - EXP-P1: harness pointer; at least 6 cuts.
    - §9: R10 sources and scripts.

No production code was edited, and no file other than this document was written apart from scratch scripts in `scratchpad/r10_18/`.

### Residual concerns (not resolvable offline; carried to Phase 6 or the user's TradingView steps)
1. **Unverified behaviour that only TradingView can settle:**
   - `time_close(…, session)` boundary semantics (Q9);
   - the `calc_bars_count` default reading for `security_lower_tf`;
   - the struct-F2 freshness variant under realtime feed races (V-F11b; PineTS cannot represent it, R-12);
   - `{{plot("title")}}` beyond plot 20;
   - the `ta.pivothigh` tie rule;
   - whether `display.price_scale` plots enter autoscale;
   - CSV export of Data-Window-only plots;
   - whether a never-executed dynamic request loads its dataset;
   - plan execution-time budgets (graded weak);
   - the sub-dollar tick risk.
2. **TradingView help-page facts are still second-hand:** the screener's 5 requests and 500 bars, the 15-in-3-minutes throttle, alert-history growth and chart export. They come via the study reports' search summaries and were not opened in this review (web access unused). They stay graded moderate.
3. **The λ versus minimum-n tension (F19, Q10) is unresolved by design.** Module 21 must choose λ per quantity, and EXP-P2 should be run at several λ. The second path-dependent component in v2 is not yet isolated.
4. **The R9 lint and the R10 scripts live in the session scratchpad.** Copy them to `apex/validation/pine/` before Phase 5, or the F23 evidence becomes unreproducible.
5. **The R4 "implicit guard" adjudications (F8) are correct for v2** (`f_profile` is reached only with `lvV.size() ≥ 12`; `vSm` has `lvnRows` ≥ 10 rows), but they rely on input bounds. APEX should guard locally, as F8 says.
6. **The κ, volume-flag and pip constants (F22) are untested design choices.** The ATR floor's benefit is graded weak in SMC-5 and was not measured against outcomes here.
