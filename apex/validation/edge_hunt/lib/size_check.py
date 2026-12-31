"""Extra check, not asked for by PLAN.md: size of the p value in the cases that the section 7 controls do not
cover (whole-month blocks, type E, lag 21 with two regressors and slow positions, short L*). Signals are
independent of the made-up market, so the share with p < 0.05 should be near 5%. No real rule is used."""
import sys
import numpy as np
import pandas as pd
import edgelib as el
import controls as ct

N = int(sys.argv[1]) if len(sys.argv) > 1 else 400
B = 1500
src = ct.source()
cal = el.calendar().index


def market(rng, n):
    return src[ct._redraw(n, len(src), 10, rng.random(n), rng.random(n))]


def slow(rng, n, days=60):
    """A position path that changes slowly, like a trend rule."""
    z = np.convolve(rng.standard_normal(n + 5 * days), np.exp(-np.arange(5 * days) / days))[5 * days:5 * days + n]
    return z / z.std()


def case_month(rng, a, b):
    d = cal[(cal >= a) & (cal <= b)]
    x = market(rng, len(d))
    last5 = el.month_position(d).from_end.to_numpy() <= 5
    sign = rng.choice([-1.0, 1.0], 400)[np.searchsorted(np.unique(el.shift_month(d)), el.shift_month(d))]
    p = np.r_[0, (last5 * sign)[:-1]]
    return el.alpha_A(p * x, x, d, 10, "month", B)


def case_long3(rng, a, b):
    d = cal[(cal >= a) & (cal <= b)]
    x = market(rng, len(d))
    p = (el.month_position(d).from_end.to_numpy() <= 3).astype(float)
    return el.alpha_A(p * x, x, d, 10, "month", B)


def case_slow(rng, a, b):
    d = cal[(cal >= a) & (cal <= b)]
    x1, x2 = market(rng, len(d)), market(rng, len(d))
    return el.alpha_A(slow(rng, len(d)) * x1, np.column_stack([0.5 * x1 + x2, x1]), d, 21, 21, B)


def case_event(rng, a, b):
    d = cal[(cal >= a) & (cal <= b)]
    x = market(rng, len(d))
    hit = rng.random(len(d)) < 0.08
    s = rng.choice([-1.0, 1.0], hit.sum(), p=[0.4, 0.6])
    ev = pd.DataFrame({"date": d[hit], "direction": s, "gross": s * x[hit], "cost_base": 0.0, "cost_stress": 0.0})
    return el.alpha_E(ev, pd.DataFrame({"date": d[~hit], "ret": x[~hit]}), B)


for name, f, a, b in [("month blocks, random side, open", case_month, "2002-07-30", "2022-12-31"),
                      ("month blocks, random side, L* 23 months", case_month, "2025-02-04", "2026-12-30"),
                      ("month blocks, long 3 days, open", case_long3, "2002-07-30", "2022-12-31"),
                      ("slow position, lag 21, 2 regressors, open", case_slow, "1995-01-01", "2022-12-31"),
                      ("slow position, lag 21, 2 regressors, L* 4 years", case_slow, "2023-01-01", "2026-12-30"),
                      ("slow position, lag 21, 2 regressors, L* 21 months", case_slow, "2025-04-05", "2026-12-30"),
                      ("events, open", case_event, "2010-11-15", "2022-12-31"),
                      ("events, L*", case_event, "2023-01-01", "2026-11-13")]:
    r = [f(np.random.default_rng([s, 77]), a, b) for s in range(N)]
    g = lambda k, q=0.05: round(float(np.mean([v[k] < q for v in r])), 3)
    print(f"{name:52s} n={N} larger p<.05: {g('p')}  method a: {g('p_nw')}  method b: {g('p_boot')}", flush=True)
