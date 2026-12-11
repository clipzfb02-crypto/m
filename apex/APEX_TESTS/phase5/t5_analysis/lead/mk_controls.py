"""Builds the planted-control scratch copies PC-3, PC-HD8 and PC-HD5 from base.pine (a copy of APEX_ULTIMATE.pine).
Scratch only: the controls are never committed into the .pine (BUILD_PLAN S9; ARCH §20.2 R-67)."""
src = open("base.pine").read()
def rep(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)
# PC-3: persistent first-bar phantom BSL/SSL through the M04 insert API
pc3 = rep(src, "int  tcB     = nz(time_close, time + tfMs)\n",
          "int  tcB     = nz(time_close, time + tfMs)\nvar bool pc3Done = false  // PLANTED PC-3 (scratch only)\n")
pc3 = rep(pc3, "        if onSw\n            f_insSwing(s03.evL5, KD_SSL, onEq)\n",
          "        if onSw\n            f_insSwing(s03.evL5, KD_SSL, onEq)\n"
          "    if not pc3Done and not na(atr14)  // PLANTED PC-3 (scratch only)\n"
          "        pc3Done := true\n"
          "        f_insertLiq(KD_BSL, SRC_SWING, timeframe.in_seconds(), high, time, tcB, bar_index, bar_index, time, time, time + tfMs, false, 0, na, false, -1)\n"
          "        f_insertLiq(KD_SSL, SRC_SWING, timeframe.in_seconds(), low, time, tcB, bar_index, bar_index, time, time, time + tfMs, false, 0, na, false, -1)\n")
open("pc3.pine", "w").write(pc3)
# HD8: sticky point levels confirmed on bars < 50 skip the sweep transition
hd8 = rep(src, "    if this.tradedBy(hi, lo)\n        if this.isZone()\n",
          "    if this.tradedBy(hi, lo) and (this.isZone() or this.confBar >= 50)  // PLANTED PC-HD8 (scratch only)\n        if this.isZone()\n")
open("hd8.pine", "w").write(hd8)
# HD5: FVG_MIN unit = mean true range since the first bar
hd5 = rep(src, "bool  bullFVG  = low > high[2] and low - high[2] >= FVG_MIN * atr14\nbool  bearFVG  = high < low[2] and low[2] - high >= FVG_MIN * atr14\n",
          "float pcU      = ta.cum(ta.tr(true)) / (bar_index + 1)  // PLANTED PC-HD5 (scratch only)\n"
          "bool  bullFVG  = low > high[2] and low - high[2] >= FVG_MIN * pcU\nbool  bearFVG  = high < low[2] and low[2] - high >= FVG_MIN * pcU\n")
open("hd5.pine", "w").write(hd5)
