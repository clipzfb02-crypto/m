"""Unit tests of edgelib. Run: nice -n 15 python -m pytest -q test_lib.py   (hand-computable cases)."""
import os
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edgelib as el


# ---------- costs
def test_cost_table():
    assert el.rt_cost("NQ") == pytest.approx(1.0e-4) and el.rt_cost("NQ", True) == pytest.approx(2.0e-4)
    want = {"ES": 1.2, "DAX": 2, "CAC40": 2, "FTSE100": 2, "NIKKEI225": 2.5, "HSI": 2.5, "ASX200": 3, "ZN": 2, "ZB": 3,
            "GC": 2, "6E": 2, "6J": 2, "6B": 2, "CL": 4, "SI": 4, "HG": 4, "NG": 8, "ZC": 8, "ZS": 8, "ZW": 8, "ETF_TREND": 3}
    for k, v in want.items():
        assert el.rt_cost(k) * 1e4 == pytest.approx(v) and el.rt_cost(k, True) * 1e4 == pytest.approx(2 * v)
    assert el.rt_cost("DONCH") * 1e4 == pytest.approx(20) and el.rt_cost("PERP", True) * 1e4 == pytest.approx(24)


def test_trade_cost_path():
    # NQ: half a round trip = 0.5 bp per unit traded
    c = el.trade_cost([0, 1, 1, 0, -1, 1, 1], "NQ") * 1e4
    # open day 1 (0.5); close on the last held day 2 (0.5); day 4 opens and closes (1.0); day 5 opens; still open at the end
    assert c == pytest.approx([0, 0.5, 0.5, 0, 1.0, 0.5, 0])
    c = el.trade_cost([1, 0.5, 2], "ES") * 1e4          # 0.6 bp per unit: open 1, cut 0.5 on day 0, add 1.5 on day 2
    assert c == pytest.approx([0.9, 0, 0.9])
    # total turnover is the same as the plain sum of changes when the path ends flat
    p = np.r_[np.random.default_rng(0).normal(size=200), 0]
    assert el.trade_cost(p, "NQ").sum() == pytest.approx(np.abs(np.diff(np.r_[0, p])).sum() * 0.5e-4)


def test_extras():
    # one long night over a weekend (3 days): 0.30%*3/365 + 4*1.2bp*3/365
    assert el.index_carry([1], [3], "ES")[0] == pytest.approx((0.003 + 4 * 1.2e-4) * 3 / 365)
    assert el.index_carry([-1], [3], "ES")[0] == pytest.approx(4 * 1.2e-4 * 3 / 365)
    assert el.index_carry([-1], [1], "ES", True)[0] == pytest.approx(4 * 2.4e-4 / 365)
    assert el.cfd_long_charge([1, 1, -1], [1, 1, 1], [0.05, 0.001, 0.05]) == pytest.approx([0.042 / 365, 0, 0])
    assert el.etf_short_borrow([-2, 1], [365, 365]) == pytest.approx([0.006, 0])
    assert el.thin_fill_cost(2) == pytest.approx(1e-4)


# ---------- indicators
def test_rsi_by_hand():
    # changes +1, -1, +2, -3 ; n = 2
    # i=2: up .5 dn .5 -> 50 ; i=3: up 1.25 dn .25 -> 83.333 ; i=4: up .625 dn 1.625 -> 27.7778
    r = el.wilder_rsi(np.array([10.0, 11, 10, 12, 9]), 2)
    assert np.isnan(r[:2]).all() and r[2:] == pytest.approx([50, 100 * 1.25 / 1.5, 100 * 0.625 / 2.25])
    assert el.wilder_rsi(np.array([1.0, 2, 3, 4]), 2)[2:] == pytest.approx([100, 100])
    assert el.sma([1, 2, 3, 4], 3)[2:] == pytest.approx([2, 3])


# ---------- statistics
def _data(n=700, k=1, seed=1):
    r = np.random.default_rng(seed)
    X = r.standard_t(5, (n, k)) * 0.01
    e = r.normal(size=n) * 0.01
    e[1:] += 0.4 * e[:-1]
    return 0.0004 + X @ np.array([0.5, -0.3])[:k] + e, X


@pytest.mark.parametrize("k,lag", [(1, 10), (2, 10), (1, 21), (2, 21)])
def test_newey_west_against_statsmodels(k, lag):
    y, X = _data(k=k)
    a = el.alpha_A(y, X, nw_lag=lag, n_boot=200)
    f = sm.OLS(y, sm.add_constant(X)).fit(cov_type="HAC", cov_kwds={"maxlags": lag, "use_correction": False})
    assert a["alpha"] == pytest.approx(f.params[0], rel=1e-9) and a["beta"] == pytest.approx(f.params[1:], rel=1e-9)
    assert a["se"] == pytest.approx(f.bse[0], rel=1e-9)
    assert a["p_nw"] == pytest.approx(stats.norm.sf(f.tvalues[0]), rel=1e-7)
    assert a["p"] == max(a["p_nw"], a["p_boot"])


def test_month_cluster_against_statsmodels():
    y, X = _data()
    idx = pd.bdate_range("2010-01-01", periods=len(y))
    u = np.empty(len(y))
    el._fit(y, X[:, 0], np.zeros(len(y)), False, u)
    v = el._cluster_var(u, el._month_starts(idx))
    f = sm.OLS(y, sm.add_constant(X)).fit(cov_type="cluster", cov_kwds={"groups": el.shift_month(idx), "use_correction": False})
    assert np.sqrt(v) == pytest.approx(f.bse[0], rel=1e-9)
    a = el.alpha_A(y, X, idx, block="month", n_boot=2000)
    assert 0 < a["p_boot"] < 1


def test_welch_against_scipy():
    r = np.random.default_rng(3)
    d = pd.date_range("2011-01-03", periods=600, freq="B")
    ev = pd.DataFrame({"date": d[::7], "direction": 1.0, "gross": r.normal(0.002, 0.01, len(d[::7])), "cost_base": 1e-4, "cost_stress": 2e-4})
    co = pd.DataFrame({"date": d.difference(d[::7]), "ret": r.normal(0, 0.006, 600 - len(ev))})
    a = el.alpha_E(ev, co, n_boot=500)
    w = stats.ttest_ind(ev.gross - 1e-4, co.ret, equal_var=False, alternative="greater")
    assert a["t"] == pytest.approx(w.statistic) and a["p_nw"] == pytest.approx(w.pvalue)
    # shorts: the control mean is multiplied by the direction
    ev2 = ev.assign(direction=[1.0, -1.0] * (len(ev) // 2) + [1.0] * (len(ev) % 2))
    assert el.alpha_E(ev2, co, n_boot=0)["alpha"] == pytest.approx((ev2.gross - 1e-4).mean() - ev2.direction.mean() * co.ret.mean())


def test_bootstrap_t_distribution_iid():
    y, X = np.random.default_rng(5).normal(size=1500), np.random.default_rng(6).normal(size=1500)
    t = el._boot_stationary(y, X, np.zeros(1500), False, el.alpha_A(y, X, n_boot=0)["alpha"], 10, 10.0, 20000, 1)
    assert abs(t.mean()) < 0.05 and 0.95 < t.std() < 1.08
    assert np.quantile(t, 0.95) == pytest.approx(1.645, abs=0.1)


def test_holm():
    assert el.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert el.holm({"a": 0.2, "b": 0.5}) == {"a": 0.4, "b": 0.5}


def test_exposure_matched_by_hand():
    d = el.make_daily(pd.bdate_range("2020-01-01", periods=4), [0.01, 0, 0, 0.03], {"mkt": [0.01, 0.02, -0.01, 0.03]},
                      {"mkt": [1.0, 0, 0, 1]}, [0.001] * 4, [0.002] * 4)
    assert el.exposure_matched(d, ["mkt"]) == pytest.approx(0.01 - 0.001 - 0.5 * 0.0125)


# ---------- prices, calendar, bills
def test_ratio_across_ex_dividend():
    # raw close 100 -> open 98 after a 2.0 dividend: no loss for the holder. adj factor 0.98 before the ex-day.
    raw = pd.DataFrame({"date": pd.to_datetime(["2020-03-19", "2020-03-20"]), "open": [99.0, 98.0], "close": [100.0, 97.02]})
    f = np.array([0.98, 1.0])
    p = raw.assign(adj_open=raw.open * f, adj_close=raw.close * f)
    assert p.adj_open[1] / p.adj_close[0] - 1 == pytest.approx(0) and raw.open[1] / raw.close[0] - 1 == pytest.approx(-0.02)
    # and in the SPY file: total return = (close + dividend) / previous close on every ex-day
    s = el.load("etf_SPY", ["close", "adj_close", "adj_open", "open", "dividend"])
    i = np.flatnonzero(s.dividend.to_numpy() > 0)
    i = i[i > 0]
    c, a, dv = s.close.to_numpy(), s.adj_close.to_numpy(), s.dividend.to_numpy()
    raw_tr = c[i] / (c[i - 1] - dv[i]) - 1               # factor method of the file
    assert np.abs(a[i] / a[i - 1] - 1 - raw_tr).max() < 2e-4
    # opens use the factor of their own day
    assert (s.adj_open / s.open / (s.adj_close / s.close) - 1).abs().max() < 1e-6


def test_etf_returns_identity():
    r = el.etf_returns("etf_SPY", end="2010-12-31")
    assert r.index.max() <= pd.Timestamp("2010-12-31")
    assert ((1 + r.co) * (1 + r.oc) - 1 - r.cc).abs().max() < 1e-12
    assert (r.cc - r.cc_x - r.bill).abs().max() < 1e-15


def test_bill_rate_lag():
    b = el.load("BILL").set_index("date").iloc[:, 0]
    # Tuesday 2019-06-04 may use the value dated Monday the 3rd, Monday the value dated Friday, Saturday the one of Thursday
    assert el.bill_rate(["2019-06-04"])[0] == pytest.approx(b["2019-06-03"] / 100)
    assert el.bill_rate(["2019-06-10"])[0] == pytest.approx(b["2019-06-07"] / 100)
    assert el.bill_rate(["2019-06-08"])[0] == pytest.approx(b["2019-06-06"] / 100)
    r = el.bill_return(["2019-06-07", "2019-06-10"])
    assert r[0] == 0 and r[1] == pytest.approx(b["2019-06-06"] / 100 * 3 / 365)
    el.bill_rate(pd.date_range("1990-01-01", "2022-12-31"))        # never older than 5 business days


def test_calendar():
    c = el.calendar()
    spy = el.load("etf_SPY", ["date"]).date
    assert set(spy) == set(c.index[(c.index >= "1993-01-29") & (c.index <= "2022-12-31")])
    p = el.month_position(["2022-12-30", "2022-12-27", "2022-12-01"])
    assert p.from_end.tolist() == [1, 4, 21] and p.from_start.tolist() == [21, 18, 1]
    assert c.early["2022-11-25"] and not c.full["2022-11-25"] and c.full["2022-11-28"]
    assert el.next_trading_day("2022-12-23") == pd.Timestamp("2022-12-27")


# ---------- sessions
def _have(missing, n=390):
    h = np.ones((1, n), bool)
    h[0, missing] = False
    return h


def test_session_validity_us():
    ok = lambda miss: bool(el._session_ok(_have(miss), np.array([390]), -1, -1, 1, -2, 5)[0])
    assert ok([]) and ok([0]) and not ok([0, 1])                     # 09:30 or 09:31 must exist
    assert ok([389]) and not ok([388, 389])                          # 15:58 or 15:59
    assert ok(range(100, 105)) and not ok(range(100, 106))           # five minutes without a bar pass, six fail


def test_session_validity_lunch():
    # 9:00-15:00, lunch minutes 150-209
    f = lambda miss: bool(el._session_ok(_have(list(range(150, 210)) + list(miss), 360), np.array([360]), 150, 210, 5, -6, 10)[0])
    assert f([]) and f(range(140, 150)) and not f(range(139, 150)) and not f(range(210, 221))
    assert f(range(0, 5)) and not f(range(0, 6)) and f(range(355, 360)) and not f(range(354, 360))


def test_prices_at_a_time():
    C = np.full((1, 390), np.nan)
    C[0, [20, 29, 40]] = [1.0, 2.0, 3.0]                             # bars that start 09:50, 09:59, 10:10
    S = SimpleNamespace(dates=[0], C=C, O=C + 0.5, H=C + 1, L=C - 1, open_min=570, lunch=None)
    assert el.price_at(S, "10:00")[0] == 2.0                         # the 09:59 bar ends at 10:00
    assert el.price_at(S, "10:05")[0] == 2.0 and np.isnan(el.price_at(S, "10:06")[0])   # 5 minutes old at most
    assert el.price_at(S, "09:59")[0] != 2.0
    px, mm = el.next_open(S, "10:00")
    assert px[0] == 3.5 and mm[0] == 610
    assert el.mean_price_at(S, "10:00")[0] == pytest.approx(1.5)


def test_real_sessions():
    S = el.session_matrix("NAS100", end="2012-12-31")
    assert S.dates.max() <= pd.Timestamp("2012-12-31") and not S.valid[S.dates == "2011-11-25"].any()   # early close
    df = el.load("NAS100", ["time_local", "open", "close"], end="2012-12-31").set_index("time_local")
    i = np.flatnonzero(S.valid)[100]
    d = S.dates[i]
    assert el.price_at(S, "16:00")[i] == df.close[d + pd.Timedelta("15:59:00")]
    assert el.next_open(S, "14:45")[0][i] == df.open[d + pd.Timedelta("14:45:00")]


def test_loader_guards(tmp_path, monkeypatch):
    with pytest.raises(FileNotFoundError):
        el.load("NO_SUCH_KEY")
    d = pd.DataFrame({"date": pd.to_datetime(["2022-12-30", "2023-01-03"]), "close": [1.0, 2.0]})
    d.to_parquet(tmp_path / "VIX.parquet")
    monkeypatch.setattr(el, "OPEN_DIR", str(tmp_path))
    monkeypatch.setenv("EDGE_DATA", str(tmp_path))
    with pytest.raises(RuntimeError):
        el.load("VIX")


def test_locked_folder_with_new_rows_only(tmp_path, monkeypatch):
    # synthetic rows, not market data: a locked file that starts in 2023 is joined to the open rows
    pd.DataFrame({"date": pd.to_datetime(["2023-01-03"]), "close": [21.0]}).to_parquet(tmp_path / "VIX.parquet")
    monkeypatch.setenv("EDGE_DATA", str(tmp_path))
    v = el.load("VIX")
    assert v.date.max() == pd.Timestamp("2023-01-03") and (v.date < el.LOCK).sum() == 8317
    assert el.load("VIX", end="2022-12-31").date.max() == pd.Timestamp("2022-12-30")


def test_fill_nq_holes():
    t = pd.date_range("2023-03-01 09:30", periods=60, freq="min")
    new = pd.DataFrame({"time_local": t[:40], "open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0})
    fut = pd.DataFrame({"time_local": t, "open": 125.0, "high": 126.0, "low": 124.0, "close": 125.0})
    f = el.fill_nq_holes(new, fut)
    assert len(f) == 60 and f.close.iloc[-1] == 100 and f.high.iloc[-1] == 101
    assert len(el.fill_nq_holes(new.iloc[:29], fut)) == 29           # fewer than 30 shared minutes: skip the day


# ---------- placebo helpers, gates
def test_placebo_helpers():
    r = np.random.default_rng(0)
    s = [el.random_shift(300, r) for _ in range(3000)]
    assert min(s) == 60 and max(s) == 240
    o = el.other_day(50, r)
    assert (o != np.arange(50)).all() and o.min() >= 0 and o.max() < 50
    assert np.bincount(np.concatenate([el.other_day(3, r) for _ in range(3000)]), minlength=3).min() > 2700
    d = el.calendar().index[:500]
    q = el.random_other_dates(d, 20, r, exclude=d[:100], weekday=0)
    assert len(set(q)) == 20 and (q.dayofweek == 0).all() and not q.isin(d[:100]).any()
    f = np.zeros(400, bool)
    f[::40] = True
    b = el.random_blocks(400, 25, 5, r, f)
    assert (np.diff(b) >= 5).all() and not any(f[i:i + 5].any() for i in b)
    x = r.normal(size=300)
    p = np.r_[np.ones(10), np.zeros(290)]
    base = el.Result(el.make_daily(d[:300], p * x, {"mkt": x}, {"mkt": p}, p * 1e-4, p * 2e-4))
    q = el.placebo_shift(base, r).daily
    assert q.e_mkt.sum() == 10 and (q.gross == q.e_mkt * q.x_mkt).all() and (q.cost_base == q.e_mkt * 1e-4).all()


def test_numbers_by_hand():
    i = pd.to_datetime(["2020-12-30", "2020-12-31", "2021-01-04", "2021-01-05"])
    d = el.make_daily(i, [0.02, -0.01, 0.0, 0.03], {"mkt": [0.02, -0.01, 0.01, 0.03]}, {"mkt": [1.0, 1, 0, 1]}, [0.001, 0.001, 0, 0.002], [0.002, 0.002, 0, 0.004])
    tr = pd.DataFrame({"entry_time": i[[0, 3]], "exit_time": i[[1, 3]], "signal_time": i[[0, 3]], "direction": 1, "size": 1.0,
                       "entry_px": 1.0, "exit_px": 1.0, "net": [0.008, 0.028]})
    m = dict(type="A", regressors=["mkt"], ppy=252)
    n = el.numbers(el.Result(d, tr), m, ("2020-01-01", "2021-12-31"))
    assert n["trades"] == 2 and n["net_per_trade_bp"] == pytest.approx(180) and n["max_drawdown"] == pytest.approx(-0.011)
    assert n["worst_day"] == pytest.approx(-0.011) and n["best_year"] == 2021 and n["share_best_year"] == pytest.approx(0.028 / 0.036)
    assert n["breakeven_x_base"] == pytest.approx(10) and n["days_held"] == 3 and n["annual_return"] == pytest.approx(0.036 / 4 * 252)


def test_labels():
    def ev(ceiling, p, bad=(), lock=True, plock=0.01, to_lock=True, i="t"):
        g = {k: True for k in ("1_net_mean_D", "2_alpha_D", "4_p", "5_s", "6_e", "7_net_mean_L", "7_alpha_L", "7_p_Lstar_holm")}
        g["3_p"], g["5_next_open_alpha"] = p < el.P_OPEN, None
        g["7_p_Lstar_holm"] = plock < 0.05
        g.update({b: False for b in bad})
        return el._label(dict(id=i, gates=g, to_lock=to_lock, lock_opened=lock, lstar_empty=False, ceiling=ceiling, p_lstar_raw=plock))
    assert ev("PROVEN", 1e-4)["label"] == "PROVEN" and ev("REPLICATED", 1e-4)["label"] == "REPLICATED"
    assert ev("CANDIDATE", 1e-4)["label"] == "CANDIDATE" and ev("PROVEN", 0.01)["label"] == "CANDIDATE"
    assert ev("PROVEN", 1e-4, plock=0.2)["label"] == "CANDIDATE" and ev("PROVEN", 1e-4, bad=["7_alpha_L"])["label"] == "FAIL"
    assert ev("PROVEN", 1e-4, to_lock=False)["label"] == "FAIL" and ev("PROVEN", 1e-4, lock=False)["label"] == "TO LOCK"
    a, b, c = ev("REPLICATED", 1e-4, plock=0.03, i="a"), ev("REPLICATED", 1e-4, plock=0.04, i="b"), ev("CANDIDATE", 1e-4, plock=0.9, i="c")
    el.apply_lock([a, b, c])
    assert a["k"] == 2 and a["p_lstar_adj"] == pytest.approx(0.06) and a["label"] == b["label"] == "CANDIDATE"


def test_lookahead_check_finds_a_leak():
    class R:
        META = dict(type="A", regressors=["mkt"])
        leak = False

        def run(self, P=None, end=None):
            s = el.load("VIX", end=end)
            c = s.close.to_numpy()
            sig = c < (np.r_[c[1:], np.nan] if self.leak else np.r_[np.nan, c[:-1]])
            i = np.flatnonzero(sig)
            t = s.date.iloc[i] + pd.Timedelta(hours=16)
            tr = pd.DataFrame({"signal_time": t.values, "entry_time": t.values, "exit_time": t.values, "direction": 1, "size": 1.0, "entry_px": c[i], "exit_px": c[i]})
            return el.Result(pd.DataFrame(index=pd.DatetimeIndex(s.date)), tr)
    r = R()
    assert el.lookahead_check(r, 5) == []
    r.leak = True
    assert len(el.lookahead_check(r, 10)) >= 5


def test_registry():
    assert len(el.TESTS) == 17 and len(el.TESTS) + len(el.DROPPED) == el.N_PRIMARY
    assert [k for k, m in el.TESTS.items() if m["ceiling"] == "CANDIDATE"] == ["t01", "t02"]
    assert [k for k, m in el.TESTS.items() if m["ceiling"] == "PROVEN"] == ["t20"]


# ---------- evaluate() on made-up rules that are not controls: type E, two regressors with weights, month blocks
def _dates():
    c = el.calendar().index
    return c[(c >= "2010-11-15") & (c <= "2022-12-31")]


def test_evaluate_type_e():
    d = _dates()
    r = np.random.default_rng(11)
    ret = r.normal(0, 0.006, len(d))

    class M:
        META = el.meta("t04")
        NEIGHBOURS = {"a": {}, "b": {}}

        @staticmethod
        def make(hit, sign, bonus):
            g = np.where(hit, sign * ret, 0) + bonus * hit
            dy = el.make_daily(d, g, {}, {}, hit * 1e-4, hit * 2e-4, held=hit)
            ev = pd.DataFrame({"date": d[hit], "direction": sign[hit], "gross": g[hit], "cost_base": 1e-4, "cost_stress": 2e-4})
            tr = pd.DataFrame({"signal_time": d[hit], "entry_time": d[hit], "exit_time": d[hit], "direction": sign[hit], "size": 1.0,
                               "entry_px": 1.0, "exit_px": 1.0, "net": g[hit] - 1e-4})
            return el.Result(dy, tr, events=ev, controls=pd.DataFrame({"date": d[~hit], "ret": ret[~hit]}))

        def run(self, P=None, end=None):
            q = np.random.default_rng(1)
            return self.make(q.random(len(d)) < 0.1, q.choice([-1.0, 1.0], len(d)), 0.004)

        def placebo(self, rng, base):
            j = el.other_day(len(d), rng)
            h = base.daily.held.to_numpy()[j]
            return self.make(h, rng.choice([-1.0, 1.0], len(d)), 0.0)
    e = el.evaluate(M(), n_boot=2000, n_placebo=100)
    assert e["label"] == "TO LOCK" and not e["failed_gates"] and e["gates"]["2_exposure_matched_D"] is None
    assert e["alpha"]["open"]["alpha"] == pytest.approx(0.0039, abs=0.0008)
    s = el.neighbour_share(M())
    assert (s["positive"], s["of"], s["isolated_peak"]) == (2, 2, False)
    assert isinstance(el.to_row(e)["open_ir_alpha"], float)


def test_evaluate_two_regressors_months_and_missing_variant():
    c = el.calendar().index
    d = c[(c >= "2002-07-30") & (c <= "2022-12-31")]
    r = np.random.default_rng(12)
    x = {"stock": r.normal(0.0003, 0.01, len(d)), "note": r.normal(0.0001, 0.004, len(d))}
    w = np.where(el.month_position(d).from_end.to_numpy() <= 4, r.choice([-1.0, 1.0], len(d)), 0)

    class M:
        META = {**el.meta("t07"), "block": "month"}

        def run(self, P=None, end=None):
            g = w * x["stock"] - w * x["note"] + 0.004 * (w != 0)
            return el.Result(el.make_daily(d, g, x, {"stock": w, "note": -w}, 1e-4 * np.abs(w), 2e-4 * np.abs(w)),
                             weights=pd.DataFrame({"stock": w, "note": -w}, index=d))

        def placebo(self, rng, base):
            k = np.roll(w, el.random_shift(len(d), rng))
            return el.Result(el.make_daily(d, k * x["stock"] - k * x["note"], x, {"stock": k, "note": -k}, 1e-4 * np.abs(k), 2e-4 * np.abs(k)))
    e = el.evaluate(M(), n_boot=2000, n_placebo=100)
    assert e["failed_gates"] == ["5_next_open_alpha"] and e["label"] == "FAIL"       # the variant is required but missing
    assert e["numbers"]["open"]["trades_kind"] == "days with a weight change"
    assert e["alpha"]["open"]["p"] < 0.00135


# ---------- found by the independent check (see CHANGES.md)
def test_draws_without_a_position_do_not_crash():
    d = _dates()[:900]
    x = np.random.default_rng(3).normal(0, 0.01, 900)
    p = np.zeros(900)
    p[100:103] = 1
    for block in (10, "month"):
        a = el.alpha_A(p * x + 0.01 * p, x, d, 10, block, 500)
        assert 0 < a["p_boot"] <= 1 and np.isfinite(a["p"])


def test_constant_or_collinear_regressor():
    r = np.random.default_rng(4)
    x, y = r.normal(0, 0.01, 600), r.normal(0, 0.01, 600)
    one = el.alpha_A(y, x, n_boot=200)
    for X in (np.column_stack([x, 0 * x]), np.column_stack([0 * x, x]), np.column_stack([x, x])):
        two = el.alpha_A(y, X, n_boot=200)
        assert two["alpha"] == pytest.approx(one["alpha"], abs=1e-15) and two["se"] == pytest.approx(one["se"])


def test_very_short_period():
    d = _dates()[-5:]
    res = el.Result(el.make_daily(d, [0.01] * 5, {"mkt": [0.01] * 5}, {"mkt": [1.0] * 5}, [0.0] * 5, [0.0] * 5),
                    pd.DataFrame({"entry_time": d[:1], "net": [0.05]}))
    m = el.meta("t11")
    a = el._alpha(res, m, m["C"], 100)
    assert el.numbers(res, m, m["C"], a)["p"] == 1.0


def test_compare_trades_on_several_markets():
    t = pd.to_datetime(["2015-01-05 09:30", "2015-01-06 10:00"])
    f = pd.concat([pd.DataFrame({"entry_time": t, "exit_time": t + pd.Timedelta(hours=1), "direction": 1, "entry_px": [100.0 * k, 101.0 * k],
                                 "exit_px": 102.0 * k, "market": n}) for k, n in ((1, "DAX"), (2, "CAC40"), (3, "HSI"))], ignore_index=True)
    c = el.compare_trades(f, f.iloc[::-1])
    assert c["pass"] and c["n"] == 6 and el.compare_trades(f, f.iloc[1:])["share"] == pytest.approx(5 / 6)


def test_lookahead_check_finds_an_exit_leak_in_cut_mode():
    class R:
        META = dict(type="A", regressors=["mkt"])

        def __init__(self, leak):
            self.leak = leak

        def run(self, P=None, end=None):
            v = el.load("VIX", end=end)
            c, t, rows, pos = v.close.to_numpy(), v.date + pd.Timedelta(hours=16), [], None
            up = np.r_[False, c[1:] > c[:-1]] if not self.leak else np.r_[c[1:] > c[:-1], False]
            for i in range(1, len(c)):
                if pos is not None and up[i]:
                    rows.append((t[pos], t[i], c[pos], c[i]))
                    pos = None
                elif pos is None and c[i] < c[i - 1]:
                    pos = i
            if pos is not None:
                rows.append((t[pos], pd.NaT, c[pos], c[-1]))
            tr = pd.DataFrame(rows, columns=["entry_time", "exit_time", "entry_px", "exit_px"]).assign(direction=1, size=1.0)
            return el.Result(pd.DataFrame(index=pd.DatetimeIndex(v.date)), tr.assign(signal_time=tr.entry_time))
    assert el.lookahead_check(R(False), 20, modes=("cut",)) == [] and len(el.lookahead_check(R(True), 40, modes=("cut",))) >= 3


def _next_open_rule(leak):
    """Signal at the close of t, bought at the open of t+1, sold at that close. leak: the signal uses the close of t+1."""
    class R:
        META = dict(el.meta("t09"))

        @staticmethod
        def run(P=None, end=None):
            d = el.load("etf_SPY", ["date", "adj_open", "adj_close"], end=end).tail(9000)
            o, c, day = d.adj_open.to_numpy(), d.adj_close.to_numpy(), pd.DatetimeIndex(d.date)
            n = len(c)
            up = c[1:] > c[:-1] if leak else np.r_[False, c[1:-1] > c[:-2]]       # signal of row i, traded on row i+1
            i = np.flatnonzero(up)
            tr = pd.DataFrame({"signal_time": day[i] + pd.Timedelta(hours=16), "entry_time": day[i + 1] + pd.Timedelta(hours=9.5),
                               "exit_time": day[i + 1] + pd.Timedelta(hours=16), "direction": 1, "entry_px": o[i + 1], "exit_px": c[i + 1], "size": 1.0})
            z = np.zeros(n)
            return el.Result(el.make_daily(day, z, {"mkt": z}, {"mkt": z}, z, z), tr)
    return R


def test_lookahead_check_next_open_fill_is_no_false_alarm():
    assert el.lookahead_check(_next_open_rule(False), 40) == []
    bad = el.lookahead_check(_next_open_rule(True), 40)               # a real leak must still be found
    assert len([b for b in bad if b[0] == "scramble"]) >= 5


def test_scramble_keeps_an_open_that_is_already_known():
    d = pd.DataFrame({"date": pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-06"]), "adj_open": [1.0, 2, 3], "adj_close": [4.0, 5, 6]})
    for hour, n_open, n_close in ((9, 1, 1), (10, 2, 1), (16, 2, 2)):
        s = el._scrambled(d, "date", pd.Timestamp("2020-01-03") + pd.Timedelta(hours=hour), 16)
        assert (s.adj_open == d.adj_open).tolist() == [k < n_open for k in range(3)]
        assert (s.adj_close == d.adj_close).tolist() == [k < n_close for k in range(3)]
