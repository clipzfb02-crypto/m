# Profit hunt: result (2027-01-01)

**Nothing passed. 0 of 14 rules are proven profitable. The plain box bounce has no edge either.**

The user asked to backtest the "price goes under the box, comes back above and runs to the target" idea and to search for new profitable ways.

## How it was done
- Eight separate searches on 2011-2017 only (about 900 logged trials, `results/trials_2011_2017.csv`). Gate, exams and costs were fixed and pushed first: `RULES_FIXED_FIRST.md`, `frozen.txt`.
- Exam 1: 2018-2022. Exam 2: 2023 to November 2026, opened once, all nine rules together, Holm correction. Rules frozen first (`rules.sha256`), reading plan written first (`EXAM2_PLAN.md`).
- Nasdaq 100 CFD, 1 minute fills, stop first when stop and target are in the same minute, 1 bp cost per round trip. No price data is stored here.
- Between the exams four independent checkers rebuilt the rules from words and attacked them: no future leak, no fatal error. Some of the rules' descriptions were less exact than their code; the code was not changed.

## All 14 rules (average result per trade in units of risk, t of the result without market drift)
| Rule | 2011-2017 (searched) | 2018-2022 (exam 1) | 2023-2026 (exam 2) | Verdict |
|---|---|---|---|---|
| stretch: every half hour, more than 1 expected move from yesterday's close, go with it | +0.175 (t 3.6) | +0.223 (t 5.2) | +0.097 (t 1.9), p 0.03, Holm 0.27 | FAIL |
| outerline: dip under the outer line that closes back, go with the day | +0.162 (2.7) | +0.191 (3.2) | +0.077 (1.0) | FAIL |
| linmodel: small learned score | +0.141 (4.4, fitted here) | +0.121 (4.0) | +0.024 (0.6) | FAIL |
| outerbox_go: first close near the outer box, go with it | +0.294 (3.9) | +0.244 (3.3) | +0.016 (0.2) | FAIL |
| gapconf: gap confirmed by the first half hour | +0.259 (2.6) | +0.357 (3.4) | +0.085 (0.7) | FAIL |
| gaplong: gap up that holds, buy | +0.240 (2.8) | +0.213 (2.4) | +0.042 (0.1) | FAIL |
| volnoon: noon trend in a lively market | +0.215 (2.6) | +0.300 (3.5) | +0.047 (0.5) | FAIL |
| boxhold: 30 minutes beyond the outer line, go with it | +0.160 (3.2) | +0.149 (2.9) | +0.058 (0.9) | FAIL |
| tenoclock: 10:00, far from yesterday's close, go with it | +0.188 (2.8) | +0.163 (2.4) | +0.037 (0.5) | FAIL |
| overnight_sweep: fade a failed overnight break | +0.207 (3.5) | +0.030 (0.5) | not taken | FAIL exam 1 |
| premarket_fade: fade a fast move before the open | +0.126 (3.1) | +0.014 (0.3) | not taken | FAIL exam 1 |
| preopen_fade_dax: the same with a DAX check | +0.129 (3.2) | 0.000 (0.0, DAX data ends mid-2020) | not taken | FAIL exam 1 |
| nas_alone_vix: Nasdaq alone at a new extreme | +0.155 (3.0) | -0.003 (-0.1) | not taken | FAIL exam 1 |
| bounce1h: bounce below the 50-day average | +0.416 (3.1) | -0.005 (-0.5) | not taken | FAIL exam 1 |

## What it means
- The user's idea (spike through the middle or outer box, close back, run to the target): about zero or slightly negative on 2011-2017 in several separate searches, no better than random levels.
- The opposite was seen in all three periods: a day already about one expected move from yesterday's close tends to keep going. It became much weaker after 2022. All nine rules stayed above zero in 2023-2026, but they are about 3 to 4 separate bets, mostly this one, and none can be told apart from luck by the rule fixed beforehand.
- Closest: stretch. 2023-2026: 609 trades, 42.5% wins, average win 1.51 against average loss 0.95, all four years above zero, +59 units of risk in total, but a worst fall of 29 units on the way. Entry 1 to 5 minutes late gives +0.10 to +0.11 (information only). A p of 0.03 as the best of nine is what luck often gives.
- All price history up to November 2026 is now used up for this idea. Changing the rules and testing on it again proves nothing. Only new days can: a demo test going forward, with the rule exactly as frozen.

## Picture
`results/backtest.png` (made with `box_line.py` and `pic.py`): the stretch rule and the user's box idea, 2011 to November 2026. The box line was run once for the picture, after the exams, with the settings of `dev-notes/tidemark/boxsize.py` (box 1x, zones at yesterday's close and one expected move either side, stop behind the spike, target 0.30 of a daily move past the middle): 4,841 trades, 59% wins, -0.025 of risk per trade (2011-2017 -0.025, 2018-2022 -0.012, 2023-2026 -0.043).
