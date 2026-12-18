"""R10: e8data._dst_fast normalises its input to midnight, so anchoring()/e8_p2_h2c_cluster classify each ET date by
the DST state at 00:00 UTC (= 19:00/20:00 ET of the PREVIOUS evening), not at 12:00 UTC as the docstring says. For
Sunday dates (Globex reopen 18:00 ET) on the US switch Sundays this gives the pre-switch state for an evening that is
already post-switch. Re-run the E8 cluster bootstrap with the state evaluated at 12:00 UTC."""
import sys, numpy as np, pandas as pd
E8 = "/home/user/m/apex/validation/python/experiments/E8_session_time"; sys.path.insert(0, E8)
import e8data as D, e8_p2_h2c_cluster as C
m1 = D.load_1m("NQL"); P = C.per_day(m1)
def st(dates, tz):
    x = (pd.DatetimeIndex(dates) + pd.Timedelta(hours=12)).tz_localize("UTC").tz_convert(tz)
    return np.array([bool(t.dst()) for t in x])
us12, uk12 = st(P["dates"], "America/New_York"), st(P["dates"], "Europe/London")
def st0(dates, tz):  # the pre-fix behaviour of e8data._dst_fast: state at 00:00 UTC of the date
    x = pd.DatetimeIndex(dates).normalize().tz_localize("UTC").tz_convert(tz)
    return np.array([bool(t.dst()) for t in x])
P["us"], P["uk"] = st0(P["dates"], "America/New_York"), st0(P["dates"], "Europe/London")
chg_us = np.flatnonzero(us12 != P["us"]); chg_uk = np.flatnonzero(uk12 != P["uk"])
print("dates whose US class changes:", [str(P['dates'][i].date()) + " " + P['dates'][i].day_name()[:3] for i in chg_us])
print("dates whose UK class changes:", [str(P['dates'][i].date()) + " " + P['dates'][i].day_name()[:3] for i in chg_uk])
print("finite Tokyo values on changed dates:", int(np.isfinite(P["tok"][chg_us]).sum()), " London:", int(np.isfinite(P["lon"][np.r_[chg_us, chg_uk]]).sum()))
rng = np.random.default_rng(0)
for lab, x, g1, g0 in (("London (12:00 UTC classes)", P["lon"], us12 & ~uk12, us12 == uk12), ("Tokyo (12:00 UTC classes)", P["tok"], us12, ~us12),
                       ("Tokyo (pre-fix E8 classes, 00:00 UTC)", P["tok"], P["us"], ~P["us"])):
    est, ci, p, k1, k0 = C.cluster_boot(x, g1, g0, P["wk"], rng)
    print(f"{lab}: {est:+.3f} week-cluster [{ci[0]:+.3f}, {ci[1]:+.3f}] weeks {k1} vs {k0}, days {int((g1 & np.isfinite(x)).sum())} vs {int((g0 & np.isfinite(x)).sum())}")
