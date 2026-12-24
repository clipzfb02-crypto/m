#!/usr/bin/env python3
"""mk_controls.py: builds the planted-control scratch copies of the R-67 milestone control stage (ARCH §20.2 R-67;
VALIDATION_PLAN DEV-50, DEV-52; STEP_LOG "FOLLOW-UP for the S9 fixer" item 7, as corrected by the "S9 T5 ruling
check") from the step's engine file, plus the manifest that t5_eval.py milestone reads.

The controls are scratch copies. They are never committed into the .pine; step_gate.sh writes them to its work
directory ($T5_MS_DIR, default $SCR/t5_ms_S<k>) and runs each with the T5 probe appended.

  id         variant   twin       files       planted defect
  PC-1       pc1       unmod      NQ60, ES5   registry re-entry on bar_index % 7 (instead of the engine's tau % 5)
  PC-3       pc3       unmod      NQ60, ES5   a phantom BSL / SSL at the first engine bar with ATR14, inserted
                                              through f_insertLiq (SRC_SWING)
  PC-5       pc5       unmod      NQ60, ES5   registry re-entry on bar_index % 5
  PC-HD5     hd5       unmod      NQ60, ES5   ta.cum(ta.tr(true)) / (bar_index + 1) as FVG_MIN's unit
  PC-HD7     hd7c16    unmodc16   NQ60        oldest-first eviction at the pool cap; the cap is lowered to 16 in the
                                              control and in its twin alike (at 40 it is NOT EXERCISED: the NQ 1h
                                              pool first fills at bar 3,893)
  PC-HD8     hd8       unmod      NQ60, ES5   point levels confirmed on bars < 50 skip the sweep transition
  D1         d1        unmod      NQ60, ES5   the checker's defect D1: the first bar's time leaks into target
                                              eligibility (lv.formT >= the time of the chart's first bar)
  D2         d2        unmod      NQ60, ES5   the checker's defect D2: the 2-bar challenger counter advances only on
                                              an even bar_index
  PC-CZ1     cz1       unmod      NQ60, ES5   R-19's Classic-zone hold length reads bar_index parity: 2 engine bars on
                                              an even bar_index, 3 on an odd one (ARCH §20.2 R-106 item 9; S16b).
                                              Only the skip 1,009 changes bar_index parity, so it must FAIL on the
                                              (full, 1,009) pair of both whole files; the skips 250 and 1,000 are
                                              expected not to detect it (recorded, not a miss). Built only when named
                                              (S16 era: the base must define m17.czCh).
  PC-HOLD1   hold1     unmod      NQ60, ES5   hCh off by one on one bar (ARCH §20.2 R-148; S20): the first engine bar at or
                                              after bar_index 1,500 with a shown target. Each run's R-142 replay must
                                              fail on it, so it must FAIL on the "DOL side" clause with both targets
                                              agreeing, on the (full, 1,009) pair of both whole files at least. Built
                                              only when named (S17 era: the base must hold R-142's hCh line).
  PC-HOLD2   hold2     unmod      WALK        N_HOLD = N_CH + 1 (ARCH §20.2 R-149; S17b; built only when named)
  PC-HOLD3   hold3     unmod      WALK        HOLD_DELTA 0.15 instead of 0.20
  PC-HOLD4   hold4     unmod      WALK        hCh restarts at 1 when the rival's object changes (R-142 keeps counting)
  PC-HOLD5   hold5     unmod      WALK        the held target's pPrior is read from T of its side, not from dolLv
  PC-HOLD6   hold6     unmod      WALK        a zone target is reached at its midpoint (Z3), not one tick into its
                                              near edge
  PC-HOLD7   hold7     unmod      WALK        dolHit off: a reached object is never flagged, so it can be shown again
  PC-HOLD8   hold8     unmod      WALK        where F-30b's c is flagged, c_σ is the last (not the first) unflagged
                                              object in §8.3 order (S17b review; passes R-150's bound alone)
                                              PC-HOLD2 ... PC-HOLD8 run with probes/S17_hold_probe.pine on the four
                                              synthetic walks of checks/r142_dol_hold_sim.py --write-csv ("WALK"); each
                                              must FAIL tools/dol_hold_eval.py replay on at least one walk, and the
                                              unmodified copy must PASS it on all four (behavioural/S17.sh B7). PC-CZ1
                                              is S16-only (obsolete from S17; R-142 removed R-19's hold).
  UNMOD     unmod     -          NQ60, ES5   the unmodified copy (byte-identical to the base)
  UNMOD-C16  unmodc16  -          NQ60        PC-HD7's twin: the unmodified copy with POOL_CAP 16

The Draw Score ring controls of ARCH §20.2 R-94 (STEP_LOG "ARCHITECT RULING R-94 (2026-12-11)", item 3; S10 era
only; built only when named). Twin: the unmodified copy. Datasets: NQ60 (the full NQ 1h file; skips 0 and 250) and
ES5F (the full ES 5m file; skips 0, 1,000 and 1,009); BALANCED, with the T5 probe (behavioural/S10.sh B6c). R-94 allows
ES 5m's full file or its first 4,000 bars: on the first 4,000 bars the unmodified copy fails C3 (R-67 on "Target ▼ price
[L1]": the same 74 P bars as on the full file, 0 unattributed, but a 2.48 % share of 2,987 compared bars and 96.9 % tail
agreement), so the stage uses the full file:
  id         variant   files            clause     planted defect
  PC-DS1     ds1       NQ60, ES5F       C1         f_mInsert inserts at array.binary_search_leftmost (DOL AI-6)
  PC-DS2     ds2       NQ60, ES5F       C1         f_dsCount drops the equality fix (m.get(r) < v, not <= v)
  PC-DS3     ds3       NQ60, ES5F       C1         501 ring slots: the window is bar_index in [t - 500, t]
  PC-DS4     ds4       ES5F             C4         lvr's ATR100 is ta.rma(ta.tr(true), 1000) (0.999^n residue)
  PC-DS5     ds5       NQ60, ES5F       C1         no push (both sides) on engine bars with bar_index % 7 == 0
  PC-DS6     ds6       NQ60, ES5F       C4-target  the challenger count advances only when bar_index % 7 != 0
"C4-target": C4 fails on a bar whose ring holds a target slot R-67 leaves unattributed. R-105 (S12): PC-DS5 is named for
C1 (eta* is exported on bars whose slot the ring never received); "no-sigma" (an unattributed DS bar whose ring holds no
Sigma slot) is a checker sentinel of t5_eval, not a clause, and its bars are reported. R-102 struck the first-4,000-bar
option above: the stage runs on the whole NQ_1h.csv.gz and ES_5m.csv.gz only (the paragraph is history).

PC-1, PC-3, PC-5, PC-HD5, PC-HD7 and PC-HD8 are the lead's and part A's text from
apex/APEX_TESTS/phase5/t5_analysis/lead/mk_controls.py, unchanged (same bytes, so the same run keys); D1 and D2 are
the ruling checker's defects (t5_analysis/check/mk.py, d1.diff, d2.diff), rebuilt on the hooked engine.

Engine eras. The base is read as the S10 engine (M17's per-side selection, ARCH §8.3, E-7) when it defines
f_selSide(, else as the S9 engine. S10 changed four anchors, so the same defects are planted on the S10 text:
  PC-3    f_insertLiq takes both protected ids (keepA, keepB; E-7): the phantom inserts pass -1, -1;
  PC-HD7  f_farthest skips both protected ids: the planted line keeps both and evicts oldest first (from S17 it
          also skips the shown target dolId, R-142; the planted line keeps all three, S20);
  D1      the eligibility test is f_selSide's band line (lqPool objects of the side, 0.25 <= d <= 6); pcFirst is
          declared after leadSide (§11);
  D2      the challenger count is F-30b's nCh (the same key kappa): it advances only on an even bar_index.
The other anchors (PC-1, PC-5, PC-HD5, PC-HD8, the cap) are the same text in both eras.

Each anchor must occur exactly once in the text it is applied to, or the build stops (the control would not be the
one planted). The base must hold no "PLANTED" line. Every built control is checked to differ from its twin, and the
manifest records the number of lines each one adds and removes against its twin.

  python -I mk_controls.py --base apex/APEX_ULTIMATE.pine --out DIR [--controls PC-1,PC-3,...]
      -> DIR/<variant>.pine for the unmodified copy, the named controls (default: all) and their twins, and
         DIR/manifest.json {base, base_sha256, variants: {variant: {role, id, twin, datasets, defect, file, sha256,
         lines_added, lines_removed}}}
Exit 0 = built; 2 = usage error, unknown control id, or an anchor that does not occur exactly once."""
import difflib
import hashlib
import json
import os
import sys


class AnchorError(Exception):
    pass


def rep(s, old, new):
    n = s.count(old)
    if n != 1:
        raise AnchorError(f"anchor occurs {n} times (must be once): {old[:100]!r}")
    return s.replace(old, new)


REG = "    if lqReg.size() > 0 and (f_tau() % REENTRY_TAU == 0 or regNew)\n"
CAP = "const int   POOL_CAP    = 40          // lqPool, live candidates (DOL §3.4; v2 poolMax)\n"


def era(src):
    """"S10" when the base has M17's per-side selection (f_selSide), else "S9"."""
    return "S10" if "f_selSide(" in src else "S9"


def build(src):
    """All variants, keyed by variant name. The text of PC-1 ... PC-HD8 is the lead's (unchanged at S9; the S10 era
    adapts PC-3 and PC-HD7 to the two protected ids, see the module docstring)."""
    if "PLANTED" in src:
        raise AnchorError("the base already holds a PLANTED line")
    s10 = era(src) == "S10"
    keep = ", -1, -1)\n" if s10 else ", -1)\n"
    out = {"unmod": src}
    # PC-3: persistent first-bar phantom BSL/SSL through the M04 insert API
    pc3 = rep(src, "int  tcB     = nz(time_close, time + tfMs)\n",
              "int  tcB     = nz(time_close, time + tfMs)\nvar bool pc3Done = false  // PLANTED PC-3 (scratch only)\n")
    pc3 = rep(pc3, "        if onSw\n            f_insSwing(s03.evL5, KD_SSL, onEq)\n",
              "        if onSw\n            f_insSwing(s03.evL5, KD_SSL, onEq)\n"
              "    if not pc3Done and not na(atr14)  // PLANTED PC-3 (scratch only)\n"
              "        pc3Done := true\n"
              "        f_insertLiq(KD_BSL, SRC_SWING, timeframe.in_seconds(), high, time, tcB, bar_index, bar_index, time, time, time + tfMs, false, 0, na, false" + keep +
              "        f_insertLiq(KD_SSL, SRC_SWING, timeframe.in_seconds(), low, time, tcB, bar_index, bar_index, time, time, time + tfMs, false, 0, na, false" + keep)
    out["pc3"] = pc3
    # PC-HD8: sticky point levels confirmed on bars < 50 skip the sweep transition
    out["hd8"] = rep(src, "    if this.tradedBy(hi, lo)\n        if this.isZone()\n",
                     "    if this.tradedBy(hi, lo) and (this.isZone() or this.confBar >= 50)  // PLANTED PC-HD8 (scratch only)\n        if this.isZone()\n")
    # PC-HD5: FVG_MIN unit = mean true range since the first bar
    out["hd5"] = rep(src, "bool  bullFVG  = low > high[2] and low - high[2] >= FVG_MIN * atr14\nbool  bearFVG  = high < low[2] and low[2] - high >= FVG_MIN * atr14\n",
                     "float pcU      = ta.cum(ta.tr(true)) / (bar_index + 1)  // PLANTED PC-HD5 (scratch only)\n"
                     "bool  bullFVG  = low > high[2] and low - high[2] >= FVG_MIN * pcU\nbool  bearFVG  = high < low[2] and low[2] - high >= FVG_MIN * pcU\n")
    # PC-1 / PC-5: registry re-entry keyed on the chart's bar_index (the v2 scheme) instead of the engine's tau
    out["pc1"] = rep(src, REG, "    if lqReg.size() > 0 and (bar_index % 7 == 0 or regNew)  // PLANTED PC-1 (scratch only)\n")
    out["pc5"] = rep(src, REG, "    if lqReg.size() > 0 and (bar_index % 5 == 0 or regNew)  // PLANTED PC-5 (scratch only)\n")
    # PC-HD7 and its twin: the pool cap lowered to 16 in both; the control evicts oldest first (f_farthest serves the
    # trim and the room rule)
    c16 = rep(src, CAP, "const int   POOL_CAP    = 16          // lqPool, live candidates (DOL §3.4; v2 poolMax)  // PLANTED cap 16 for PC-HD7 and its twin alike (scratch only)\n")
    out["unmodc16"] = c16
    s17 = "            if l.id != keepA and l.id != keepB and l.id != dolId and (wI < 0 or d > wD or (d == wD and l.keyAbove(lqPool.get(wI))))\n"
    if s10 and s17 in c16:
        # S17 era (ARCH §20.2 R-142 "Protection"): f_farthest also skips the shown target dolId; the planted line keeps
        # all three protected ids and evicts oldest first (S20)
        out["hd7c16"] = rep(c16, s17, "            if l.id != keepA and l.id != keepB and l.id != dolId and wI < 0  // PLANTED PC-HD7 (scratch only; oldest first)\n")
    elif s10:
        out["hd7c16"] = rep(c16, "            if l.id != keepA and l.id != keepB and (wI < 0 or d > wD or (d == wD and l.keyAbove(lqPool.get(wI))))\n",
                            "            if l.id != keepA and l.id != keepB and wI < 0  // PLANTED PC-HD7 (scratch only; oldest first)\n")
    else:
        out["hd7c16"] = rep(c16, "            if l.id != keepId and (wI < 0 or d > wD or (d == wD and l.keyAbove(lqPool.get(wI))))\n",
                            "            if l.id != keepId and wI < 0  // PLANTED PC-HD7 (scratch only; oldest first)\n")
    # D1 (the ruling checker's defect): the first bar's time leaks into target eligibility. A var initialised on the
    # chart's first bar holds that bar's time (the role firstBarTime would play); the nearest in-band candidate must
    # have formed at or after it.
    if s10:
        d1 = rep(src, "var int          leadSide = 0\n",
                 "var int          leadSide = 0\nvar int          pcFirst  = time  // PLANTED D1 (scratch only; the chart's first bar time)\n")
        out["d1"] = rep(d1, "                if l.dAtr >= BAND_LO and l.dAtr <= BAND_HI\n",
                        "                if l.dAtr >= BAND_LO and l.dAtr <= BAND_HI and l.formT >= pcFirst  // PLANTED D1 (scratch only)\n")
    else:
        d1 = rep(src, "var int   challId     = -1\n",
                 "var int   challId     = -1\nvar int   pcFirst     = time  // PLANTED D1 (scratch only; the chart's first bar time)\n")
        out["d1"] = rep(d1, "            if lv.isLiveTgt() and lv.dAtr >= BAND_LO and lv.dAtr <= BAND_HI and lv.dAtr < bD\n",
                        "            if lv.isLiveTgt() and lv.dAtr >= BAND_LO and lv.dAtr <= BAND_HI and lv.dAtr < bD and lv.formT >= pcFirst  // PLANTED D1 (scratch only)\n")
    # D2 (the ruling checker's defect): the 2-bar challenger counter advances only on an even bar_index
    if s10:
        out["d2"] = rep(src, "                nCh := not na(kK) and c.sameKey(kK, kT, kF) ? ch + 1 : 1\n",
                        "                nCh := not na(kK) and c.sameKey(kK, kT, kF) ? (bar_index % 2 == 0 ? ch + 1 : ch) : 1  // PLANTED D2 (scratch only)\n")
    else:
        out["d2"] = rep(src, "    challN  := leads and bId == challId ? challN + 1 : leads ? 1 : 0\n",
                        "    challN  := leads and bId == challId ? (bar_index % 2 == 0 ? challN + 1 : challN) : leads ? 1 : 0  // PLANTED D2 (scratch only)\n")
    return out


def build_ds(src):
    """The Draw Score ring controls of ARCH §20.2 R-94 (STEP_LOG "ARCHITECT RULING R-94 (2026-12-11)", work list item
    3), planted on S10's anchors (M17's ring, §8.4): {variant: text}. S10 era only (the ring exists from S10)."""
    if "PLANTED" in src:
        raise AnchorError("the base already holds a PLANTED line")
    if era(src) != "S10":
        raise AnchorError("the Draw Score controls need the S10 engine (M17's ring); the base is the S9 era")
    out = {}
    # PC-DS1 (ring order): the sorted mirror inserts at binary_search_leftmost (DOL AI-6's off-by-one)
    out["ds1"] = rep(src, "        int j = m.size() == 0 ? 0 : m.binary_search_rightmost(v)\n",
                     "        int j = m.size() == 0 ? 0 : m.binary_search_leftmost(v)  // PLANTED PC-DS1 (scratch only; insert at leftmost)\n")
    # PC-DS2 (rank): the count drops the equality fix (r, not r + 1, when the element at r equals v)
    out["ds2"] = rep(src, "        if m.get(r) <= v\n",
                     "        if m.get(r) < v  // PLANTED PC-DS2 (scratch only; the equality fix dropped)\n")
    # PC-DS3 (window): 501 slots, so the ring keeps bar_index in [t - 500, t] (the slot of bar t - 500 leaves one bar late)
    ds3 = rep(src, "var array<float> dsRingU  = array.new<float>(DS_RING, na)   // cap 500 (DS_RING)\n",
              "var array<float> dsRingU  = array.new<float>(DS_RING + 1, na)  // PLANTED PC-DS3 (scratch only; 501 slots)\n")
    ds3 = rep(ds3, "var array<float> dsRingD  = array.new<float>(DS_RING, na)   // cap 500 (DS_RING)\n",
              "var array<float> dsRingD  = array.new<float>(DS_RING + 1, na)  // PLANTED PC-DS3 (scratch only; 501 slots)\n")
    out["ds3"] = rep(ds3, "    m17.head := (m17.head + 1) % DS_RING\n",
                     "    m17.head := (m17.head + 1) % (DS_RING + 1)  // PLANTED PC-DS3 (scratch only; window [t - 500, t])\n")
    # PC-DS4 (seed): lvr's ATR100 is ta.rma(ta.tr(true), 1000), a 0.999^n residue past R-24 / R-61's bound
    out["ds4"] = rep(src, "float lvr    = atr14 > 0 and atr100 > 0 ? math.log(atr14 / atr100) : na\n",
                     "float pcA1k  = ta.rma(trB, 1000)  // PLANTED PC-DS4 (scratch only; lvr's ATR100 seeded over 1,000 bars)\n"
                     "float lvr    = atr14 > 0 and pcA1k > 0 ? math.log(atr14 / pcA1k) : na  // PLANTED PC-DS4 (scratch only)\n")
    # PC-DS5 (no target in the ring): no push, both sides, on engine bars with bar_index % 7 == 0 (the slot stays empty);
    # eta* is still computed and exported
    out["ds5"] = rep(src, "    if warm\n        f_dsSlot(m17.eUp, m17.eDn)\n",
                     "    if warm\n        f_dsSlot(bar_index % 7 == 0 ? na : m17.eUp, bar_index % 7 == 0 ? na : m17.eDn)  // PLANTED PC-DS5 (scratch only; no push on bar_index % 7 == 0)\n")
    # PC-DS6 (unattributed target): BALANCED's challenger count advances only when bar_index % 7 != 0
    out["ds6"] = rep(src, "                nCh := not na(kK) and c.sameKey(kK, kT, kF) ? ch + 1 : 1\n",
                     "                nCh := not na(kK) and c.sameKey(kK, kT, kF) ? (bar_index % 7 != 0 ? ch + 1 : ch) : 1  // PLANTED PC-DS6 (scratch only)\n")
    return out


BOTH = ["NQ60", "ES5"]
# R-94's control datasets: NQ 1h, the full file (skips 0 and 250), and ES 5m, the full file (skips 0, 1,000, 1,009)
DS_SETS = ["NQ60", "ES5F"]
DS_MANIFEST = {
    "ds1": {"role": "control", "id": "PC-DS1", "twin": "unmod", "datasets": DS_SETS, "clause": "C1",
            "defect": "ring order: the sorted mirror inserts at array.binary_search_leftmost (DOL AI-6's off-by-one)"},
    "ds2": {"role": "control", "id": "PC-DS2", "twin": "unmod", "datasets": DS_SETS, "clause": "C1",
            "defect": "rank: the count drops the equality fix (r, not r + 1, when the element at r equals v)"},
    "ds3": {"role": "control", "id": "PC-DS3", "twin": "unmod", "datasets": DS_SETS, "clause": "C1",
            "defect": "window: the ring keeps bar_index in [t - 500, t] (the slot of bar t - 500 leaves one bar late)"},
    "ds4": {"role": "control", "id": "PC-DS4", "twin": "unmod", "datasets": ["ES5F"], "clause": "C4",
            "defect": "seed: lvr's ATR100 is ta.rma(ta.tr(true), 1000) (ES 5m only: NQ 1h does not read lvr)"},
    "ds5": {"role": "control", "id": "PC-DS5", "twin": "unmod", "datasets": DS_SETS, "clause": "C1",
            "defect": "no push (both sides) on engine bars with bar_index % 7 == 0; eta* still computed and exported"},
    "ds6": {"role": "control", "id": "PC-DS6", "twin": "unmod", "datasets": DS_SETS, "clause": "C4-target",
            "defect": "BALANCED's challenger count advances only when bar_index % 7 != 0"},
}
MANIFEST = {
    "unmod": {"role": "unmodified", "id": "UNMOD", "datasets": BOTH, "defect": "none (byte-identical to the base)"},
    "pc1": {"role": "control", "id": "PC-1", "twin": "unmod", "datasets": BOTH, "defect": "registry re-entry on bar_index % 7"},
    "pc3": {"role": "control", "id": "PC-3", "twin": "unmod", "datasets": BOTH,
            "defect": "phantom BSL / SSL at the first engine bar with ATR14 (f_insertLiq, SRC_SWING)"},
    "pc5": {"role": "control", "id": "PC-5", "twin": "unmod", "datasets": BOTH, "defect": "registry re-entry on bar_index % 5"},
    "hd5": {"role": "control", "id": "PC-HD5", "twin": "unmod", "datasets": BOTH,
            "defect": "ta.cum(ta.tr(true)) / (bar_index + 1) as FVG_MIN's unit"},
    "hd8": {"role": "control", "id": "PC-HD8", "twin": "unmod", "datasets": BOTH,
            "defect": "point levels confirmed on bars < 50 skip the sweep transition"},
    "unmodc16": {"role": "twin", "id": "UNMOD-C16", "datasets": ["NQ60"], "defect": "none; POOL_CAP 40 -> 16 (PC-HD7's twin)"},
    "hd7c16": {"role": "control", "id": "PC-HD7", "twin": "unmodc16", "datasets": ["NQ60"],
               "defect": "oldest-first eviction at the pool cap (cap 16 in the control and its twin)"},
    "d1": {"role": "control", "id": "D1", "twin": "unmod", "datasets": BOTH,
           "defect": "checker D1: target eligibility lv.formT >= the chart's first bar time"},
    "d2": {"role": "control", "id": "D2", "twin": "unmod", "datasets": BOTH,
           "defect": "checker D2: the challenger counter advances only on an even bar_index"},
}
# R-106 item 9's planted control (S16b; built only when named, so the S9-S12 control sets are unchanged)
CZ_MANIFEST = {
    "cz1": {"role": "control", "id": "PC-CZ1", "twin": "unmod", "datasets": BOTH, "must_detect": ["NQ60 s1009", "ES5 s1009"],
            "clause": "DOL side −1/0/+1 [K2·L4]", "targets_agree": ["Target ▲ price [L1]", "Target ▼ price [L1]"],
            "defect": "R-19's Classic-zone hold length reads bar_index parity (2 engine bars on an even bar_index, 3 on an odd one)"},
}
CZ_ANCHOR = "            if m17.czCh >= CZ_BARS\n"
# R-148's planted control (S20; built only when named): hCh off by one on one bar of every run (the first engine bar at
# or after bar_index 1,500 that has a shown target, so one bar of the later-start run). Each run's R-142 replay
# (t5_eval.py hold_replay) must fail on it; the target plots T₊ / T₋ do not read the hold, so they agree.
HOLD_MANIFEST = {
    "hold1": {"role": "control", "id": "PC-HOLD1", "twin": "unmod", "datasets": BOTH, "must_detect": ["NQ60 s1009", "ES5 s1009"],
              "clause": "DOL side −1/0/+1 [K2·L4]", "targets_agree": ["Target ▲ price [L1]", "Target ▼ price [L1]"],
              "defect": "hCh off by one on one bar (the first engine bar at or after bar_index 1,500 with a shown target)"},
}
HOLD_ANCHOR = "        m17.hCh := not na(rv) and rv.pPrior >= hNow.pPrior + HOLD_DELTA ? m17.hCh + 1 : 0\n"


def build_hold(src):
    """PC-HOLD1 (ARCH §20.2 R-148): hCh off by one on one bar."""
    if "PLANTED" in src:
        raise AnchorError("the base already holds a PLANTED line")
    return {"hold1": rep(src, HOLD_ANCHOR, HOLD_ANCHOR +
                         "        var bool pcHold1 = false  // PLANTED PC-HOLD1 (scratch only; hCh off by one on one bar)\n"
                         "        if bar_index >= 1500 and not pcHold1  // PLANTED PC-HOLD1\n"
                         "            m17.hCh += 1  // PLANTED PC-HOLD1\n"
                         "            pcHold1 := true  // PLANTED PC-HOLD1\n")}


# R-149's planted controls (S17b; built only when named). Each must FAIL dol_hold_eval.py's replay (i) on at least one
# of the four synthetic walks of checks/r142_dol_hold_sim.py --write-csv (dataset "WALK"); the unmodified copy must PASS
# it on every walk. The rate gates alone cannot catch a wrong constant (Δ 0.15 or 0.25 passes them; R-149).
WALK = ["WALK"]
HOLDS_MANIFEST = {
    "hold2": {"role": "control", "id": "PC-HOLD2", "twin": "unmod", "datasets": WALK, "defect": "N_HOLD + 1"},
    "hold3": {"role": "control", "id": "PC-HOLD3", "twin": "unmod", "datasets": WALK, "defect": "HOLD_DELTA 0.15"},
    "hold4": {"role": "control", "id": "PC-HOLD4", "twin": "unmod", "datasets": WALK,
              "defect": "hCh reset when the rival's key changes"},
    "hold5": {"role": "control", "id": "PC-HOLD5", "twin": "unmod", "datasets": WALK,
              "defect": "pPrior(dolLv) taken from T of its side"},
    "hold6": {"role": "control", "id": "PC-HOLD6", "twin": "unmod", "datasets": WALK,
              "defect": "a zone reached at its midpoint (Z3), not by one tick into its near edge"},
    "hold7": {"role": "control", "id": "PC-HOLD7", "twin": "unmod", "datasets": WALK,
              "defect": "dolHit off (a reached object eligible again)"},
    "hold8": {"role": "control", "id": "PC-HOLD8", "twin": "unmod", "datasets": WALK,
              "defect": "where F-30b's c is flagged, c_σ is the LAST unflagged object in §8.3 order (S17b review)"},
}
NHOLD_ANCHOR = "int    N_HOLD   = N_CH\n"
DELTA_ANCHOR = "const float HOLD_DELTA   = 0.20\n"
REACH_ANCHOR = "        dolRch := bestSd == 1 ? hw > pR : lw < pR\n"
HIT_ANCHOR = "        hPrev.hit := true\n"
CAND_ANCHOR = "                    else if f_rankFirst(l, c)\n"


def build_holds(src):
    """PC-HOLD2 ... PC-HOLD7 (ARCH §20.2 R-149) and PC-HOLD8 (S17b review), each a one-anchor edit of the R-142 /
    R-144 code."""
    if "PLANTED" in src:
        raise AnchorError("the base already holds a PLANTED line")
    return {
        "hold2": rep(src, NHOLD_ANCHOR, "int    N_HOLD   = N_CH + 1  // PLANTED PC-HOLD2 (scratch only; N_HOLD + 1)\n"),
        "hold3": rep(src, DELTA_ANCHOR, "const float HOLD_DELTA   = 0.15  // PLANTED PC-HOLD3 (scratch only; HOLD_DELTA 0.15)\n"),
        "hold4": rep(src, HOLD_ANCHOR,
                     "        var int pcRiv4 = -1  // PLANTED PC-HOLD4 (scratch only; hCh reset when the rival's key changes)\n"
                     "        m17.hCh := not na(rv) and rv.pPrior >= hNow.pPrior + HOLD_DELTA ? (rv.id != pcRiv4 ? 1 : m17.hCh + 1) : 0  // PLANTED PC-HOLD4\n"
                     "        pcRiv4 := na(rv) ? -1 : rv.id  // PLANTED PC-HOLD4\n"),
        "hold5": rep(src, HOLD_ANCHOR,
                     "        Liq pcT5 = hNow.side == 1 ? bestUp : bestDn  // PLANTED PC-HOLD5 (scratch only; pPrior(dolLv) from T of its side)\n"
                     "        float pcP5 = na(pcT5) ? hNow.pPrior : pcT5.pPrior  // PLANTED PC-HOLD5\n"
                     "        m17.hCh := not na(rv) and rv.pPrior >= pcP5 + HOLD_DELTA ? m17.hCh + 1 : 0  // PLANTED PC-HOLD5\n"),
        "hold6": rep(src, REACH_ANCHOR, REACH_ANCHOR +
                     "        if not na(bestLv) and bestLv.isZone()  // PLANTED PC-HOLD6 (scratch only; a zone reached at its midpoint, Z3)\n"
                     "            float pcMid6 = (bestLv.oTop + bestLv.oBot) / 2.0  // PLANTED PC-HOLD6\n"
                     "            dolRch := bestSd == 1 ? hw >= pcMid6 : lw <= pcMid6  // PLANTED PC-HOLD6\n"),
        "hold7": rep(src, HIT_ANCHOR, "        hPrev.hit := false  // PLANTED PC-HOLD7 (scratch only; dolHit off)\n"),
        # PC-HOLD8 (S17b review): wrong only where F-30b's c is flagged, so R-150's bound (unflagged, in band, no more
        # likely than c) still holds; only the replay's own recomputation of c_σ from the eligible-set slots sees it
        "hold8": rep(src, CAND_ANCHOR,
                     "                    else if (na(sd == 1 ? candUp : candDn) or (sd == 1 ? candUp.hit : candDn.hit)) ? f_rankFirst(c, l) : f_rankFirst(l, c)  // PLANTED PC-HOLD8 (scratch only; the last unflagged object where c is flagged)\n"),
    }


def build_cz(src):
    """PC-CZ1 (ARCH §20.2 R-106 item 9): the hold length of R-19's Classic-zone side reads bar_index parity."""
    if "PLANTED" in src:
        raise AnchorError("the base already holds a PLANTED line")
    return {"cz1": rep(src, CZ_ANCHOR, "            if m17.czCh >= (bar_index % 2 == 0 ? CZ_BARS : CZ_BARS + 1)  // PLANTED PC-CZ1 (scratch only; hold 2 or 3 bars by bar_index parity)\n")}


def line_delta(a, b):
    add = rem = 0
    for ln in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm="", n=0):
        if ln.startswith("+") and not ln.startswith("+++"):
            add += 1
        elif ln.startswith("-") and not ln.startswith("---"):
            rem += 1
    return add, rem


def make(src, controls):
    """The variants to write for the named control ids (when empty: every R-67 control; the R-94 Draw Score controls
    PC-DS1 ... PC-DS6 only when named): {variant: (text, manifest entry)}. The unmodified copy's datasets are those of
    the stages built (R-67: NQ60, ES5; R-94: NQ60, ES5F)."""
    allm = dict(MANIFEST)
    allm.update(DS_MANIFEST)
    allm.update(CZ_MANIFEST)
    allm.update(HOLD_MANIFEST)
    allm.update(HOLDS_MANIFEST)
    ids = {v["id"]: k for k, v in allm.items() if v["role"] == "control"}
    unknown = [c for c in controls if c not in ids]
    if unknown:
        raise AnchorError(f"unknown control id(s) {unknown}; known {sorted(ids)}")
    ds_ids = [c for c in controls if ids[c] in DS_MANIFEST]
    cz_ids = [c for c in controls if ids[c] in CZ_MANIFEST]
    hold_ids = [c for c in controls if ids[c] in HOLD_MANIFEST]
    holds_ids = [c for c in controls if ids[c] in HOLDS_MANIFEST]
    r67 = not controls or len(ds_ids) + len(holds_ids) < len(controls)
    r67_core = not controls or len(ds_ids) + len(cz_ids) + len(hold_ids) + len(holds_ids) < len(controls)
    files = build(src) if r67_core else {"unmod": src}
    if ds_ids:
        files.update(build_ds(src))
    if cz_ids:
        files.update(build_cz(src))
    if hold_ids:
        files.update(build_hold(src))
    if holds_ids:
        files.update(build_holds(src))
    keep = set(MANIFEST) if not controls else {"unmod"} | {ids[c] for c in controls} | {allm[ids[c]]["twin"] for c in controls}
    out = {}
    for k in sorted(keep):
        ent = dict(allm[k])
        if k == "unmod":
            ent["datasets"] = list(dict.fromkeys((BOTH if r67 else []) + (DS_SETS if ds_ids else []) + (WALK if holds_ids else [])))
        base = files[ent["twin"]] if ent["role"] == "control" else src
        add, rem = line_delta(base, files[k])
        if ent["role"] == "control" and add == 0 and rem == 0:
            raise AnchorError(f"{ent['id']} does not differ from its twin")
        if k == "unmod" and files[k] != src:
            raise AnchorError("the unmodified copy is not byte-identical to the base")
        ent.update(lines_added=add, lines_removed=rem)
        out[k] = (files[k], ent)
    return out


def main(argv):
    opt = {"base": None, "out": None, "controls": ""}
    i = 0
    while i < len(argv):
        if argv[i] in ("--base", "--out", "--controls") and i + 1 < len(argv):
            opt[argv[i][2:]] = argv[i + 1]
            i += 2
        else:
            print(__doc__, file=sys.stderr)
            return 2
    if not opt["base"] or not opt["out"]:
        print("mk_controls: --base and --out are required", file=sys.stderr)
        return 2
    with open(opt["base"], encoding="utf-8") as f:
        src = f.read()
    want = [c.strip() for c in opt["controls"].split(",") if c.strip()]
    try:
        built = make(src, want)
    except AnchorError as e:
        print(f"mk_controls: {e}", file=sys.stderr)
        return 2
    os.makedirs(opt["out"], exist_ok=True)
    man = {"base": opt["base"], "base_sha256": hashlib.sha256(src.encode()).hexdigest(), "builder": "apex/APEX_TESTS/phase5/t5/mk_controls.py",
           "era": era(src), "variants": {}}
    for k, (text, ent) in built.items():
        path = os.path.join(opt["out"], k + ".pine")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        man["variants"][k] = dict(ent, file=path, sha256=hashlib.sha256(text.encode()).hexdigest())
    with open(os.path.join(opt["out"], "manifest.json"), "w") as f:
        json.dump(man, f, indent=1)
    print("ok", ", ".join(f"{k} ({e['id']}, +{e['lines_added']}/-{e['lines_removed']})" for k, (_, e) in built.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
