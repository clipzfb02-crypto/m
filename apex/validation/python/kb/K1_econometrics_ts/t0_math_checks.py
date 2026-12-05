"""T0: numeric verification of the formulas used in the knowledge-base documents."""
import warnings
import numpy as np
from scipy import optimize, stats
from arch import arch_model
from statsmodels.tsa.stattools import adfuller, kpss
from statsmodels.stats.diagnostic import acorr_ljungbox
import sys
import kbdata as K

warnings.filterwarnings("ignore")
# Modes (added 2026-11-30 after the run under heavy machine load stalled in item 4):
#   all   = the original single run;  basic = items 1-3;  adf = item 4 ADF part (n=6000 with 100 sims);
#   rest  = KPSS part of item 4 and items 5-7.  Separate modes use separate seeds, so their simulation noise differs.
MODE = sys.argv[1] if len(sys.argv) > 1 else "all"
rng = np.random.default_rng({"all": 2026, "basic": 2026, "adf": 2027, "rest": 2028}[MODE])
out = open(f"{K.OUT}/t0_math_checks{'' if MODE == 'all' else '_' + MODE}.txt", "w")


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + "\n")
    out.flush()


def sim_garch(n, w, a, b, nu=None):
    h = w / (1 - a - b)
    e = np.empty(n)
    for t in range(n):
        z = rng.standard_normal() if nu is None else rng.standard_t(nu) / np.sqrt(nu / (nu - 2))
        e[t] = np.sqrt(h) * z
        h = w + a * e[t] ** 2 + b * h
    return e


if MODE in ("all", "basic"):
    # 1. GARCH(1,1) term structure E_t[s2_{t+k}] = Vbar + phi^{k-1}(s2_{t+1} - Vbar) vs arch analytic forecast
    e = sim_garch(5000, 0.05, 0.08, 0.90)
    r = arch_model(e, mean="Zero", vol="GARCH", p=1, q=1).fit(disp="off")
    w, a, b = r.params["omega"], r.params["alpha[1]"], r.params["beta[1]"]
    f = r.forecast(horizon=30, reindex=False).variance.values[-1]
    phi = a + b
    V = w / (1 - phi)
    mine = V + phi ** np.arange(30) * (f[0] - V)
    P(f"1. GARCH term structure: max |formula - arch| / arch = {np.max(np.abs(mine - f) / f):.2e}; "
      f"phi={phi:.4f}, half-life={np.log(.5) / np.log(phi):.1f} bars; cumulative 30-step / (30*s2_1) = {f.sum() / (30 * f[0]):.3f}")

    # 2. EWMA conventions
    for lam in (0.94, 0.97):
        span = 2 / (1 - lam) - 1
        rma = 1 / (1 - lam)
        hl = np.log(0.5) / np.log(lam)
        P(f"2. EWMA lambda={lam}: alpha={1 - lam:.3f}; ta.ema length = 2/(1-lambda)-1 = {span:.2f}; "
          f"ta.rma length = 1/(1-lambda) = {rma:.2f}; half-life = {hl:.2f} bars; centre of mass = {lam / (1 - lam):.2f}")
    P("   ta.rma(14) (Wilder ATR) <=> lambda = 1 - 1/14 = 0.9286, half-life 9.4 bars; ta.ema(20) <=> lambda = 0.9048")

    # 3. QLIKE-optimal scale: argmin_c sum ln(c F) + RV/(c F) = mean(RV/F)
    F = np.exp(rng.normal(0, 0.5, 2000))
    RV = F * rng.chisquare(3, 2000) / 3 * 1.7
    obj = lambda c: np.mean(np.log(c * F) + RV / (c * F))
    c_num = optimize.minimize_scalar(obj, bounds=(0.01, 10), method="bounded").x
    P(f"3. QLIKE optimal scale: numeric {c_num:.5f} vs closed form mean(RV/F) {np.mean(RV / F):.5f}")

# 4. ADF size and power; KPSS size
def rate(fn, sims):
    return np.mean([fn() for _ in range(sims)])


if MODE in ("all", "adf"):
    for n in (1000, 6000) if MODE == "all" else (6000,):
        SIMS = 300 if (MODE == "all" or n == 1000) else 100
        size = rate(lambda: adfuller(np.cumsum(rng.standard_normal(n)), regression="c", autolag="AIC")[1] < 0.05, SIMS)
        def ar(phi_):
            x = np.empty(n); x[0] = 0
            eps = rng.standard_normal(n)
            for t in range(1, n):
                x[t] = phi_ * x[t - 1] + eps[t]
            return x
        p99 = rate(lambda: adfuller(ar(0.99), regression="c", autolag="AIC")[1] < 0.05, SIMS)
        p999 = rate(lambda: adfuller(ar(0.999), regression="c", autolag="AIC")[1] < 0.05, SIMS)
        P(f"4. ADF n={n}: size under random walk {size:.3f}; power vs AR phi=0.99 {p99:.3f}; vs phi=0.999 {p999:.3f}")
if MODE in ("all", "rest"):
    for n in (1000, 6000):
        ks = rate(lambda: kpss(rng.standard_normal(n), regression="c", nlags="auto")[1] < 0.05, 300)
        kg = rate(lambda: kpss(sim_garch(n, 0.02, 0.08, 0.90, 5), regression="c", nlags="auto")[1] < 0.05, 200)
        krw = rate(lambda: kpss(np.cumsum(rng.standard_normal(n)), regression="c", nlags="auto")[1] < 0.05, 200)
        P(f"   KPSS n={n}: size iid {ks:.3f}; size stationary GARCH(0.08,0.90,t5) {kg:.3f}; power vs random walk {krw:.3f}")

    # 5. Ljung-Box vs robust Q* under GARCH (no linear autocorrelation)
    n, sims = 6000, 300
    rej_lb, rej_q = 0, 0
    for _ in range(sims):
        x = sim_garch(n, 0.02, 0.10, 0.88, 4)
        x = x - x.mean()
        p_lb = acorr_ljungbox(x, lags=[20])["lb_pvalue"].iloc[0]
        den = x @ x
        q = 0.0
        for k in range(1, 21):
            aa, bb = x[k:], x[:-k]
            rho = aa @ bb / den
            se = np.sqrt(np.sum(aa * aa * bb * bb)) / den
            q += (rho / se) ** 2
        rej_lb += p_lb < 0.05
        rej_q += (1 - stats.chi2.cdf(q, 20)) < 0.05
    P(f"5. Under GARCH(1,1) a=0.10 b=0.88 t4 (no linear autocorrelation), n={n}, {sims} sims, 5% nominal: "
      f"Ljung-Box(20) rejects {rej_lb / sims:.3f}; robust Q*(20) rejects {rej_q / sims:.3f}")

    # 6. Persistence of a fit when a deterministic intraday pattern is ignored (seasonality misspecification).
    #    2026-11-30: replicated over 20 paths (the first version used one path); medians reported.
    n = 24 * 250
    hr = np.arange(n) % 24
    s = 1 + 3.0 * np.exp(-0.5 * ((hr - 15) / 1.5) ** 2)       # a cash-open type spike
    raw_f, ds_f = [], []
    for _ in range(20):
        e = sim_garch(n, 0.02, 0.05, 0.90, 5) * np.sqrt(s / s.mean())
        rr = arch_model(e / e.std(), mean="Zero", vol="GARCH", p=1, q=1, dist="t").fit(disp="off")
        ed = e / np.sqrt(s / s.mean())
        rd = arch_model(ed / ed.std(), mean="Zero", vol="GARCH", p=1, q=1, dist="t").fit(disp="off")
        raw_f.append((rr.params["alpha[1]"], rr.params["beta[1]"]))
        ds_f.append((rd.params["alpha[1]"], rd.params["beta[1]"]))
    raw_f, ds_f = np.array(raw_f), np.array(ds_f)
    P(f"6. Simulated GARCH(a=0.05, b=0.90, sum 0.95, t5) x deterministic intraday spike (peak/trough variance 4x), n={n}, "
      f"20 paths, medians: fitted on raw alpha={np.median(raw_f[:, 0]):.3f} beta={np.median(raw_f[:, 1]):.3f} "
      f"(sum {np.median(raw_f.sum(1)):.3f}, range {raw_f.sum(1).min():.3f}-{raw_f.sum(1).max():.3f}); "
      f"on deseasonalised alpha={np.median(ds_f[:, 0]):.3f} beta={np.median(ds_f[:, 1]):.3f} "
      f"(sum {np.median(ds_f.sum(1)):.3f}, range {ds_f.sum(1).min():.3f}-{ds_f.sum(1).max():.3f})")

    # 7. Overlapping-horizon autocorrelation: DW of OLS residuals when target = H-bar sum of iid returns
    H = 12
    x = rng.standard_normal(20000)
    y = np.convolve(x, np.ones(H), "valid")[1:]
    u = y - y.mean()
    P(f"7. Overlapping {H}-bar sums of iid returns: lag-1 autocorrelation = {np.corrcoef(u[1:], u[:-1])[0, 1]:.3f} "
      f"(theory (H-1)/H = {(H - 1) / H:.3f}); DW = {np.sum(np.diff(u) ** 2) / np.sum(u ** 2):.3f} (theory 2/H = {2 / H:.3f})")
out.close()
