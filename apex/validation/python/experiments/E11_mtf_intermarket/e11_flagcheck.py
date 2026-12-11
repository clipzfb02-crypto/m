"""E11 completion-flag check (report section 4). The prefix test proves CONF is causal, not that the clock rule for
'this chart bar completes the HTF bin' ever fires. If it never fired, CONF would silently be the one-bar-late [1] read.

Per HTF bin: how often the flag fires (must be <= 1), whether it fires on the bin's final chart bar, and the share of
bins where it fires; per chart bar: the share where the CONF structure state equals the LEAK state, and the same for
candle direction. Writes out/flagcheck.json."""
import json

import numpy as np

import e11lib as E

CASES = [("ES", "1h", None, [("D", "1D"), ("4H", "4h")]),
         ("NQL", "1h", None, [("D", "1D"), ("4H", "4h")]),
         ("BTC", "1h", "2019-01-01", [("D", "1D"), ("4H", "4h")]),
         ("CL", "1h", None, [("D", "1D"), ("4H", "4h")]),
         ("ES", "5m", None, [("1H", "1h"), ("15m", "15m")]),
         ("NQL", "5m", None, [("1H", "1h"), ("15m", "15m")]),
         ("BTC", "5m", "2023-01-01", [("1H", "1h"), ("15m", "15m")])]

if __name__ == "__main__":
    res = []
    for rid, tf, st, rows in CASES:
        df = E.load(rid, tf, start=st)
        sess = E.session_of(rid)
        for name, htf in rows:
            r = E.htf_reads(df, htf, sess, 3, 3, tf)
            k, fl = r["k"], r["is_last"]
            nk = int(k[-1] + 1)
            fires = np.bincount(k, weights=fl.astype(float), minlength=nk)
            last_idx = np.r_[np.flatnonzero(np.diff(k)), len(k) - 1]      # final chart bar of each bin
            on_last = fl[last_idx]
            fired_idx = np.flatnonzero(fl)
            not_on_last = int(np.sum(~np.isin(fired_idx, last_idx)))
            row = dict(rid=rid, chart_tf=tf, row=name, htf=htf, n_bins=nk, n_chart=int(len(k)),
                       share_bins_fired=float(np.mean(fires >= 1)), max_fires_per_bin=int(fires.max()),
                       fires_not_on_final_bar=not_on_last, share_final_bar_flagged=float(on_last.mean()),
                       share_struct_conf_eq_leak=float(np.mean(r["conf"] == r["leak"])),
                       share_candle_conf_eq_leak=float(np.mean(r["dconf"] == r["dleak"])))
            res.append(row)
            print(json.dumps(row), flush=True)
    json.dump(res, open(f"{E.OUT}/flagcheck.json", "w"), indent=1)
    print("done")
