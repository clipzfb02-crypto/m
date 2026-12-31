"""Shared machinery of t18 and t19 (family S, PLAN.md section 4). Not a test by itself.

Timing: a weight decided at the close of a market's own row i is filled at the close of its row i+1 and
earns the price changes that end on rows i+2 and later. Weights are fractions of a fixed capital.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import edgelib as el  # noqa: E402

FUT_SECTOR = {"ES": "equity", "ZN": "bond", "ZB": "bond", "CL": "energy", "NG": "energy", "GC": "metal", "SI": "metal",
              "HG": "metal", "6E": "fx", "6J": "fx", "6B": "fx", "ZC": "grain", "ZS": "grain", "ZW": "grain"}
ETF_SECTOR = {"SPY": "equity", "IEF": "bond", "TLT": "bond", "USO": "energy", "GLD": "metal", "SLV": "metal",
              "FXE": "fx", "FXY": "fx", "UUP": "fx", "DBC": "broad"}
MARKETS = list(FUT_SECTOR) + list(ETF_SECTOR)
FUT_LAST = pd.Timestamp("2020-06-30")       # all futures positions close here
ETF_FIRST = pd.Timestamp("2020-07-01")      # first day with an ETF return, filled at the close of 2020-06-30
SWITCH_DECISION = pd.Timestamp("2020-06-29")  # decisions from this close on concern the ETF book
FRAME_FROM = pd.Timestamp("1990-01-01")     # start of D; positions carry in from the warm-up
MAX_GAP = 5                                 # calendar days
RISK, MULT, YEAR = 0.12, 2.0, 252


def load_market(key, end):
    """Own rows of one market: date, ret (futures-like return, 0 where dropped), ret_total (ETF: with the bill
    rate), ok (False = first row or dropped price change), roll, cal (calendar days since the last row)."""
    if key in FUT_SECTOR:
        d = el.load("fut_" + key, ["date", "close_ratio_adj", "roll_day", "flags"], end=end)
        date, c = pd.DatetimeIndex(d["date"]), d["close_ratio_adj"].to_numpy(float)
        total = np.r_[np.nan, c[1:] / c[:-1] - 1] if len(c) else np.empty(0)
        ret, roll = total, d["roll_day"].to_numpy(float)
        flagged = d["flags"].astype(object).str.contains("roll_without_overlap", na=False).to_numpy(bool)
    else:
        r = el.etf_returns("etf_" + key, end=end)
        date, ret, total = r.index, r["cc_x"].to_numpy(float), r["cc"].to_numpy(float)
        roll, flagged = np.zeros(len(r)), np.zeros(len(r), bool)
    cal = el.calendar_days(date) if len(date) else np.empty(0)
    ok = np.isfinite(ret) & ~flagged & (cal <= MAX_GAP)
    return dict(key=key, date=date, ret=np.where(ok, ret, 0.0), ret_total=np.where(ok, total, 0.0), ok=ok, roll=roll, cal=cal)


def _sector_weights(book, sectors, start):
    """Per market, on its own rows: 1/6 divided by the number of markets of its sector that have finished their
    warm-up by that date; 0 before its own warm-up is over."""
    first = {k: (m["date"][start - 1] if len(m["date"]) >= start else pd.Timestamp.max) for k, m in book.items()}
    out = {}
    for k, m in book.items():
        n = sum((m["date"] >= first[j]).astype(int) for j in book if sectors[j] == sectors[k])
        out[k] = np.where(m["date"] >= first[k], 1 / 6 / np.maximum(n, 1), 0.0)
    return out


def _lag2(w):
    return np.r_[0.0, 0.0, w[:-2]] if len(w) >= 2 else np.zeros(len(w))


def build(signal, start, end):
    """signal(market, sector_weight, start) -> (decided weight, always-long weight) on the market's own rows.
    start: number of closes after which the first decision is made."""
    end = None if end is None else pd.Timestamp(end).normalize()
    fut = {k: load_market(k, end) for k in FUT_SECTOR}
    etf = {k: load_market(k, end) for k in ETF_SECTOR} if end is None or end >= SWITCH_DECISION else {}
    days = [m["date"][(m["date"] >= FRAME_FROM) & (m["date"] <= FUT_LAST)] for m in fut.values()]
    days += [m["date"][m["date"] >= ETF_FIRST] for m in etf.values()]
    idx = pd.DatetimeIndex(np.unique(np.concatenate([d.to_numpy() for d in days])), name="date")
    T, K = len(idx), len(MARKETS)
    W, P, L, R = (np.zeros((T, K)) for _ in range(4))       # decided weight, held weight, held always-long weight, return
    cost = {False: np.zeros((T, K)), True: np.zeros((T, K))}
    for book, sectors, is_fut in ((fut, FUT_SECTOR, True), (etf, ETF_SECTOR, False)):
        sw = _sector_weights(book, sectors, start)
        for k, m in book.items():
            j, date = MARKETS.index(k), m["date"]
            if not len(date):
                continue
            w, wl = signal(m, sw[k], start)
            p, pl = _lag2(w), _lag2(wl)                     # held during the change that ends on this row
            era = date <= FUT_LAST if is_fut else date >= ETF_FIRST
            p, pl = np.where(era, p, 0.0), np.where(era, pl, 0.0)
            dec = np.where(date < SWITCH_DECISION if is_fut else date >= SWITCH_DECISION, w, 0.0)
            closes = is_fut and (end is None or end >= FUT_LAST)
            for s in (False, True):
                if is_fut:                                  # the row of zero after the last day books the closing trade
                    c = el.trade_cost(np.r_[p, 0.0], k, s)[:-1] if closes else el.trade_cost(p, k, s)
                    c = c + el.rt_cost(k, s) * np.abs(p) * m["roll"]
                else:
                    c = el.trade_cost(p, "ETF_TREND", s) + el.etf_short_borrow(p, m["cal"])
                q = idx.get_indexer(date)
                cost[s][q[q >= 0], j] = c[q >= 0]
            q = idx.get_indexer(date)
            R[q[q >= 0], j] = m["ret"][q >= 0]
            # a day without a row of this market: the last decision stands; the position is the one held into its next row
            last = np.searchsorted(date.to_numpy(), idx.to_numpy(), side="right") - 1
            W[:, j] = np.where(last >= 0, dec[np.maximum(last, 0)], 0.0)
            before = np.searchsorted(date.to_numpy(), idx.to_numpy(), side="left")     # own rows before this day
            in_era = idx <= FUT_LAST if is_fut else idx >= ETF_FIRST
            if closes:                                      # corn, soybeans: closed at their last row, 2020-06-29
                in_era = in_era & (before < era.sum())
            for src, dst in ((w, P), (wl, L)):
                dst[:, j] = np.where((before >= 2) & in_era, src[np.maximum(before - 2, 0)], 0.0)
    R[idx < ETF_FIRST, len(FUT_SECTOR):] = 0.0
    spx = R[:, MARKETS.index("ES")] + R[:, MARKETS.index("SPY")]
    net_p, net_l = P.sum(1), L.sum(1)
    e = np.divide(net_p, net_l, out=np.zeros(T), where=net_l > 0)
    daily = el.make_daily(idx, (P * R).sum(1), {"spx": spx, "book": (L * R).sum(1)}, {"spx": np.zeros(T), "book": e},
                          cost[False].sum(1), cost[True].sum(1), held=(P != 0).any(1))
    weights = pd.DataFrame(W, index=idx, columns=MARKETS)
    return el.Result(daily=daily, weights=weights,
                     extras=dict(P=P, R=R, n_fut=int((idx <= FUT_LAST).sum())))


def placebo(rng, base):
    """Gate 4: the whole position path (all markets together, costs and exposure with it) is moved by a random
    number of trading days, at least 60, wrapping round. The futures book wraps inside the futures years and
    the ETF book inside the ETF years, because neither has prices in the other part."""
    P, R, nf, d = base.extras["P"], base.extras["R"], base.extras["n_fut"], base.daily
    T = len(d)
    take = np.empty(T, np.int64)
    for a, b in ((0, nf), (nf, T)):
        if b > a:
            take[a:b] = a + (np.arange(b - a) - el.random_shift(b - a, rng)) % (b - a)
    out = {"gross": np.einsum("ij,ij->i", P[take], R)}
    for c in d.columns[1:]:
        v = d[c].to_numpy()
        out[c] = v if c.startswith("x_") else v[take]
    return el.Result(daily=pd.DataFrame(out, index=d.index), weights=base.weights)
