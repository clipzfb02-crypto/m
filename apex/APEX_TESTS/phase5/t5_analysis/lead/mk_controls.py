"""Builds the planted-control scratch copies of the R-67 control stage from base.pine (a copy of APEX_ULTIMATE.pine).
Superseded for the gate (S9 part B) by apex/APEX_TESTS/phase5/t5/mk_controls.py, which keeps this file's control
text byte for byte and adds the ruling checker's defects D1 and D2; this file stays as the lead's evidence.
Scratch only: the controls are never committed into the .pine (BUILD_PLAN S9; ARCH §20.2 R-67).

The lead's original three (PC-3, PC-HD8, PC-HD5; unchanged text) are extended, as the S9 FOLLOW-UP item 7 asks
(STEP_LOG "FOLLOW-UP for the S9 fixer", corrected by the "S9 T5 ruling check"), with PC-1, PC-5 and PC-HD7, the
unmodified copy and PC-HD7's twin, and a manifest for t5/t5_eval.py milestone:
  PC-1    registry re-entry on bar_index % 7 (instead of tau % 5)
  PC-3    a phantom BSL / SSL at the first engine bar with ATR14, through f_insertLiq (SRC_SWING)
  PC-5    registry re-entry on bar_index % 5
  PC-HD5  ta.cum(ta.tr(true)) / (bar_index + 1) as FVG_MIN's unit
  PC-HD7  oldest-first eviction at the pool cap, NQ 1h only; the cap is lowered to 16 in the control and in its twin
          alike (unmodc16; at 40 it is not exercised: the pool first fills at bar 3,893)
  PC-HD8  point levels confirmed on bars < 50 skip the sweep transition
Every other control runs on NQ 1h and ES 5m against the unmodified copy (unmod).

  python -I mk_controls.py                         # the lead's use: base.pine -> pc3/hd8/hd5.pine (+ the rest) in .
  python -I mk_controls.py --base apex/APEX_ULTIMATE.pine --out DIR [--controls PC-1,PC-3,...]
                                                   # step_gate.sh: DIR/<variant>.pine and DIR/manifest.json
Each anchor must occur exactly once in the base, or the build stops (the control would not be the one planted)."""
import hashlib
import json
import os
import sys


def rep(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)


def build(src):
    out = {"unmod": src}
    # PC-3: persistent first-bar phantom BSL/SSL through the M04 insert API
    pc3 = rep(src, "int  tcB     = nz(time_close, time + tfMs)\n",
              "int  tcB     = nz(time_close, time + tfMs)\nvar bool pc3Done = false  // PLANTED PC-3 (scratch only)\n")
    pc3 = rep(pc3, "        if onSw\n            f_insSwing(s03.evL5, KD_SSL, onEq)\n",
              "        if onSw\n            f_insSwing(s03.evL5, KD_SSL, onEq)\n"
              "    if not pc3Done and not na(atr14)  // PLANTED PC-3 (scratch only)\n"
              "        pc3Done := true\n"
              "        f_insertLiq(KD_BSL, SRC_SWING, timeframe.in_seconds(), high, time, tcB, bar_index, bar_index, time, time, time + tfMs, false, 0, na, false, -1)\n"
              "        f_insertLiq(KD_SSL, SRC_SWING, timeframe.in_seconds(), low, time, tcB, bar_index, bar_index, time, time, time + tfMs, false, 0, na, false, -1)\n")
    out["pc3"] = pc3
    # HD8: sticky point levels confirmed on bars < 50 skip the sweep transition
    out["hd8"] = rep(src, "    if this.tradedBy(hi, lo)\n        if this.isZone()\n",
                     "    if this.tradedBy(hi, lo) and (this.isZone() or this.confBar >= 50)  // PLANTED PC-HD8 (scratch only)\n        if this.isZone()\n")
    # HD5: FVG_MIN unit = mean true range since the first bar
    out["hd5"] = rep(src, "bool  bullFVG  = low > high[2] and low - high[2] >= FVG_MIN * atr14\nbool  bearFVG  = high < low[2] and low[2] - high >= FVG_MIN * atr14\n",
                     "float pcU      = ta.cum(ta.tr(true)) / (bar_index + 1)  // PLANTED PC-HD5 (scratch only)\n"
                     "bool  bullFVG  = low > high[2] and low - high[2] >= FVG_MIN * pcU\nbool  bearFVG  = high < low[2] and low[2] - high >= FVG_MIN * pcU\n")
    # PC-1 / PC-5: registry re-entry keyed on the chart's bar_index (the v2 scheme) instead of the engine's tau
    reg = "    if lqReg.size() > 0 and (f_tau() % REENTRY_TAU == 0 or regNew)\n"
    out["pc1"] = rep(src, reg, "    if lqReg.size() > 0 and (bar_index % 7 == 0 or regNew)  // PLANTED PC-1 (scratch only)\n")
    out["pc5"] = rep(src, reg, "    if lqReg.size() > 0 and (bar_index % 5 == 0 or regNew)  // PLANTED PC-5 (scratch only)\n")
    # PC-HD7 and its twin: the pool cap lowered to 16 in both; the control evicts oldest first (f_farthest serves the
    # trim and the room rule)
    cap = "const int   POOL_CAP    = 40          // lqPool, live candidates (DOL §3.4; v2 poolMax)\n"
    c16 = rep(src, cap, "const int   POOL_CAP    = 16          // lqPool, live candidates (DOL §3.4; v2 poolMax)  // PLANTED cap 16 for PC-HD7 and its twin alike (scratch only)\n")
    out["unmodc16"] = c16
    out["hd7c16"] = rep(c16, "            if l.id != keepId and (wI < 0 or d > wD or (d == wD and l.keyAbove(lqPool.get(wI))))\n",
                        "            if l.id != keepId and wI < 0  // PLANTED PC-HD7 (scratch only; oldest first)\n")
    return out


BOTH = ["NQ60", "ES5"]
MANIFEST = {
    "unmod": {"role": "unmodified", "id": "UNMOD", "datasets": BOTH},
    "pc1": {"role": "control", "id": "PC-1", "twin": "unmod", "datasets": BOTH},
    "pc3": {"role": "control", "id": "PC-3", "twin": "unmod", "datasets": BOTH},
    "pc5": {"role": "control", "id": "PC-5", "twin": "unmod", "datasets": BOTH},
    "hd5": {"role": "control", "id": "PC-HD5", "twin": "unmod", "datasets": BOTH},
    "hd8": {"role": "control", "id": "PC-HD8", "twin": "unmod", "datasets": BOTH},
    "unmodc16": {"role": "twin", "id": "UNMOD-C16", "datasets": ["NQ60"]},
    "hd7c16": {"role": "control", "id": "PC-HD7", "twin": "unmodc16", "datasets": ["NQ60"]},
}


def main(argv):
    opt = {"base": "base.pine", "out": ".", "controls": ""}
    i = 0
    while i < len(argv):
        if argv[i] in ("--base", "--out", "--controls") and i + 1 < len(argv):
            opt[argv[i][2:]] = argv[i + 1]
            i += 2
        else:
            print(__doc__, file=sys.stderr)
            return 2
    with open(opt["base"]) as f:
        src = f.read()
    files = build(src)
    want = [c.strip() for c in opt["controls"].split(",") if c.strip()]
    ids = {v["id"]: k for k, v in MANIFEST.items() if v["role"] == "control"}
    unknown = [c for c in want if c not in ids]
    if unknown:
        print(f"mk_controls: unknown control id(s) {unknown}; known {sorted(ids)}", file=sys.stderr)
        return 2
    keep = set(MANIFEST) if not want else {"unmod"} | {ids[c] for c in want} | {MANIFEST[ids[c]].get("twin", "unmod") for c in want}
    os.makedirs(opt["out"], exist_ok=True)
    man = {"base": opt["base"], "base_sha256": hashlib.sha256(src.encode()).hexdigest(), "variants": {}}
    for k in sorted(keep):
        path = os.path.join(opt["out"], k + ".pine")
        with open(path, "w") as f:
            f.write(files[k])
        man["variants"][k] = dict(MANIFEST[k], file=path, sha256=hashlib.sha256(files[k].encode()).hexdigest())
    with open(os.path.join(opt["out"], "manifest.json"), "w") as f:
        json.dump(man, f, indent=1)
    print("ok", sorted(keep))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
