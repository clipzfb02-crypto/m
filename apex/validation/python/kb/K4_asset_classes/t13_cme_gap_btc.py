"""T13 'CME gap' on BTC spot: fill of the CME Friday close vs an equidistant mirror level (PREREG2 T13).

No look-ahead: P_F and P_R are known at the reopen; the outcome window starts at the reopen bar.
"""
import numpy as np
import pandas as pd

import k4lib as k

RNG = np.random.default_rng(7)
NB = 10_000
WIN_H = 120

d = k.load("BTC", "1m")
tm = d["time"].to_numpy()
op = d["open"].to_numpy()
hi = d["high"].to_numpy()
lo = d["low"].to_numpy()
cl = d["close"].to_numpy()

fridays = pd.date_range("2018-01-05", "2026-05-22", freq="W-FRI")
rows = []
for f in fridays:
    fc = pd.Timestamp(f.date()).tz_localize("America/Chicago") + pd.Timedelta(hours=16)
    ro = (pd.Timestamp(f.date()) + pd.Timedelta(days=2)).tz_localize("America/Chicago") + pd.Timedelta(hours=17)
    fc_ms = int(fc.tz_convert("UTC").value // 10**6)
    ro_ms = int(ro.tz_convert("UTC").value // 10**6)
    i_f = int(np.searchsorted(tm, fc_ms)) - 1          # last bar opening before the close time
    i_r = int(np.searchsorted(tm, ro_ms))              # first bar opening at/after the reopen time
    if i_f < 0 or i_r >= len(tm):
        continue
    if fc_ms - tm[i_f] > 10 * 60_000 or tm[i_r] - ro_ms > 10 * 60_000:
        rows.append(dict(friday=f, skip="missing bar"))
        continue
    pf, pr = cl[i_f], op[i_r]
    g = pr - pf
    if g == 0:
        rows.append(dict(friday=f, skip="g=0"))
        continue
    j = int(np.searchsorted(tm, ro_ms + WIN_H * 3_600_000))
    H = hi[i_r:j]
    L = lo[i_r:j]
    T = tm[i_r:j]
    mirror = pr + g  # same distance on the other side of P_R (g>0: P_F below, mirror above)
    if g > 0:
        fill_idx = np.flatnonzero(L <= pf)
        mir_idx = np.flatnonzero(H >= mirror)
    else:
        fill_idx = np.flatnonzero(H >= pf)
        mir_idx = np.flatnonzero(L <= mirror)
    rows.append(dict(friday=f, skip="", pf=pf, pr=pr, g=g, gpct=g / pf * 100,
                     fill=len(fill_idx) > 0, mirror=len(mir_idx) > 0,
                     h_fill=(T[fill_idx[0]] - ro_ms) / 3.6e6 if len(fill_idx) else np.nan,
                     h_mir=(T[mir_idx[0]] - ro_ms) / 3.6e6 if len(mir_idx) else np.nan))

r = pd.DataFrame(rows)
skipped = r[r["skip"] != ""]
r = r[r["skip"] == ""].copy()
r["fill"] = r["fill"].astype(float)
r["mirror"] = r["mirror"].astype(float)


def paired(x):
    dd = (x["fill"] - x["mirror"]).to_numpy()
    n = len(dd)
    bs = RNG.choice(dd, (NB, n), replace=True).mean(axis=1)
    lo_, hi_ = np.percentile(bs, [2.5, 97.5])
    return x["fill"].mean(), x["mirror"].mean(), dd.mean(), lo_, hi_, n


lines = [f"T13 BTC 'CME gap' (Bitstamp spot proxy): weekends {len(r)} evaluated, {len(skipped)} skipped "
         f"({skipped['skip'].value_counts().to_dict()}); window {WIN_H} h from the reopen", ""]
h1 = r[r["friday"] <= "2021-12-31"]
h2 = r[r["friday"] > "2021-12-31"]
out = {}
for name, x in [("ALL", r), ("H1 2018-2021", h1), ("H2 2022-2026", h2)]:
    pf_, pm_, dm, lo_, hi_, n = paired(x)
    out[name] = (dm, lo_, hi_)
    lines.append(f"{name:13s} n {n:3d}: P(fill) {pf_:.3f}  P(mirror) {pm_:.3f}  D {dm:+.3f} [{lo_:+.3f}, {hi_:+.3f}]")
big = r[r["gpct"].abs() >= 1]
lines.append("")
for name, x in [("|g|>=1% ALL", big), ("|g|>=1% H1", big[big["friday"] <= "2021-12-31"]),
                ("|g|>=1% H2", big[big["friday"] > "2021-12-31"])]:
    pf_, pm_, dm, lo_, hi_, n = paired(x)
    lines.append(f"{name:13s} n {n:3d}: P(fill) {pf_:.3f}  P(mirror) {pm_:.3f}  D {dm:+.3f} [{lo_:+.3f}, {hi_:+.3f}]")

a, b = out["H1 2018-2021"], out["H2 2022-2026"]
if a[1] > 0 and b[1] > 0:
    verdict = "SUPPORTED"
elif a[2] < 0 and b[2] < 0:
    verdict = "REFUTED"
else:
    verdict = "NOT SUPPORTED"
lines += ["", f"Verdict (pre-registered rule, both halves): {verdict}", ""]

lines.append("Descriptive: |g| in % of P_F: median {:.2f}, p90 {:.2f}; median hours to fill {:.1f} (when filled), "
             "to mirror {:.1f}".format(r["gpct"].abs().median(), r["gpct"].abs().quantile(0.9),
                                        r["h_fill"].median(), r["h_mir"].median()))
r["terc"] = pd.qcut(r["gpct"].abs(), 3, labels=["small", "mid", "large"])
for t_, x in r.groupby("terc", observed=True):
    lines.append(f"  |g| tercile {t_:5s} ({x['gpct'].abs().min():.2f}-{x['gpct'].abs().max():.2f}%): "
                 f"P(fill) {x['fill'].mean():.3f}, P(mirror) {x['mirror'].mean():.3f}, n {len(x)}")
lines.append(f"  share of weekends with gap up: {(r['g'] > 0).mean():.3f}")
k.write("t13_cme_gap_btc.txt", "\n".join(lines))
r.to_csv(f"{k.OUT}/t13_weekends.csv", index=False)
