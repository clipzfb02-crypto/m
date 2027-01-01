# Hunt: does any simple rule make money, starting from "price goes through the box, closes back, runs to the target"?
Python: `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/hunt/ve/bin/python` (numba, pandas, scipy, sklearn, lightgbm). Run from this folder or add it to sys.path. Engine: `lab.py` (read its docstrings; do not edit it). Put your files in `work/<family>/` only.

**Data:** NAS (Nasdaq 100 CFD), SPX (S&P 500 CFD), DAX, XAU (gold), BTC, Nov 2010 to Dec 2017 (BTC from 2013), no volume. Daily VIX via `lab.vix()` (use only earlier days). New York clock; US cash session 570 to 960 minutes, futures-like day 18:00 to 17:00. The main market is NAS on 5 minute bars; others are for a second opinion. Later years exist and are kept away on purpose: they are the exam. Do not look for them, do not open any other price file on this machine, no web.

**Work:** `b=lab.bars("NAS",5)`, build orders, `T=lab.run(b,sig)`, `lab.score(T,name,family)`. Every score call is logged as a trial and makes the exam stricter for everybody, so think first, test a few meaningful versions (about 30 to 80), no blind grids of hundreds. For quick looks that are not rule tests (counts, event studies) use pandas directly. The box of our indicator: zones at yesterday's 16:00 close and that close +/- one expected daily move (close*VIX/100/sqrt(252), for NAS times about 1.2), half height 3.5% of the last 90 bars' high-low range.

**What counts:** `aR` = average result per trade in units of risk, after costs and without the market's own drift; `t` = its strength, by day. Good sign: same idea works for neighbours (nearby settings), in most years, both directions, and on SPX too. Bad sign: one magic setting, 5 trades carry everything (top5 near or over 1), tiny stops, hundreds of tries.

**Gate to enter the exam (fixed 1 January 2027, before any result):** on 2011-2017 NAS: n >= 250 trades, aR > 0 and R > 0, t >= 2.5, at least 5 of 7 years with R > 0, top5 <= 0.6, better than every `lab.placebo` repeat (10), `lab.lookahead` = 0, neighbours (at least 4) all with aR > 0. A swing rule that holds for days: n >= 120, rest the same.
**Exam 1 (2018-2022, NAS):** R > 0, aR > 0, t >= 1.65. **Exam 2 (2023 to Nov 2026, NAS), opened once for all rules together at the end:** R > 0 and one-sided p of aR below 0.05 after Holm over all rules in it. Passing both = worth a demo test; it is still not a proof.

**Hand in** at most 3 rules, `work/<family>/rule_<name>.py`:
```python
MKT="NAS"; KW={}                      # KW: extra arguments for lab.run
def signals(mkt,cut,**p): ...         # -> (b,sig); b=lab.bars(mkt,tf,cut); works on any market and any data, no dates written in
NEIGHBOURS=[dict(depth=2),...]        # at least 4 nearby settings, passed as p
```
No rule through the gate is a good and honest answer: then hand in nothing and say what came closest. One process at a time, `nice`, each run under a minute, under 2.5 GB memory.
