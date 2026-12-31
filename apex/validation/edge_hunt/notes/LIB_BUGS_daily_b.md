# Library points found by coder b (daily rules)

Nothing was changed in the library.

1. `lookahead_check`, mode cut, test 9: reports false failures. The signal of test 9 falls at the close of day t, the fill at the open of t+1. With the data cut at t the trade has no fill price yet, so it cannot be in the list, while the full run holds a trade with signal_time = t 16:00. 14 of 50 cuts fail for this reason ("trades: 241 against 240 rows"). It will hit any rule that signals at one daily close and fills at the next open.
2. `lookahead_check`, mode scramble, test 9: a daily row counts as unknown until 16:00 of its day, the open included. A moment between 09:30 and 16:00 of a trade day therefore changes `entry_px`, although the open was known. 2 of 50 moments fail for this reason ("entries.entry_px differs").

I left signal_time at the true moment (previous close) and did not hide the failures. `rules_b/check_t09_b.py` makes the same comparison without the two effects (trades by entry day; entry price compared from 16:00 on): result in the coder's report. The coordinator should decide whether the library check is changed.
