"""Unit tests for apexstats.py. The test IDs (T1..T26) match the pre-registration in
apex/research/experiments/E5_statslib.md.

Run with:
    nice -n 10 <venv>/bin/python -m pytest -q apex/validation/python/test_apexstats.py

Measured values are written to experiments/E5_statslib/out/test_values.json, which the report reads.
statsmodels and arch are reference implementations used only here. Tests that need them are skipped if
they are missing.
"""
from __future__ import annotations

import itertools
import json
import math
import os

import numpy as np
import pandas as pd
import pytest
from scipy import integrate, signal, stats

import apexstats as ax

try:
    import statsmodels.api as sm
    from statsmodels.stats.multitest import multipletests
    from statsmodels.stats.proportion import proportion_confint
    HAVE_SM = True
except ImportError:  # pragma: no cover
    HAVE_SM = False
try:
    from arch.bootstrap import optimal_block_length as arch_obl
    HAVE_ARCH = True
except ImportError:  # pragma: no cover
    HAVE_ARCH = False

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "experiments", "E5_statslib", "out")
VALUES: dict = {}


def record(key, **kw):
    VALUES[key] = {k: (float(v) if isinstance(v, (np.floating, np.integer)) else v) for k, v in kw.items()}


@pytest.fixture(scope="module", autouse=True)
def _dump_values():
    yield
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "test_values.json"), "w") as f:
        json.dump(VALUES, f, indent=1, default=str)


def ar1(n, phi, rng, sd_marginal=1.0, burn=200):
    e = rng.standard_normal(n + burn) * sd_marginal * math.sqrt(1 - phi * phi)
    return signal.lfilter([1.0], [1.0, -phi], e)[burn:]


# --------------------------------------------------------------------------------------------- T1 Wilson
@pytest.mark.skipif(not HAVE_SM, reason="statsmodels missing")
def test_T1_wilson_vs_statsmodels():
    maxdiff = 0.0
    cases = 0
    for n in [1, 2, 5, 10, 20, 50, 100, 1000]:
        k = np.arange(n + 1)
        for a in [0.01, 0.05, 0.10]:
            lo, hi = ax.wilson_ci(k, n, a)
            slo, shi = proportion_confint(k, n, alpha=a, method="wilson")
            maxdiff = max(maxdiff, float(np.max(np.abs(lo - slo))), float(np.max(np.abs(hi - shi))))
            cases += k.size
    record("T1", max_abs_diff=maxdiff, cases=cases)
    assert maxdiff <= 1e-12


def _exact_coverage(n, p, a=0.05):
    k = np.arange(n + 1)
    lo, hi = ax.wilson_ci(k, n, a)
    pmf = stats.binom.pmf(k, n, p)
    return float(pmf[(lo <= p) & (p <= hi)].sum())


def test_T1b_wilson_exact_coverage():
    cov = _exact_coverage(20, 0.97)
    extra = {f"n{n}_p{p}": _exact_coverage(n, p) for n, p in [(20, 0.9), (50, 0.97), (100, 0.5), (30, 0.1)]}
    record("T1b", coverage_n20_p097=cov, **extra)
    assert abs(cov - 0.979) <= 0.001


def test_T1c_wilson_deff():
    a = ax.wilson_ci(30, 100, deff=4.0)
    b = ax.wilson_ci(7.5, 25)
    record("T1c", deff_ci=a, manual=b)
    assert a == b
    lo, hi = ax.wilson_ci(0, 0)
    assert math.isnan(lo) and math.isnan(hi)


# --------------------------------------------------------------------------------------------- T2 index generators
def test_T2_bootstrap_indices():
    n = 1000
    idx = ax.stationary_bootstrap_indices(n, 10, 200, rng=1)
    assert idx.shape == (200, n) and idx.min() >= 0 and idx.max() < n
    cont = idx[:, 1:] == (idx[:, :-1] + 1) % n
    n_blocks = (~cont).sum() + idx.shape[0]
    mean_len = idx.size / n_blocks
    # circular
    b = 7
    cidx = ax.circular_block_bootstrap_indices(n, b, 50, rng=2)
    ok_circ = True
    for j in range(0, n, b):
        w = min(b, n - j)
        ok_circ &= bool(np.all(cidx[:, j:j + w] == (cidx[:, [j]] + np.arange(w)) % n))
    # mean_block = 1 -> iid
    iid = ax.stationary_bootstrap_indices(n, 1, 200, rng=3)
    frac_cont = float(np.mean(iid[:, 1:] == (iid[:, :-1] + 1) % n))
    mb = ax.moving_block_bootstrap_indices(n, 10, 20, rng=4)
    record("T2", stationary_mean_block=mean_len, nominal=10.0, circular_contiguous=ok_circ,
           iid_continuation_frac=frac_cont, expected_iid_frac=1 / n)
    assert abs(mean_len - 10) / 10 <= 0.03
    assert ok_circ
    assert frac_cont < 5.0 / n
    assert mb.max() < n and mb.min() >= 0


# --------------------------------------------------------------------------------------------- T3 coverage of the mean
def test_T3_bootstrap_mean_coverage_ar1():
    rng = np.random.default_rng(20261128)
    reps, n, phi, B = 400, 500, 0.5, 499
    hits = {"stationary": 0, "circular": 0, "iid": 0}
    blocks = []
    for _ in range(reps):
        x = ar1(n, phi, rng)
        for m in hits:
            r = ax.block_bootstrap(x, "mean", n_boot=B, method=m, block=None, rng=rng)
            hits[m] += int(r.ci_low <= 0.0 <= r.ci_high)
            if m == "stationary":
                blocks.append(r.block)
    cov = {m: hits[m] / reps for m in hits}
    record("T3", reps=reps, n=n, phi=phi, B=B, coverage_stationary=cov["stationary"],
           coverage_circular=cov["circular"], coverage_iid=cov["iid"], median_auto_block=float(np.median(blocks)),
           mc_se=math.sqrt(0.95 * 0.05 / reps))
    assert 0.88 <= cov["stationary"] <= 0.97
    assert 0.88 <= cov["circular"] <= 0.97
    assert cov["iid"] <= 0.85


# --------------------------------------------------------------------------------------------- T4 coverage of the Sharpe ratio
def test_T4_bootstrap_sharpe_coverage():
    rng = np.random.default_rng(4242)
    reps, n, phi, B, sr = 200, 1000, 0.3, 399, 0.1
    hit = 0
    for _ in range(reps):
        x = sr + ar1(n, phi, rng)  # marginal sd 1, so the true Sharpe = sr
        r = ax.bootstrap_sharpe_ci(x, n_boot=B, method="stationary", rng=rng)
        hit += int(r.ci_low <= sr <= r.ci_high)
    cov = hit / reps
    record("T4", reps=reps, n=n, phi=phi, true_sr=sr, coverage=cov, mc_se=math.sqrt(0.95 * 0.05 / reps))
    assert 0.85 <= cov <= 0.97


# --------------------------------------------------------------------------------------------- T5 optimal block length vs arch
@pytest.mark.skipif(not HAVE_ARCH, reason="arch missing")
def test_T5_optimal_block_vs_arch():
    rng = np.random.default_rng(55)
    rows = []
    for phi in [0.0, 0.3, 0.6, 0.9]:
        for n in [200, 1000, 5000]:
            x = ar1(n, phi, rng)
            mine = ax.optimal_block_length(x)
            ref = arch_obl(x).iloc[0]
            rows.append({"phi": phi, "n": n, "mine_sb": mine["stationary"], "arch_sb": float(ref["stationary"]),
                         "mine_cb": mine["circular"], "arch_cb": float(ref["circular"]), "m_hat": mine["m_hat"]})
    df = pd.DataFrame(rows)
    rel = np.maximum(np.abs(df.mine_sb - df.arch_sb) / df.arch_sb, np.abs(df.mine_cb - df.arch_cb) / df.arch_cb)
    df["rel_diff"] = rel
    record("T5", max_rel_diff=float(rel.max()), table=df.round(6).to_dict(orient="records"))
    assert rel.max() <= 1e-6


# --------------------------------------------------------------------------------------------- T6 Newey-West vs statsmodels
@pytest.mark.skipif(not HAVE_SM, reason="statsmodels missing")
def test_T6_newey_west_vs_statsmodels():
    rng = np.random.default_rng(6)
    x = ar1(500, 0.4, rng) + 0.1
    worst = 0.0
    for L in range(0, 11):
        lrv = ax.newey_west_lrv(x, L, "bartlett")
        res = sm.OLS(x, np.ones_like(x)).fit(cov_type="HAC", cov_kwds={"maxlags": L, "use_correction": False})
        ref = float(res.bse[0] ** 2 * x.size)
        worst = max(worst, abs(lrv - ref) / ref)
    record("T6", max_rel_diff=worst)
    assert worst <= 1e-10


# --------------------------------------------------------------------------------------------- T7 Diebold-Mariano
def test_T7a_dm_closed_form():
    rng = np.random.default_rng(7)
    e1, e2 = rng.standard_normal(300), rng.standard_normal(300) * 1.1
    d = e1 ** 2 - e2 ** 2
    r = ax.diebold_mariano(e1, e2, h=1, lags=0, hln=False)
    manual = d.mean() / math.sqrt(d.var(ddof=0) / d.size)
    record("T7a", dm=r["stat"], manual=manual)
    assert abs(r["stat"] - manual) <= 1e-12


def test_T7b_dm_size_iid():
    rng = np.random.default_rng(71)
    reps, T = 2000, 250
    rej = 0
    for _ in range(reps):
        r = ax.diebold_mariano(rng.standard_normal(T), rng.standard_normal(T), h=1)
        rej += r["p_value"] < 0.05
    rate = rej / reps
    record("T7b", reps=reps, T=T, rejection_rate=rate, default_lags=ax.nw_lags(T))
    assert 0.035 <= rate <= 0.065


def test_T7c_dm_power():
    rng = np.random.default_rng(72)
    reps, T = 500, 500
    rej = 0
    for _ in range(reps):
        r = ax.diebold_mariano(rng.standard_normal(T), 1.2 * rng.standard_normal(T), h=1)
        rej += r["p_value"] < 0.05
    rate = rej / reps
    record("T7c", reps=reps, T=T, power=rate)
    assert rate > 0.80


def test_T7d_dm_size_ma4():
    rng = np.random.default_rng(73)
    reps, T, h = 2000, 500, 5
    rej_u = rej_b = rej_b2h = fallback = 0
    for _ in range(reps):
        u = rng.standard_normal(T + h - 1)
        d = np.convolve(u, np.ones(h), mode="valid")  # MA(4) with mean 0
        z = np.zeros(T)
        ru = ax.diebold_mariano(d, z, h=h, loss="none", kernel="uniform")
        rb = ax.diebold_mariano(d, z, h=h, loss="none", kernel="bartlett")
        rb2 = ax.diebold_mariano(d, z, h=h, loss="none", kernel="bartlett", lags=4 * h)
        rej_u += ru["p_value"] < 0.05
        rej_b += rb["p_value"] < 0.05
        rej_b2h += rb2["p_value"] < 0.05
        fallback += ru["fallback"]
    record("T7d", reps=reps, T=T, h=h, size_uniform_hln=rej_u / reps, size_bartlett_default=rej_b / reps,
           size_bartlett_lags_4h=rej_b2h / reps, uniform_fallbacks=fallback)
    assert 0.03 <= rej_u / reps <= 0.09


# --------------------------------------------------------------------------------------------- T8 Brier/Murphy
def test_T8_brier_decomposition_identities():
    rng = np.random.default_rng(8)
    n = 5000
    p = rng.beta(2, 3, n)
    y = (rng.random(n) < np.clip(p * 1.1 - 0.02, 0, 1)).astype(float)
    res = {}
    for strat in ["uniform", "quantile"]:
        d = ax.brier_decomposition(p, y, 10, strat)
        res[strat] = d["identity_residual"]
        assert abs(d["identity_residual"]) <= 1e-12
        assert abs(d["brier"] - ax.brier_score(p, y)) <= 1e-15
    pd_ = np.round(p, 1)
    du = ax.brier_decomposition(pd_, y, strategy="unique")
    murphy3 = du["reliability"] - du["resolution"] + du["uncertainty"]
    # pre-registered: special cases exact to 1e-12. Run 1 asserted wbv == 0.0 exactly (stricter than the
    # pre-registration) and failed on a 1e-29 float-summation residual; the assertion now follows the
    # pre-registration.
    assert abs(du["wbv"]) <= 1e-12 and abs(du["wbc"]) <= 1e-12
    assert abs(du["brier"] - murphy3) <= 1e-12
    perf = ax.brier_decomposition(y, y, strategy="unique")
    assert perf["brier"] == 0 and perf["reliability"] <= 1e-15 and abs(perf["resolution"] - perf["uncertainty"]) <= 1e-12
    clim = ax.brier_decomposition(np.full(n, y.mean()), y, strategy="unique")
    assert abs(clim["brier"] - clim["uncertainty"]) <= 1e-12 and clim["resolution"] <= 1e-15
    assert clim["reliability"] <= 1e-15
    record("T8", residual_uniform=res["uniform"], residual_quantile=res["quantile"],
           unique_murphy_residual=du["brier"] - murphy3)


def test_T8b_calibrated_forecasts():
    rng = np.random.default_rng(81)
    n = 100_000
    p = rng.random(n)
    y = (rng.random(n) < p).astype(float)
    d = ax.brier_decomposition(p, y, 10, "uniform")
    e = ax.expected_calibration_error(p, y, 10)
    cs = ax.calibration_slope(p, y)
    record("T8b", reliability=d["reliability"], resolution=d["resolution"], uncertainty=d["uncertainty"],
           ece=e["ece"], slope=cs["slope"], intercept=cs["intercept"])
    assert d["reliability"] <= 0.001
    assert e["ece"] <= 0.01


def test_T9_log_loss():
    y = np.array([0, 1, 1, 0, 1], float)
    assert abs(ax.log_loss(np.full(5, 0.5), y) - math.log(2)) <= 1e-12
    p = np.array([0.1, 0.8, 0.6, 0.3, 0.99])
    manual = -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))
    assert abs(ax.log_loss(p, y) - manual) <= 1e-12
    v = ax.log_loss(np.array([0.0, 1.0]), np.array([1.0, 0.0]))
    # The direct formula on the clipped values. In float64, 1 - (1 - 1e-15) = 9.992e-16, not 1e-15.
    # Run 1 wrongly expected -ln(1e-15) for both rows.
    clip_hi = 1 - 1e-15
    expected = -(math.log(1e-15) + math.log(1 - clip_hi)) / 2
    assert abs(v - expected) <= 1e-12
    record("T9", ll_half=ax.log_loss(np.full(5, 0.5), y), manual=float(manual))


def test_T10_reliability_table():
    rng = np.random.default_rng(10)
    p = rng.random(2000)
    y = (rng.random(2000) < p).astype(float)
    t = ax.reliability_table(p, y, 10)
    assert int(t.n.sum()) == 2000
    for _, r in t.iterrows():
        lo, hi = ax.wilson_ci(round(r.obs_rate * r.n), r.n)
        assert abs(lo - r.ci_lo) <= 1e-12 and abs(hi - r.ci_hi) <= 1e-12
    tq = ax.reliability_table(p, y, 5, "quantile")
    assert int(tq.n.sum()) == 2000 and len(tq) == 5
    record("T10", bins=len(t), n_total=int(t.n.sum()))


def test_T11_ece_hand():
    p = np.array([0.1, 0.1, 0.2, 0.8, 0.9, 0.9])
    y = np.array([0, 0, 1, 1, 1, 0], float)
    e = ax.expected_calibration_error(p, y, bins=2)
    record("T11", ece=e["ece"], mce=e["mce"])
    assert abs(e["ece"] - 0.2) <= 1e-12 and abs(e["mce"] - 0.2) <= 1e-12


def test_T12_confusion():
    yt = np.array([1] * 30 + [0] * 10 + [0] * 50 + [1] * 10)
    yp = np.array([1] * 30 + [1] * 10 + [0] * 50 + [0] * 10)
    m = ax.confusion_metrics(yt, yp)
    assert (m["tp"], m["fp"], m["tn"], m["fn"]) == (30, 10, 50, 10)
    assert abs(m["precision"] - 0.75) < 1e-15 and abs(m["recall"] - 0.75) < 1e-15
    assert abs(m["fpr"] - 10 / 60) < 1e-15 and abs(m["specificity"] - 50 / 60) < 1e-15
    assert abs(m["f1"] - 0.75) < 1e-15 and abs(m["accuracy"] - 0.8) < 1e-15
    assert m["precision_ci"] == ax.wilson_ci(30, 40)
    m0 = ax.confusion_metrics(yt, np.zeros_like(yt))
    assert math.isnan(m0["precision"]) and m0["recall"] == 0.0
    record("T12", precision=m["precision"], recall=m["recall"], fpr=m["fpr"])


@pytest.mark.skipif(not HAVE_SM, reason="statsmodels missing")
def test_T13_calibration_slope_vs_statsmodels():
    rng = np.random.default_rng(13)
    p = rng.beta(2, 2, 5000)
    lp = np.log(p / (1 - p))
    y = (rng.random(5000) < 1 / (1 + np.exp(-(0.3 + 0.7 * lp)))).astype(float)
    mine = ax.calibration_slope(p, y)
    ref = sm.Logit(y, sm.add_constant(lp)).fit(disp=0)
    d = max(abs(mine["intercept"] - ref.params[0]), abs(mine["slope"] - ref.params[1]))
    dse = max(abs(mine["se_intercept"] - ref.bse[0]), abs(mine["se_slope"] - ref.bse[1]))
    record("T13", max_coef_diff=d, max_se_diff=dse, slope=mine["slope"], intercept=mine["intercept"])
    assert d <= 1e-6


# --------------------------------------------------------------------------------------------- T14-T18 Sharpe family
def test_T14_psr():
    v = ax.probabilistic_sharpe_ratio(0.1, 500, 0.0, 3.0)
    closed = stats.norm.cdf(0.1 * math.sqrt(499) / math.sqrt(1 + 0.5 * 0.01))
    assert abs(v - closed) <= 1e-12
    rng = np.random.default_rng(14)
    reps, T = 20000, 250
    X = rng.standard_normal((reps, T))
    sr = X.mean(1) / X.std(1, ddof=1)
    sk = stats.skew(X, axis=1, bias=True)
    ku = stats.kurtosis(X, axis=1, fisher=False, bias=True)
    psr = np.array([ax.probabilistic_sharpe_ratio(sr[i], T, sk[i], ku[i]) for i in range(reps)])
    share = float(np.mean(psr > 0.95))
    record("T14", closed_form_diff=abs(v - closed), share_psr_gt_095=share, share_psr_lt_005=float(np.mean(psr < 0.05)),
           reps=reps, T=T)
    assert 0.04 <= share <= 0.06


def test_T15_dsr_paper_example():
    sr = 2.5 / math.sqrt(250)
    V = 0.5 / 250
    r100 = ax.deflated_sharpe_ratio(sr, 1250, 100, V, -3.0, 10.0)
    r46 = ax.deflated_sharpe_ratio(sr, 1250, 46, V, -3.0, 10.0)
    r88n = ax.deflated_sharpe_ratio(sr, 1250, 88, V, 0.0, 3.0)
    # the paper plugs in the rounded SR0 = 0.1132; reproduce that as well
    den = 1 + 3 * sr + 9 / 4 * sr ** 2
    paper_plug = stats.norm.cdf((sr - 0.1132) * math.sqrt(1249) / math.sqrt(den))
    record("T15", sr0=r100["sr0"], dsr_n100=r100["dsr"], dsr_n46=r46["dsr"], dsr_n88_normal=r88n["dsr"],
           dsr_with_rounded_sr0=float(paper_plug), sr0_annualised=r100["sr0"] * math.sqrt(250))
    assert abs(r100["sr0"] - 0.1132) <= 5e-5
    assert abs(r100["dsr"] - 0.9004) <= 5e-4
    assert abs(r46["dsr"] - 0.9505) <= 5e-4
    assert abs(r88n["dsr"] - 0.9505) <= 5e-4


def test_T16_expected_max_sharpe_mc():
    rng = np.random.default_rng(16)
    T = 250
    out = {}
    for N, reps in [(10, 4000), (100, 4000)]:
        maxes = []
        allsr = []
        done = 0
        while done < reps:
            b = min(100, reps - done)
            X = rng.standard_normal((b, N, T))
            sr = X.mean(2) / X.std(2, ddof=1)
            maxes.append(sr.max(1))
            allsr.append(sr.ravel())
            done += b
        mc = float(np.concatenate(maxes).mean())
        V = float(np.concatenate(allsr).var(ddof=1))
        f = ax.expected_max_sharpe(N, V)
        out[N] = (mc, f, abs(f - mc) / mc)
    sd = math.sqrt(1 / (T - 1))
    m1000 = float(rng.normal(0, sd, (2000, 1000)).max(1).mean())
    f1000 = ax.expected_max_sharpe(1000, sd ** 2)
    out[1000] = (m1000, f1000, abs(f1000 - m1000) / m1000)
    record("T16", **{f"N{N}": {"mc": v[0], "formula": v[1], "rel_err": v[2]} for N, v in out.items()})
    for N, v in out.items():
        assert v[2] < 0.05, (N, v)


def test_T16b_expected_max_vs_exact_order_statistic():
    res = {}
    for N in [10, 100, 1000]:
        exact = integrate.quad(lambda x: x * N * stats.norm.pdf(x) * stats.norm.cdf(x) ** (N - 1), -10, 10,
                               limit=200)[0]
        f = ax.expected_max_sharpe(N, 1.0)
        res[N] = (exact, f, abs(f - exact) / exact)
    record("T16b", **{f"N{N}": {"exact": v[0], "formula": v[1], "rel_err": v[2]} for N, v in res.items()})
    assert res[10][2] < 0.03 and res[100][2] < 0.01 and res[1000][2] < 0.01


def test_T17_effective_trials():
    M = 10
    assert ax.effective_number_of_trials(np.eye(M))["n_eff"] == M
    assert abs(ax.effective_number_of_trials(np.ones((M, M)))["n_eff"] - 1.0) < 1e-12
    C = np.full((M, M), 0.5)
    np.fill_diagonal(C, 1.0)
    v = ax.effective_number_of_trials(C)["n_eff"]
    record("T17", n_eff_rho05_M10=v)
    assert abs(v - 5.5) < 1e-12


def test_T18_min_trl():
    sr, sk, ku = 0.1, -0.5, 5.0
    T = ax.min_track_record_length(sr, 0.0, sk, ku, 0.05)
    psr = ax.probabilistic_sharpe_ratio(sr, T, sk, ku, 0.0)
    record("T18", min_trl=T, psr_at_min_trl=psr)
    assert abs(psr - 0.95) <= 1e-9
    assert ax.min_track_record_length(0.0, 0.1) == float("inf")


def test_T18b_dsr_from_trials_runs():
    rng = np.random.default_rng(181)
    R = rng.standard_normal((500, 20)) * 0.01
    r = ax.deflated_sharpe_from_trials(R)
    assert 0 <= r["dsr"] <= 1 and r["n_trials"] > 1
    record("T18b", dsr_noise=r["dsr"], n_eff=r["n_trials"])


# --------------------------------------------------------------------------------------------- T19 PBO
def _brute_cscv(X, S, purge):
    T, N = X.shape
    bl = T // S
    X = X[T - bl * S:]
    rows_of = [np.arange(b * bl, (b + 1) * bl) for b in range(S)]
    logits = []
    for combo in itertools.combinations(range(S), S // 2):
        tr = set(combo)
        tr_rows = []
        for b in sorted(tr):
            r = rows_of[b]
            if purge:
                if b - 1 >= 0 and (b - 1) not in tr:
                    r = r[purge:]
                if b + 1 < S and (b + 1) not in tr:
                    r = r[:len(r) - purge]
            tr_rows.append(r)
        tr_rows = np.concatenate(tr_rows)
        te_rows = np.concatenate([rows_of[b] for b in range(S) if b not in tr])
        A, B = X[tr_rows], X[te_rows]
        sr_is = A.mean(0) / A.std(0, ddof=1)
        sr_oos = B.mean(0) / B.std(0, ddof=1)
        ns = int(np.argmax(sr_is))
        w = stats.rankdata(sr_oos)[ns] / (N + 1)
        logits.append(math.log(w / (1 - w)))
    logits = np.array(logits)
    return logits, float(np.mean(logits <= 0))


def test_T19a_pbo_vs_bruteforce():
    rng = np.random.default_rng(19)
    X = rng.standard_normal((123, 7))  # 123 is not divisible by 6, so the trim is exercised
    worst = 0.0
    for purge in [0, 2]:
        bl, bp = _brute_cscv(X, 6, purge)
        r = ax.pbo_cscv(X, 6, "sharpe", purge)
        worst = max(worst, float(np.max(np.abs(bl - r["logits"]))))
        assert r["pbo"] == bp
        rc = ax.pbo_cscv(X, 6, lambda A: A.mean(0) / A.std(0, ddof=1), purge)
        assert np.max(np.abs(rc["logits"] - r["logits"])) <= 1e-9
    record("T19a", max_logit_diff=worst)
    assert worst <= 1e-9


def test_T19b_pbo_pure_noise():
    pbos = []
    for seed in range(20):
        X = np.random.default_rng(1000 + seed).standard_normal((1600, 50))
        pbos.append(ax.pbo_cscv(X, 16)["pbo"])
    m = float(np.mean(pbos))
    record("T19b", mean_pbo=m, min=float(np.min(pbos)), max=float(np.max(pbos)), sd=float(np.std(pbos, ddof=1)),
           pbos=[round(v, 4) for v in pbos], n_combinations=12870)
    assert 0.35 <= m <= 0.65


def test_T19c_pbo_skilled():
    X = np.random.default_rng(2000).standard_normal((1600, 50))
    X[:, 17] += 0.2
    r = ax.pbo_cscv(X, 16)
    record("T19c", pbo=r["pbo"], prob_oos_loss=r["prob_oos_loss"], slope=r["slope"])
    assert r["pbo"] <= 0.05


# --------------------------------------------------------------------------------------------- T20 multiple testing
@pytest.mark.skipif(not HAVE_SM, reason="statsmodels missing")
def test_T20_multiple_testing_vs_statsmodels():
    rng = np.random.default_rng(20)
    worst = 0.0
    mism = 0
    for i in range(50):
        m = [1, 5, 20, 100][i % 4]
        p = rng.random(m) ** 2
        if m >= 5:
            p[1] = p[0]  # ties
            p[-1] = 1.0
        for mine_fn, meth in [(lambda q: ax.holm(q, 0.05), "holm"),
                              (lambda q: ax.benjamini_hochberg(q, 0.05, "bh"), "fdr_bh"),
                              (lambda q: ax.benjamini_hochberg(q, 0.05, "by"), "fdr_by")]:
            rj, adj = mine_fn(p)
            srj, sadj, _, _ = multipletests(p, 0.05, method=meth)
            worst = max(worst, float(np.max(np.abs(adj - sadj))))
            mism += int(np.any(rj != srj))
    record("T20", max_adj_diff=worst, reject_mismatches=mism)
    assert worst <= 1e-12 and mism == 0


def test_T20b_fwer_fdr_global_null():
    rng = np.random.default_rng(201)
    reps, m = 4000, 20
    P = rng.random((reps, m))
    holm_any = np.mean([ax.holm(P[i])[0].any() for i in range(reps)])
    bh_any = np.mean([ax.benjamini_hochberg(P[i])[0].any() for i in range(reps)])
    record("T20b", holm_fwer=float(holm_any), bh_fdr=float(bh_any), reps=reps, m=m)
    assert 0.03 <= holm_any <= 0.065 and 0.03 <= bh_any <= 0.065


# --------------------------------------------------------------------------------------------- T21 splitters
def test_T21_walk_forward_and_purged_kfold():
    n, H = 1000, 10
    folds = ax.walk_forward_splits(n, train_size=300, test_size=100, horizon=H, embargo=5)
    t1 = np.arange(n) + H
    for f in folds:
        assert f.train.max() < f.test.min()
        assert np.all(t1[f.train] < f.test.min())  # label windows end before the test starts
        assert np.all(t1[f.test] < n)
        assert f.train.size == 300 - H
    anch = ax.walk_forward_splits(n, 300, 100, horizon=H, anchored=True)
    assert all(f.train.min() == 0 for f in anch)
    kf = ax.purged_kfold_splits(n, 5, horizon=H, embargo=20)
    cover = np.concatenate([f.test for f in kf])
    assert np.array_equal(np.sort(cover), np.arange(n))
    for f in kf:
        s0, s1 = f.test.min(), t1[f.test].max()
        assert not np.any((f.train <= s1) & (t1[f.train] >= s0))
        assert not np.any((f.train > f.test.max()) & (f.train <= f.test.max() + 20))
    rng = np.random.default_rng(21)
    t1r = np.minimum(np.arange(n) + rng.integers(0, 30, n), n - 1)
    kf2 = ax.purged_kfold_splits(n, 4, t1=t1r)
    for f in kf2:
        s0, s1 = f.test.min(), t1r[f.test].max()
        assert not np.any((f.train <= s1) & (t1r[f.train] >= s0))
    record("T21", n_walk_forward_folds=len(folds), train_after_purge=int(folds[0].train.size), kfold=len(kf))


# --------------------------------------------------------------------------------------------- T22 backtest
NQ = ax.SPECS["NQ"]
MKT = NQ.side_cost(0, "market")  # 0.4565 pt
LIM = NQ.side_cost(0, "limit")  # 0.144 pt


def _bars(o, h=None, lo=None, c=None):
    o = np.asarray(o, float)
    return o, (o + 1 if h is None else np.asarray(h, float)), (o - 1 if lo is None else np.asarray(lo, float)), \
        (o + 0.5 if c is None else np.asarray(c, float))


def test_T22_cost_arithmetic():
    assert abs(MKT - ((0.75 + 0.5) * 0.25 + 2.88 / 20)) < 1e-12
    assert abs(LIM - 2.88 / 20) < 1e-12
    rt_ticks = NQ.round_trip_cost() / NQ.tick_size
    assert abs(rt_ticks - 3.652) < 1e-9
    es_rt = ax.SPECS["ES"].round_trip_cost() / 0.25
    assert abs(es_rt - 2.4608) < 1e-9
    low = ax.cost_scenario(NQ, "low")
    st = ax.cost_scenario(NQ, "stress")
    assert abs(low.round_trip_cost() - 2 * LIM) < 1e-12
    assert abs(st.side_cost(0) - ((1.5 + 1.5) * 0.25 + 2.88 / 20)) < 1e-12
    btc = ax.SPECS["BTC"]
    assert abs(btc.round_trip_cost(100000.0) - 0.00125 * 100000.0) < 1e-6
    record("T22_costs", nq_rt_ticks=rt_ticks, es_rt_ticks=es_rt, nq_rt_usd=NQ.round_trip_cost() * NQ.point_value)


def test_T22_horizon_busy_lastbar_equity():
    o, h, lo, c = _bars([100, 101, 102, 103, 104, 105, 106, 107])
    sig = np.zeros(8)
    sig[1] = 1
    sig[2] = 1   # busy
    sig[4] = -1  # entry at open[5] = exit bar of trade 1 -> allowed
    sig[7] = 1   # last bar -> skipped
    r = ax.backtest(o, h, lo, c, sig, NQ, horizon=3)
    t = r.trades
    assert len(t) == 2
    a, b = t.iloc[0], t.iloc[1]
    assert (a.entry_bar, a.exit_bar, a.entry_price, a.exit_price, a.exit_reason) == (2, 5, 102, 105, "horizon")
    assert abs(a.net_pts - (3 - 2 * MKT)) < 1e-12 and a.bars_held == 3
    assert (b.entry_bar, b.exit_bar, b.exit_price, b.exit_reason) == (5, 7, 107.5, "end_of_data")
    assert abs(b.gross_pts - (-2.5)) < 1e-12
    assert r.skipped == {"busy": 1, "last_bar": 1, "blocked": 0}
    assert abs(r.equity[-1] - t.net_ccy.sum()) < 1e-9
    assert abs(r.equity[2] - ((102.5 - 102) - MKT) * 20) < 1e-9  # mark-to-market at bar-2 close
    assert list(r.position) == [0, 0, 1, 1, 1, -1, -1, 0]


def test_T22_stop_target_rules():
    o = [100, 100, 100, 100]
    h = [100.5, 100.5, 102.5, 101]
    lo = [99.5, 99.5, 98.5, 99]
    c = [100, 100, 100, 100]
    sig = np.array([1, 0, 0, 0])
    r = ax.backtest(o, h, lo, c, sig, NQ, stop_dist=1.0, target_dist=2.0)
    t = r.trades.iloc[0]
    assert (t.exit_bar, t.exit_price, t.exit_reason) == (2, 99.0, "stop")
    assert abs(t.cost_pts - 2 * MKT) < 1e-12 and abs(t.r_multiple - (-1 - 2 * MKT)) < 1e-12
    r2 = ax.backtest(o, h, lo, c, sig, NQ, stop_dist=1.0, target_dist=2.0, same_bar="target_first")
    t2 = r2.trades.iloc[0]
    assert (t2.exit_price, t2.exit_reason) == (102.0, "target") and abs(t2.cost_pts - (MKT + LIM)) < 1e-12
    # gap through the stop: bar 2 opens at 97
    r3 = ax.backtest([100, 100, 97, 97], [100.5, 100.5, 97.5, 98], [99.5, 99.5, 96, 96], [100, 100, 97, 97],
                     sig, NQ, stop_dist=1.0, target_dist=2.0)
    t3 = r3.trades.iloc[0]
    assert (t3.exit_bar, t3.exit_price, t3.exit_reason) == (2, 97.0, "stop")
    # gap through the target: bar 2 opens at 103
    r4 = ax.backtest([100, 100, 103, 103], [100.5, 100.5, 104, 104], [99.5, 99.5, 102.5, 102],
                     [100, 100, 103, 103], sig, NQ, stop_dist=1.0, target_dist=2.0)
    t4 = r4.trades.iloc[0]
    assert (t4.exit_price, t4.exit_reason) == (103.0, "target")
    # short target
    r5 = ax.backtest([100, 100, 99, 99], [100.5, 100.5, 99.5, 99], [99.5, 99.5, 97.5, 98], [100, 100, 98.5, 98.5],
                     -sig, NQ, stop_dist=1.0, target_dist=2.0)
    t5 = r5.trades.iloc[0]
    assert (t5.exit_price, t5.exit_reason) == (98.0, "target") and abs(t5.gross_pts - 2.0) < 1e-12
    # an absolute stop already breached at the entry open (short, stop 99 < entry 100)
    sp = np.full(4, np.nan)
    sp[0] = 99.0
    r6 = ax.backtest(o, h, lo, c, -sig, NQ, stop_price=sp)
    t6 = r6.trades.iloc[0]
    assert (t6.exit_bar, t6.exit_price, t6.exit_reason, t6.gross_pts) == (1, 100.0, "stop", 0.0)
    record("T22_rules", ok=True)


def test_T22_forced_exit_and_blocking():
    o, h, lo, c = _bars([100, 101, 102, 103, 104, 105, 106, 107])
    fx = np.zeros(8, bool)
    fx[3] = True
    sig = np.zeros(8)
    sig[0] = 1
    sig[2] = 1  # fill bar 3 is a force-exit bar -> blocked
    r = ax.backtest(o, h, lo, c, sig, NQ, horizon=5, force_exit=fx)
    t = r.trades
    assert len(t) == 1
    assert (t.iloc[0].exit_bar, t.iloc[0].exit_price, t.iloc[0].exit_reason) == (3, 103.5, "forced")
    assert r.skipped["blocked"] == 1 or r.skipped["busy"] == 1
    sig2 = np.zeros(8)
    sig2[2] = 1
    r2 = ax.backtest(o, h, lo, c, sig2, NQ, horizon=5, force_exit=fx)
    assert len(r2.trades) == 0 and r2.skipped["blocked"] == 1


def test_T22_no_lookahead():
    rng = np.random.default_rng(22)
    n = 400
    c = 100 + np.cumsum(rng.standard_normal(n))
    o = np.concatenate([[100], c[:-1]]) + rng.normal(0, 0.1, n)
    h = np.maximum(o, c) + rng.random(n)
    lo = np.minimum(o, c) - rng.random(n)
    sig = np.where(rng.random(n) < 0.1, np.where(rng.random(n) < 0.5, 1, -1), 0)
    base = ax.backtest(o, h, lo, c, sig, NQ, horizon=7, stop_dist=1.5, target_dist=2.5)
    t0 = 250
    o2, h2, l2, c2 = o.copy(), h.copy(), lo.copy(), c.copy()
    shock = rng.normal(0, 5, n - t0)
    o2[t0:] += shock
    c2[t0:] += shock
    h2[t0:] = np.maximum(o2[t0:], c2[t0:]) + 1
    l2[t0:] = np.minimum(o2[t0:], c2[t0:]) - 1
    alt = ax.backtest(o2, h2, l2, c2, sig, NQ, horizon=7, stop_dist=1.5, target_dist=2.5)
    a = base.trades[base.trades.exit_bar < t0].reset_index(drop=True)
    b = alt.trades[alt.trades.exit_bar < t0].reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b)
    assert np.allclose(base.equity[:t0], alt.equity[:t0])
    # every entry is exactly the next open after its signal
    assert np.all(base.trades.entry_price.values == o[base.trades.signal_bar.values + 1])
    record("T22_lookahead", trades_compared=len(a))


# --------------------------------------------------------------------------------------------- T23-T25 labelling
def test_T23_first_passage_hand():
    high = np.array([10, 11, 12, 13, 12, 11], float)
    low = high - 2
    lev = np.full(6, np.nan)
    lev[0] = 12.5
    hit, k = ax.first_passage(high, low, lev, "buy", 3)
    assert hit[0] == 1 and k[0] == 3
    hit2, _ = ax.first_passage(high, low, lev, "buy", 2)
    assert hit2[0] == 0
    lv = np.full(6, np.nan)
    lv[3] = 11.0
    hs, ks = ax.first_passage(high, low, lv, "sell", 3)
    assert hs[3] == 1 and ks[3] == 1
    lv = np.full(6, np.nan)
    lv[4] = 100.0
    hc, _ = ax.first_passage(high, low, lv, "buy", 3)
    assert math.isnan(hc[4])  # censored: window truncated, no hit
    lv[4] = 10.5
    hc2, kc2 = ax.first_passage(high, low, lv, "buy", 3)
    assert hc2[4] == 1 and kc2[4] == 1  # a hit inside the truncated window is still known
    lv = np.full(6, np.nan)
    lv[2] = 12.0  # bar 2's own high is 12 and must not count
    hb, kb = ax.first_passage(high, low, lv, "buy", 3)
    assert kb[2] == 1  # the hit comes from bar 3
    close = high - 1
    lv = np.full(6, np.nan)
    lv[1] = 9.0  # buy-side level below close: invalid
    hr, _ = ax.first_passage(high, low, lv, "buy", 3, ref=close)
    assert math.isnan(hr[1])


def test_T23_first_passage_bruteforce():
    rng = np.random.default_rng(23)
    n, H = 3000, 20
    c = 100 + np.cumsum(rng.standard_normal(n))
    h = c + rng.random(n)
    lo = c - rng.random(n)
    lev_b = c + rng.random(n) * 4
    lev_s = c - rng.random(n) * 4
    hb, kb = ax.first_passage(h, lo, lev_b, "buy", H)
    hs, ks = ax.first_passage(h, lo, lev_s, "sell", H)
    mism = 0
    for t in range(n):
        for side, lev, hh, kk in [("buy", lev_b, hb, kb), ("sell", lev_s, hs, ks)]:
            first = None
            for j in range(1, H + 1):
                if t + j >= n:
                    break
                if (side == "buy" and h[t + j] >= lev[t]) or (side == "sell" and lo[t + j] <= lev[t]):
                    first = j
                    break
            if first is not None:
                exp_h, exp_k = 1.0, float(first)
            elif t + H > n - 1:
                exp_h, exp_k = np.nan, np.nan
            else:
                exp_h, exp_k = 0.0, np.nan
            same = (np.isnan(exp_h) and np.isnan(hh[t])) or exp_h == hh[t]
            same &= (np.isnan(exp_k) and np.isnan(kk[t])) or exp_k == kk[t]
            mism += int(not same)
    record("T23", mismatches=mism, n=n, H=H)
    assert mism == 0


def test_T24_excursion_and_random_walk():
    rng = np.random.default_rng(24)
    n, H = 1_000_000, 50
    steps = rng.standard_normal(n)
    c = np.cumsum(steps)
    o = np.concatenate([[0.0], c[:-1]])
    h = np.maximum(o, c)
    lo = np.minimum(o, c)
    up, dn = ax.forward_excursion(h, lo, c, H)
    # equality with first_passage on a subset
    sub = np.arange(0, n - H - 1, 997)
    for d in [0.5, 3.0, 7.0]:
        hit, _ = ax.first_passage_at(h, lo, sub, c[sub] + d, "buy", H)
        assert np.array_equal(hit, (up[sub] >= d).astype(float))
        hit_s, _ = ax.first_passage_at(h, lo, sub, c[sub] - d, "sell", H)
        assert np.array_equal(hit_s, (dn[sub] >= d).astype(float))
    res = {}
    upf = up[np.isfinite(up)]
    for r in [0.5, 1.0, 1.5, 2.0]:
        b = r * math.sqrt(H)
        emp = float(np.mean(upf >= b))
        theo = 2 * (1 - stats.norm.cdf((b + 0.5826) / math.sqrt(H)))
        res[r] = (emp, theo, abs(emp - theo))
    record("T24", **{f"r{r}": {"empirical": v[0], "siegmund": v[1], "abs_diff": v[2]} for r, v in res.items()})
    for v in res.values():
        assert v[2] <= 0.02


def test_T25_distance_matched_baseline():
    rng = np.random.default_rng(25)
    n, H = 20000, 20
    c = 100 + np.cumsum(rng.standard_normal(n))
    o = np.concatenate([[100], c[:-1]])
    h = np.maximum(o, c) + rng.random(n) * 0.5
    lo = np.minimum(o, c) - rng.random(n) * 0.5
    sc = ax.atr(h, lo, c, 14)
    ev_bars = rng.integers(100, n - 100, 200)
    ev_d = rng.uniform(0.5, 3.0, 200)
    up, _ = ax.forward_excursion(h, lo, c, H, sc)
    elig = np.isfinite(up)
    res = {}
    for n_draws in [400, 4000]:
        df = ax.distance_matched_random_levels(h, lo, c, sc, ev_bars, ev_d, "buy", H, n_draws=n_draws,
                                               eligible=elig, rng=rng)
        dist = (df.level.values - c[df.bar.values]) / sc[df.bar.values]
        assert np.max(np.abs(dist - df.d.values)) <= 1e-9
        assert np.array_equal(df.hit.values, (up[df.bar.values] >= df.d.values).astype(float))
        rate = df.groupby("event").hit.mean().values
        p0 = np.array([np.mean(up[elig] >= d) for d in ev_d])
        res[n_draws] = (float(np.mean(np.abs(rate - p0))), float(np.mean(rate - p0)))
    record("T25", mad_400=res[400][0], bias_400=res[400][1], mad_4000=res[4000][0], bias_4000=res[4000][1])
    assert res[4000][0] <= 0.01
    assert abs(res[400][1]) <= 0.005
    hr = ax.hit_rate_by_distance(h, lo, c, sc, H, [1.0], "buy", eligible=elig)
    assert abs(hr.p0.iloc[0] - np.mean(up[elig] >= 1.0)) < 1e-12


def test_T26_atr_wilder_loop():
    rng = np.random.default_rng(26)
    n = 500
    c = 100 + np.cumsum(rng.standard_normal(n))
    h = c + rng.random(n)
    lo = c - rng.random(n)
    a = ax.atr(h, lo, c, 14)
    tr = [h[0] - lo[0]] + [max(h[i] - lo[i], abs(h[i] - c[i - 1]), abs(lo[i] - c[i - 1])) for i in range(1, n)]
    ref = [np.nan] * 13 + [float(np.mean(tr[:14]))]
    for i in range(14, n):
        ref.append(ref[-1] + (tr[i] - ref[-1]) / 14)
    ref = np.array(ref)
    assert np.all(np.isnan(a[:13]))
    d = float(np.nanmax(np.abs(a - ref)))
    record("T26", max_abs_diff=d)
    assert d <= 1e-9


# =============================================================================================================
# Post-resume additions: pre-registered in E5_statslib.md section 1.6 BEFORE they were run.
# T22h and T10b are regression tests for code-review fixes F1-F3. T27-T36 test functions that had no direct test.
# =============================================================================================================
def test_T22h_absolute_target_reached_at_entry_open():
    o = [100.0, 100.0, 100.0, 100.0]
    h = [100.5, 101.0, 101.0, 101.0]
    lo = [99.5, 99.0, 99.0, 99.0]
    c = [100.0, 100.0, 100.0, 100.0]
    tgt = np.full(4, np.nan)
    tgt[0] = 99.5  # long target below the entry open of 100
    r = ax.backtest(o, h, lo, c, np.array([1, 0, 0, 0]), NQ, target_price=tgt)
    t = r.trades.iloc[0]
    assert (t.entry_bar, t.exit_bar, t.exit_price, t.exit_reason, t.gross_pts) == (1, 1, 100.0, "target", 0.0)
    assert abs(t.cost_pts - (MKT + LIM)) < 1e-12 and t.mfe_pts == 0.0 and t.mae_pts == 0.0
    tgt[0] = 100.5  # short target above the entry open
    r2 = ax.backtest(o, h, lo, c, np.array([-1, 0, 0, 0]), NQ, target_price=tgt)
    t2 = r2.trades.iloc[0]
    assert (t2.exit_bar, t2.exit_price, t2.exit_reason, t2.gross_pts) == (1, 100.0, "target", 0.0)
    assert abs(t2.cost_pts - (MKT + LIM)) < 1e-12 and t2.mfe_pts == 0.0 and t2.mae_pts == 0.0
    # the existing absolute-stop-at-open rule now also reports zero excursions (F2)
    sp = np.full(4, np.nan)
    sp[0] = 100.5  # long stop above the entry open
    t3 = ax.backtest(o, h, lo, c, np.array([1, 0, 0, 0]), NQ, stop_price=sp).trades.iloc[0]
    assert (t3.exit_bar, t3.exit_price, t3.exit_reason, t3.mfe_pts, t3.mae_pts) == (1, 100.0, "stop", 0.0, 0.0)
    assert abs(r.equity[-1] - r.trades.net_ccy.sum()) < 1e-9
    record("T22h", long_exit=float(t.exit_price), short_exit=float(t2.exit_price), cost=float(t.cost_pts))


def test_T10b_quantile_bins_constant_forecast():
    rng = np.random.default_rng(101)
    y = (rng.random(500) < 0.3).astype(float)
    p = np.full(500, 0.3)
    t = ax.reliability_table(p, y, 10, "quantile")
    d = ax.brier_decomposition(p, y, 10, "quantile")
    e = ax.expected_calibration_error(p, y, 10, "quantile")
    record("T10b", n_bins=len(t), residual=d["identity_residual"], ece=e["ece"])
    assert len(t) == 1 and int(t.n.iloc[0]) == 500 and d["n_bins_used"] == 1
    assert abs(d["identity_residual"]) <= 1e-12


def test_T27_binomial_test_exact():
    two = ax.binomial_test(7, 10, 0.5)
    gt = ax.binomial_test(7, 10, 0.5, "greater")
    lt = ax.binomial_test(7, 10, 0.5, "less")
    record("T27", two_sided=two, greater=gt, less=lt)
    assert abs(two - 352 / 1024) <= 1e-12 and abs(gt - 176 / 1024) <= 1e-12 and abs(lt - 968 / 1024) <= 1e-12


def test_T28_moving_block_indices():
    n, b = 1000, 7
    idx = ax.moving_block_bootstrap_indices(n, b, 200, rng=28)
    assert idx.shape == (200, n)
    ok = True
    for j in range(0, n, b):
        w = min(b, n - j)
        blk = idx[:, j:j + w]
        ok &= bool(np.all(blk == blk[:, [0]] + np.arange(w)))  # contiguous, no modulo wrap
        ok &= bool(np.all((blk[:, 0] >= 0) & (blk[:, 0] <= n - b)))
    record("T28", contiguous_no_wrap=ok, max_index=int(idx.max()))
    assert ok and idx.max() <= n - 1


def test_T29_bootstrap_mean_test():
    rng = np.random.default_rng(29)
    x = ar1(300, 0.5, rng) + 0.2
    r = ax.bootstrap_mean_test(x, mu0=float(x.mean()), n_boot=499, rng=1)
    assert r["p_value"] == 1.0
    reps, n, B = 400, 500, 499
    rej = {"stationary": 0, "iid": 0}
    for _ in range(reps):
        x = ar1(n, 0.5, rng)
        for m in rej:
            rej[m] += ax.bootstrap_mean_test(x, 0.0, n_boot=B, method=m, rng=rng)["p_value"] <= 0.05
    size = {m: rej[m] / reps for m in rej}
    record("T29", size_stationary=size["stationary"], size_iid=size["iid"], reps=reps, n=n, B=B,
           mc_se=math.sqrt(0.05 * 0.95 / reps))
    assert 0.02 <= size["stationary"] <= 0.11
    assert size["iid"] >= 0.15


@pytest.mark.skipif(not HAVE_SM, reason="statsmodels missing")
def test_T30_hac_mean_test():
    rng = np.random.default_rng(30)
    x = ar1(800, 0.4, rng) + 0.05
    mu0, L = 0.02, 5
    r = ax.hac_mean_test(x, mu0, lags=L)
    manual = (x.mean() - mu0) / math.sqrt(ax.newey_west_lrv(x, L) / x.size)
    res = sm.OLS(x - mu0, np.ones_like(x)).fit(cov_type="HAC", cov_kwds={"maxlags": L, "use_correction": False})
    rel = abs(r["t"] - float(res.tvalues[0])) / abs(float(res.tvalues[0]))
    record("T30", t=r["t"], manual=manual, statsmodels_t=float(res.tvalues[0]), rel_diff=rel)
    assert abs(r["t"] - manual) <= 1e-12
    assert rel <= 1e-10


def test_T31_andrews_lags():
    rng = np.random.default_rng(31)
    x = ar1(10_000, 0.5, rng)
    a = x - x.mean()
    rho = float(np.dot(a[1:], a[:-1]) / np.dot(a, a))
    alpha = 4 * rho ** 2 / ((1 - rho) ** 2 * (1 + rho) ** 2)
    manual = int(math.floor(1.1447 * (alpha * x.size) ** (1 / 3)))
    got = ax.andrews_lags(x)
    pop_alpha = 4 * 0.25 / ((0.5 ** 2) * (1.5 ** 2))
    pop = int(math.floor(1.1447 * (pop_alpha * x.size) ** (1 / 3)))
    record("T31", lags=got, manual=manual, population=pop, sample_rho=rho)
    assert got == manual
    assert pop == 29 and abs(got - pop) <= 2


def test_T32_brier_skill_score():
    rng = np.random.default_rng(32)
    p = np.round(rng.random(4000), 1)
    y = (rng.random(4000) < np.clip(0.1 + 0.8 * p, 0, 1)).astype(float)
    assert abs(ax.brier_skill_score(p, y, p)) <= 1e-12
    assert abs(ax.brier_skill_score(y, y, 0.5) - 1.0) <= 1e-12
    bss = ax.brier_skill_score(p, y, float(y.mean()))
    d = ax.brier_decomposition(p, y, strategy="unique")
    ident = (d["resolution"] - d["reliability"]) / d["uncertainty"]
    record("T32", bss=bss, murphy_identity=ident, abs_diff=abs(bss - ident))
    assert abs(bss - ident) <= 1e-12


def _mc_sr_sd(gen, reps, T, rng):
    out = []
    done = 0
    while done < reps:
        b = min(2000, reps - done)
        X = gen(rng, (b, T))
        out.append(X.mean(1) / X.std(1, ddof=1))
        done += b
    return float(np.concatenate(out).std(ddof=1))


def test_T33_sharpe_se_mc():
    rng = np.random.default_rng(33)
    reps, T, sr = 20_000, 1000, 0.1
    sd_norm = _mc_sr_sd(lambda g, s: sr + g.standard_normal(s), reps, T, rng)
    sd_exp = _mc_sr_sd(lambda g, s: g.exponential(1.0, s) - 1.0 + sr, reps, T, rng)
    f_norm = ax.sharpe_se(sr, T, 0.0, 3.0)
    f_exp = ax.sharpe_se(sr, T, 2.0, 9.0)
    e_n, e_e = abs(f_norm - sd_norm) / sd_norm, abs(f_exp - sd_exp) / sd_exp
    record("T33", normal={"mc_sd": sd_norm, "formula": f_norm, "rel_err": e_n},
           exponential={"mc_sd": sd_exp, "formula": f_exp, "rel_err": e_e}, reps=reps, T=T)
    assert e_n < 0.03 and e_e < 0.03


def test_T34_psr_from_returns_and_moments():
    rng = np.random.default_rng(34)
    r = rng.exponential(1.0, 2000) - 0.9
    out = ax.psr_from_returns(r, 0.02)
    sk = float(stats.skew(r, bias=True))
    ku = float(stats.kurtosis(r, fisher=False, bias=True))
    ref = ax.probabilistic_sharpe_ratio(r.mean() / r.std(ddof=1), r.size, sk, ku, 0.02)
    assert abs(out["psr"] - ref) <= 1e-12 and abs(out["skew"] - sk) <= 1e-12 and abs(out["kurt"] - ku) <= 1e-12
    s, k = ax.sample_skew_kurt(rng.standard_normal(1_000_000))
    record("T34", psr=out["psr"], normal_skew=s, normal_kurt=k)
    assert abs(s) <= 0.02 and abs(k - 3.0) <= 0.03


def test_T35_drawdown_and_trade_summary():
    assert ax.max_drawdown([1, 3, 2, 5, 1, 4]) == 4.0
    assert ax.max_drawdown([-2, 1]) == 2.0
    assert ax.max_drawdown([]) == 0.0
    net = np.array([2.0, -1.0, 3.0, -2.0])
    tr = pd.DataFrame({"net_pts": net, "gross_pts": net + 0.5, "cost_pts": 0.5, "net_ccy": net * 20, "side": [1, -1, 1, 1],
                       "bars_held": [3, 3, 3, 3], "exit_reason": ["horizon"] * 4})
    s = ax.trade_summary(tr, np.cumsum(net * 20))
    record("T35", win_rate=s["win_rate"], profit_factor=s["profit_factor"], mdd=s["max_drawdown_ccy"])
    assert s["n"] == 4 and s["win_rate"] == 0.5 and abs(s["profit_factor"] - 5 / 3) < 1e-15
    assert s["mean_net_pts"] == 0.5 and s["win_ci"] == ax.wilson_ci(2, 4)
    assert s["n_long"] == 3 and s["n_short"] == 1 and s["max_drawdown_ccy"] == 40.0


def test_T36_backtest_df():
    rng = np.random.default_rng(36)
    n = 300
    c = 100 + np.cumsum(rng.standard_normal(n))
    o = np.concatenate([[100], c[:-1]])
    df = pd.DataFrame({"ts": pd.date_range("2025-01-01", periods=n, freq="h"), "open": o,
                       "high": np.maximum(o, c) + 0.5, "low": np.minimum(o, c) - 0.5, "close": c})
    sig = np.where(rng.random(n) < 0.1, 1, 0)
    a = ax.backtest(df.open.values, df.high.values, df.low.values, df.close.values, sig, NQ, horizon=5)
    b = ax.backtest_df(df, sig, NQ, horizon=5)
    pd.testing.assert_frame_equal(a.trades, b.trades.drop(columns=["entry_time", "exit_time"]))
    assert np.all(b.trades.entry_time.values == df.ts.values[b.trades.entry_bar.values])
    record("T36", trades=len(b.trades))
