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
  UNMOD      unmod     -          NQ60, ES5   the unmodified copy (byte-identical to the base)
  UNMOD-C16  unmodc16  -          NQ60        PC-HD7's twin: the unmodified copy with POOL_CAP 16

PC-1, PC-3, PC-5, PC-HD5, PC-HD7 and PC-HD8 are the lead's and part A's text from
apex/APEX_TESTS/phase5/t5_analysis/lead/mk_controls.py, unchanged (same bytes, so the same run keys); D1 and D2 are
the ruling checker's defects (t5_analysis/check/mk.py, d1.diff, d2.diff), rebuilt on the hooked engine.

Engine eras. The base is read as the S10 engine (M17's per-side selection, ARCH §8.3, E-7) when it defines
f_selSide(, else as the S9 engine. S10 changed four anchors, so the same defects are planted on the S10 text:
  PC-3    f_insertLiq takes both protected ids (keepA, keepB; E-7): the phantom inserts pass -1, -1;
  PC-HD7  f_farthest skips both protected ids: the planted line keeps both and evicts oldest first;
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
    if s10:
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


BOTH = ["NQ60", "ES5"]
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


def line_delta(a, b):
    add = rem = 0
    for ln in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm="", n=0):
        if ln.startswith("+") and not ln.startswith("+++"):
            add += 1
        elif ln.startswith("-") and not ln.startswith("---"):
            rem += 1
    return add, rem


def make(src, controls):
    """The variants to write for the named control ids (all when empty): {variant: (text, manifest entry)}."""
    ids = {v["id"]: k for k, v in MANIFEST.items() if v["role"] == "control"}
    unknown = [c for c in controls if c not in ids]
    if unknown:
        raise AnchorError(f"unknown control id(s) {unknown}; known {sorted(ids)}")
    files = build(src)
    keep = set(MANIFEST) if not controls else {"unmod"} | {ids[c] for c in controls} | {MANIFEST[ids[c]]["twin"] for c in controls}
    out = {}
    for k in sorted(keep):
        ent = dict(MANIFEST[k])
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
