# Task: find an honest edge for trading a "Draw on Liquidity" target on NQ futures, 5-minute bars, reward/risk at least 3
Plain use loses: entering when a new target appears with the stop at a third of the distance wins 23% (needs about 25% plus costs), -0.158R per trade; its flip loses the same. Any edge must come from WHEN to enter, WHICH targets, WHERE the stop goes.
## Files
`z.py` = the frozen scorer (read it, never edit). `train.pkl` = 140,744 bars, Jan 2023 to Dec 2024. Run python as `/home/user/m/.apexvenv/bin/python` from this folder with `import z; df = z.load()`. No numba, sklearn may be missing (check).
Only use this folder. Do NOT open, look for or use any other market data, the repository, or anything from 2025 on: a locked final test exists and using it ruins the work. 4 CPU cores are shared by 13 helpers: vectorise, keep each run well under a minute, one process at a time.
## Columns (all known at the bar's close)
time ny(NY time of the bar's OPEN) min(minute of NY day) dow, open high low close, atr14; `dol` target price, `dolside` +1 above / -1 below / 0 none, `dol_new` first bar of this target, `dol_age` bars since; dolTop dolBot zone; dolTKind 0 high-liquidity(BSL) 1 low-liquidity(SSL) 2 bull FVG 3 bear FVG 4 bull OB 5 bear OB 8 range high 9 range low 10 level;
dolTSrc 0 swing 1 STF 2 HTF 3 Asia 4 London 5 NY AM 6 prior day 7 prior week 8 prior month 9 NY PM 11 opening range 12 range 13 imbalance 14 internal swing; dolTPPrior the indicator's reach probability, dsShown its score, dolTFormT formation time ms, dolTSt lifecycle state;
tgtUp tgtDn nearest candidates above/below, pPriorUp/Dn their probabilities; sStr structure side, trState trend state, protH/protL protected swing, leadSide, volPct volatility percentile, terc volatility tercile, shockAge, sessIn session bits (1 Asia 2 London 4 NY AM 8 NY PM), q10H q50H q90H forecast band (points or ATR, check), emH expected move.
The scorer's `pts` and `R` are after a 1-point cost; stops under 4 points are refused.
## Deliver
At most 2 rules, each `rules/<your key>_<1|2>.py` defining `rule(df) -> (side, stop, tgt)` (arrays; self-contained, numpy/pandas only, constants written in, nothing fitted at run time on data after the bar) and `OPTS = {}` (only `flat`, e.g. 955, may be set). `tgt` must be the DOL price or nearer to it than the DOL (never beyond), unless your brief says otherwise. Rolling windows must have a fixed length up to 5000 bars (EMAs: span up to 1500); calendar grouping by NY day or week is fine if it uses only past bars.
Check with `z.causal(df, rule)` and `z.test(df, rule, **OPTS)`.
## Pass rules, fixed in advance (applied by the lead, not you)
Train: n >= 150, avgR 95% range above 0, avgR > 0 in all four half-years, better than its flip, causal() true. Those that pass get ONE run on the locked data.
So prefer few, simple, explainable conditions with a plateau (neighbouring settings also work) over the best number. Overfitted rules fail the locked test and are worthless. Finding nothing is a fully valid answer: say so and deliver no rule. Report honestly how many variants you tried.
