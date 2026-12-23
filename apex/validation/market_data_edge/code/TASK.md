# Task: does order flow, options or macro data make a "Draw on Liquidity" (DOL) target on NQ futures 5m better?
Without this data: entering when a target appears at reward/risk 3 loses about 0.16R a trade, and the target is touched before the mirror point no more often than a coin flip. An earlier search of 1,125 price-only ideas failed on fresh data, so price-only rules are not wanted: every rule must use at least one NEW column below, and must be compared with the same rule without it.
## Files
`z.py` = frozen scorer (read it, never edit). `train.pkl` = 222,539 bars, Jan 2023 to 15 Apr 2026. From this folder, with `/home/user/m/.apexvenv/bin/python`: `import z; df = z.load()`.
Use only this folder. Do NOT open or look for other market data, the repository, or anything after 15 Apr 2026: a locked test exists and using it ruins the work. 4 CPU cores are shared by 9 helpers: vectorise, one process at a time, each run under a minute.
## NEW columns (each attached only from the time it was public)
Order flow, estimated from 1-minute candles (volume signed by candle direction; against real buyer/seller data this kind of estimate has the right sign about 70% of the time): vol, delta, dratio (delta/volume of the bar), dr6 dr12 dr48 (over the last n bars), cvd_sess and dr_sess (since 18:00 NY), rvol (volume against the same time of day, last 20 days), vwap (volume weighted, since 18:00).
Options, daily: vix vxn vix9d vix3m vvix skew, vix_ts (VIX/VIX3M, above 1 = stress), vix_9d30, vxn_chg1 vxn_chg5 (%), *_pct (1-year percentile), gex (S&P dealer gamma, $bn; negative = moves get amplified), gex_pct, dix (dark-pool buying share), dix_pct.
Macro, daily: tnx (US 10-year yield), dxy (dollar), each with _chg1 _chg5 _chg20; events: ev_next / ev_next_min (kind FOMC, CPI, NFP and minutes until it; the schedule is known ahead), ev_last / ev_last_min.
## Price columns (known at the bar's close)
time ny(NY time of the bar's OPEN) min(minute of NY day) dow open high low close atr14; `dol` target price, `dolside` +1/-1/0, `dol_new` first bar of this target, dol_age, dolTop dolBot, dolTKind (0 buy-side 1 sell-side liquidity 2-5 gaps/blocks 8-9 range 10 level), dolTSrc (0 swing 2 HTF 3 Asia 4 London 5 NY AM 6 prior day 7 prior week 9 NY PM 13 imbalance), dolTPPrior reach probability, dsShown score, sStr structure side, trState trend, protH protL, leadSide, volPct, terc, sessIn, q10H q50H q90H, emH, tgtUp tgtDn pPriorUp pPriorDn.
## Deliver
(a) at most 2 trading rules `rules/<key>_<1|2>.py` with `rule(df) -> (side, stop, tgt)` and `OPTS = {}` (only `flat`, minute of day, may be set). `tgt` = the DOL price or nearer; reward/risk at least 3; the trade may go only toward the DOL.
(b) at most 1 accuracy filter `picks/<key>.py` with `keep(df) -> bool array`: the new targets worth showing. Check with `z.hit(df, keep(df))`.
Self-contained, numpy/pandas only, constants written in, nothing fitted at run time. Rolling windows fixed, up to 5000 bars. Check rules with `z.causal(df, rule)` and `z.test(df, rule, **OPTS)`.
## Pass rules, fixed in advance (applied by the lead)
Rules: n >= 200, 99% range of average R above 0, average R > 0 in each of 2023, 2024, 2025, better than the flip, causal. Filters: keeps at least 400 targets, 99% range of `edge` above 0, edge > 0 in each of 2023, 2024, 2025. Those that pass get ONE run on the locked fresh data.
Prefer few, simple, explainable conditions with a plateau. Overfitted rules fail the locked test. Finding nothing is a fully valid answer: say so and deliver nothing. Count every variant honestly.
