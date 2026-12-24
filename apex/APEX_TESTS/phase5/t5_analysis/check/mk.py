"""T5 ruling checker (scratch only). Builds, from orig.pine (= APEX_ULTIMATE.pine sha256 302e40e4...):
  hook.pine  : orig + transient record hooks (arrays, no plots) as the FOLLOW-UP item 3 describes
  <ctl>.pine : hook.pine + one planted defect (controls PC-1, PC-3, PC-5, PC-HD5, PC-HD7, PC-HD8; checker defects D1, D2)
  probe.pine : the appended probe (plots)
Never written into the repository."""
import re
src = open("orig.pine").read()


def rep(s, old, new, cnt=1):
    assert s.count(old) == cnt, (s.count(old), old[:80])
    return s.replace(old, new)


HOOK = "  // T5 probe hook (transient; removed at S20 after its milestone)"
h = src
# globals (after challId, before every function that uses them)
h = rep(h, "var int   challId     = -1\n",
        "var int   challId     = -1\n"
        "var array<float> t5R = array.new<float>()" + HOOK + "\n"
        "var bool t5RegRan  = false" + HOOK + "\n"
        "var bool t5ParkRan = false" + HOOK + "\n"
        "f_t5hid(int kind, int keyTk, int formT) =>" + HOOK + "\n"
        "    (keyTk * 16.0 + kind) * 40000000.0 + math.floor(formT / 60000.0)\n"
        "f_t5rec(float rule, float hid, float raw, float unit, float px) =>" + HOOK + "\n"
        "    t5R.push(rule)\n    t5R.push(hid)\n    t5R.push(raw)\n    t5R.push(unit)\n    t5R.push(px)\n    true\n")
# clear at E0 (every confirmed bar, before the engine)
h = rep(h, "if barstate.isconfirmed and dataOK\n    // ── E0 · M01 data integrity",
        "if barstate.isconfirmed" + HOOK + "\n    t5R.clear()\n    t5RegRan  := false\n    t5ParkRan := false\n"
        "if barstate.isconfirmed and dataOK\n    // ── E0 · M01 data integrity")
# registry re-entry creations
h = rep(h, "            if f_insertLiq(e.kind, e.src, e.tfSec, e.price, e.formT, e.confT, e.confBar, e.anchorBar, na, e.wT0, e.wT1, false, e.rcx, e.keyTk, true, keepId) == 1\n                n += 1\n",
        "            if f_insertLiq(e.kind, e.src, e.tfSec, e.price, e.formT, e.confT, e.confBar, e.anchorBar, na, e.wT0, e.wT1, false, e.rcx, e.keyTk, true, keepId) == 1\n                n += 1\n"
        "                f_t5rec(2.0, f_t5hid(e.kind, e.keyTk, e.formT), math.abs(e.price - close), atrE, e.price)" + HOOK + "\n")
# park re-entry
h = rep(h, "            z.rc    := f_setBit(z.rc, RC_REENTRY)\n            lqPool.push(z)\n",
        "            z.rc    := f_setBit(z.rc, RC_REENTRY)\n            lqPool.push(z)\n"
        "            f_t5rec(3.0, f_t5hid(z.kind, z.keyTk, z.formT), d, atrE, z.price)" + HOOK + "\n")
# ran flags at the call sites
h = rep(h, "    if lqReg.size() > 0 and (f_tau() % REENTRY_TAU == 0 or regNew)\n        f_reenterReg(activeId)\n",
        "    if lqReg.size() > 0 and (f_tau() % REENTRY_TAU == 0 or regNew)\n        t5RegRan := true" + HOOK + "\n        f_reenterReg(activeId)\n")
h = rep(h, "    if imPark.size() > 0\n        f_reenterPark(activeId)\n",
        "    if imPark.size() > 0\n        t5ParkRan := true" + HOOK + "\n        f_reenterPark(activeId)\n")
# ejection, E6 step 9
h = rep(h, "            if math.abs(lv.price - close) / atrE > EJECT_ATRE\n                if lv.id == activeId\n",
        "            if math.abs(lv.price - close) / atrE > EJECT_ATRE\n"
        "                f_t5rec(1.0, f_t5hid(lv.kind, lv.keyTk, lv.formT), math.abs(lv.price - close), atrE, lv.price)" + HOOK + "\n"
        "                if lv.id == activeId\n")
open("hook.pine", "w").write(h)

P = "  // PLANTED (scratch only)"
ctl = {}
REG = "    if lqReg.size() > 0 and (f_tau() % REENTRY_TAU == 0 or regNew)\n"
ctl["pc1"] = rep(h, REG, "    if lqReg.size() > 0 and (bar_index % 7 == 0 or regNew)" + P + " PC-1\n")
ctl["pc5"] = rep(h, REG, "    if lqReg.size() > 0 and (bar_index % 5 == 0 or regNew)" + P + " PC-5\n")
# PC-3 (lead mk_controls.py): persistent first-bar phantom BSL/SSL through the M04 insert API
pc3 = rep(h, "int  tcB     = nz(time_close, time + tfMs)\n",
          "int  tcB     = nz(time_close, time + tfMs)\nvar bool pc3Done = false" + P + " PC-3\n")
ctl["pc3"] = rep(pc3, "        if onSw\n            f_insSwing(s03.evL5, KD_SSL, onEq)\n",
                 "        if onSw\n            f_insSwing(s03.evL5, KD_SSL, onEq)\n"
                 "    if not pc3Done and not na(atr14)" + P + " PC-3\n"
                 "        pc3Done := true\n"
                 "        f_insertLiq(KD_BSL, SRC_SWING, timeframe.in_seconds(), high, time, tcB, bar_index, bar_index, time, time, time + tfMs, false, 0, na, false, -1)\n"
                 "        f_insertLiq(KD_SSL, SRC_SWING, timeframe.in_seconds(), low, time, tcB, bar_index, bar_index, time, time, time + tfMs, false, 0, na, false, -1)\n")
ctl["hd8"] = rep(h, "    if this.tradedBy(hi, lo)\n        if this.isZone()\n",
                 "    if this.tradedBy(hi, lo) and (this.isZone() or this.confBar >= 50)" + P + " PC-HD8\n        if this.isZone()\n")
ctl["hd5"] = rep(h, "bool  bullFVG  = low > high[2] and low - high[2] >= FVG_MIN * atr14\nbool  bearFVG  = high < low[2] and low[2] - high >= FVG_MIN * atr14\n",
                 "float pcU      = ta.cum(ta.tr(true)) / (bar_index + 1)" + P + " PC-HD5\n"
                 "bool  bullFVG  = low > high[2] and low - high[2] >= FVG_MIN * pcU\nbool  bearFVG  = high < low[2] and low[2] - high >= FVG_MIN * pcU\n")
# PC-HD7: oldest-first eviction at the pool cap (f_farthest serves the trim and the room rule)
ctl["hd7"] = rep(h, "            if l.id != keepId and (wI < 0 or d > wD or (d == wD and l.keyAbove(lqPool.get(wI))))\n",
                 "            if l.id != keepId and wI < 0" + P + " PC-HD7 (oldest first)\n")
# D1 (checker): eligibility keyed on a var set on the chart's first bar (a leaked firstBarTime)
d1 = rep(h, "var int   challId     = -1\n", "var int   challId     = -1\nvar int   t5First     = time" + P + " D1\n")
ctl["d1"] = rep(d1, "            if lv.isLiveTgt() and lv.dAtr >= BAND_LO and lv.dAtr <= BAND_HI and lv.dAtr < bD\n                bD := lv.dAtr\n",
                "            if lv.isLiveTgt() and lv.dAtr >= BAND_LO and lv.dAtr <= BAND_HI and lv.dAtr < bD and lv.formT >= t5First" + P + " D1\n                bD := lv.dAtr\n")
# D2 (checker): the challenger counts only on even bar_index (parity)
ctl["d2"] = rep(h, "    challN  := leads and bId == challId ? challN + 1 : leads ? 1 : 0\n",
                "    challN  := leads and bId == challId ? (bar_index % 2 == 0 ? challN + 1 : challN) : leads ? 1 : 0" + P + " D2\n")
for k, v in ctl.items():
    open(k + ".pine", "w").write(v)

# ---- probe (appended at test time) ----
K, M = 24, 6
L = ["// T5 ruling checker probe (scratch only; appended at test time)",
     "f_t5sp(Liq l) =>",
     "    (f_t5hid(l.kind, l.keyTk, l.formT) % 999983.0) * 1000003.0 + ((l.st * 2000003.0 + math.round(l.price / syminfo.mintick)) % 1000003.0)",
     "Liq t5T = activeLv",
     "Liq t5N = na",
     "Liq t5C = na",
     "float t5nd = 1e100",
     "array<float> t5NS = array.new<float>()",
     "for l in lqPool",
     "    if l.isLiveTgt() and l.dAtr >= BAND_LO and l.dAtr <= BAND_HI and l.dAtr < t5nd",
     "        t5nd := l.dAtr",
     "        t5N  := l",
     "    if challId >= 0 and l.id == challId",
     "        t5C := l",
     "    if l.isLiveTgt() and l.dAtr <= RETAIN_HI",
     "        t5NS.push(f_t5sp(l))"]
for tag, v in (("T", "t5T"), ("N", "t5N"), ("C", "t5C")):
    for fld, ex in (("hid", f"f_t5hid({v}.kind, {v}.keyTk, {v}.formT)"), ("hsp", f"f_t5sp({v})"), ("kind", f"{v}.kind"),
                    ("src", f"{v}.src"), ("formT", f"{v}.formT"), ("wT0", f"{v}.wT0"), ("price", f"{v}.price"),
                    ("ce", f"({v}.oTop + {v}.oBot) / 2.0"), ("confT", f"{v}.confT"), ("st", f"{v}.st")):
        L.append(f'plot(na({v}) ? na : {ex}, "t5 {tag} {fld}", display = display.data_window)')
for i in range(K):
    L.append(f'plot(t5NS.size() > {i} ? t5NS.get({i}) : na, "t5 ns{i}", display = display.data_window)')
L.append('plot(t5NS.size(), "t5 nsN", display = display.data_window)')
for i in range(M):
    for f, nm in enumerate(("rule", "hid", "raw", "unit", "px")):
        L.append(f'plot(t5R.size() > {5 * i + f} ? t5R.get({5 * i + f}) : na, "t5 r{i} {nm}", display = display.data_window)')
L.append('plot(t5R.size() / 5, "t5 rN", display = display.data_window)')
L.append('plot(t5RegRan ? 1 : 0, "t5 regRan", display = display.data_window)')
L.append('plot(t5ParkRan ? 1 : 0, "t5 parkRan", display = display.data_window)')
L.append('plot(atr14, "t5 atr14", display = display.data_window)')
L.append('plot(atr200, "t5 atr200", display = display.data_window)')
L.append('plot(atrE, "t5 atrE", display = display.data_window)')
L.append('plot(lqPool.size(), "t5 nPool", display = display.data_window)')
open("probe.pine", "w").write("\n".join(L) + "\n")
print("ok", list(ctl))
