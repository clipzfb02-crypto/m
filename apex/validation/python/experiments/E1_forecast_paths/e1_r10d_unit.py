"""E1 · R10 fourth pass. Adversarial unit tests of the statistics helpers in e1_eval.py.
Usage: python3 -I e1_r10d_unit.py   (exit code 0 = all pass; prints one line per test)

Each helper is checked against an independent reference or a property that must hold:
  holm / bh  : brute-force reference on random p-values with ties and NaNs; monotonicity; bounds.
  wilson     : scipy.stats.binomtest(...).proportion_ci(method='wilson'); edge cases k=0, k=n, n=0.
  nw_var     : direct double-sum formula with Bartlett weights; L=0 equals the population variance.
  dm_test    : sign convention (a clearly better method gets a small p, a clearly worse one p near 1);
               n < 3H returns NaN; the HLN factor matches its formula.
  cbb_ratio  : ratio of two identical series has a degenerate CI at 1; a constant scale factor is
               recovered exactly; the circular wrap never indexes past the padded array.
  dsr        : closed form of Bailey & Lopez de Prado (2014) recomputed by hand; DSR falls as the
               number of trials or their SR dispersion rises.
No E1 output is read or written.
"""
import os, sys, math
import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e1_eval as E  # noqa: E402

rng = np.random.default_rng(7)
FAIL = []


def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name + (f'  [{info}]' if info else ''))
    if not ok:
        FAIL.append(name)


def holm_ref(p):
    p = np.asarray(p, float)
    out = np.full(len(p), np.nan)
    ok = np.where(~np.isnan(p))[0]
    m = len(ok)
    for i in ok:
        # adjusted p_i = max over j with p_j <= p_i (in the sorted order) of min(1, (m - rank_j) p_j)
        order = ok[np.argsort(p[ok], kind='stable')]
        r_i = int(np.where(order == i)[0][0])
        out[i] = max(min(1.0, (m - r) * p[order[r]]) for r in range(r_i + 1))
    return out


def bh_ref(p):
    p = np.asarray(p, float)
    out = np.full(len(p), np.nan)
    ok = np.where(~np.isnan(p))[0]
    m = len(ok)
    order = ok[np.argsort(p[ok], kind='stable')]
    for r, i in enumerate(order):
        out[i] = min(1.0, min(p[order[s]] * m / (s + 1) for s in range(r, m)))
    return out


# ---------------------------------------------------------------- holm / bh
worst_h = worst_b = 0.0
mono_ok = bound_ok = True
for rep in range(300):
    m = int(rng.integers(1, 40))
    p = rng.choice(np.r_[rng.uniform(0, 1, m), [0.01, 0.01, 0.5, 0.0, 1.0]], m)
    p[rng.uniform(size=m) < 0.15] = np.nan
    h, b = E.holm(p), E.bh(p)
    worst_h = max(worst_h, np.nanmax(np.abs(h - holm_ref(p))) if np.any(~np.isnan(p)) else 0)
    worst_b = max(worst_b, np.nanmax(np.abs(b - bh_ref(p))) if np.any(~np.isnan(p)) else 0)
    ok = ~np.isnan(p)
    if ok.sum() > 1:
        o = np.argsort(p[ok], kind='stable')
        mono_ok &= bool(np.all(np.diff(h[ok][o]) >= -1e-15) and np.all(np.diff(b[ok][o]) >= -1e-15))
    bound_ok &= bool(np.all(h[ok] >= p[ok] - 1e-15) and np.all(h[ok] <= 1) and np.all(b[ok] >= p[ok] - 1e-15)
                     and np.all(b[ok] <= h[ok] + 1e-15) and np.all(np.isnan(h[~ok])) and np.all(np.isnan(b[~ok])))
check('holm matches brute-force reference (300 random sets, ties, NaNs)', worst_h < 1e-12, f'max diff {worst_h:.1e}')
check('bh matches brute-force reference', worst_b < 1e-12, f'max diff {worst_b:.1e}')
check('holm/bh monotone in p', mono_ok)
check('p <= bh <= holm <= 1, NaN preserved', bound_ok)

# ---------------------------------------------------------------- wilson
worst = 0.0
for n in (1, 5, 39, 633, 5000):
    for k in sorted({0, 1, n // 3, n // 2, n - 1, n}):
        if k < 0 or k > n:
            continue
        _, lo, hi = E.wilson(k, n)
        ci = stats.binomtest(k, n).proportion_ci(confidence_level=0.95, method='wilson')
        worst = max(worst, abs(lo - ci.low), abs(hi - ci.high))
check('wilson matches scipy binomtest wilson CI (k = 0..n)', worst < 1e-6, f'max diff {worst:.1e}')
check('wilson(29, 39) = [0.589, 0.854] (report section 5)',
      abs(E.wilson(29, 39)[1] - 0.589) < 5e-4 and abs(E.wilson(29, 39)[2] - 0.854) < 5e-4,
      f'{E.wilson(29, 39)[1]:.4f}, {E.wilson(29, 39)[2]:.4f}')
check('wilson(0, 0) is NaN', all(np.isnan(E.wilson(0, 0))))

# ---------------------------------------------------------------- nw_var
worst = 0.0
for rep in range(50):
    n = int(rng.integers(20, 400))
    L = int(rng.integers(0, 60))
    d = rng.standard_t(3, n).cumsum() * 0.1 + rng.normal(size=n)
    u = d - d.mean()
    ref = sum((1 - abs(l) / (L + 1)) * np.dot(u[abs(l):], u[:n - abs(l)]) / n
              for l in range(-min(L, n - 1), min(L, n - 1) + 1))
    worst = max(worst, abs(E.nw_var(d, L) - ref) / abs(ref))
check('nw_var equals direct Bartlett double sum', worst < 1e-10, f'max rel diff {worst:.1e}')
d = rng.normal(size=500)
check('nw_var(L=0) = population variance', abs(E.nw_var(d, 0) - d.var()) < 1e-12)

# ---------------------------------------------------------------- dm_test
H = 20
n = 2000
base = rng.normal(size=n + H).cumsum()
Y = base[H:] - base[:-H]
better = np.abs(0.5 * Y) - np.abs(Y)          # method loss - rw loss < 0: method better
worse = np.abs(1.5 * Y) - np.abs(Y)
p_b, p_w = E.dm_test(better, H)[1], E.dm_test(worse, H)[1]
check('dm_test: clearly better method gives p < 0.001', p_b < 1e-3, f'p={p_b:.2e}')
check('dm_test: clearly worse method gives p > 0.999', p_w > 0.999, f'p={p_w:.6f}')
check('dm_test: n < 3H gives NaN', np.isnan(E.dm_test(better[:3 * H - 1], H)[1]))
dm_raw = better.mean() / math.sqrt(E.nw_var(better, H) / n)
hln = math.sqrt((n + 1 - 2 * H + H * (H - 1) / n) / n)
check('dm_test statistic = raw DM x HLN factor', abs(E.dm_test(better, H)[0] - dm_raw * hln) < 1e-10)

# ---------------------------------------------------------------- cbb_ratio
a = np.abs(rng.normal(size=777))
lo, hi = E.cbb_ratio(a, a, 40)
check('cbb_ratio(a, a) is exactly [1, 1]', abs(lo - 1) < 1e-12 and abs(hi - 1) < 1e-12, f'{lo}, {hi}')
lo, hi = E.cbb_ratio(1.37 * a, a, 40)
check('cbb_ratio(c*a, a) is exactly [c, c]', abs(lo - 1.37) < 1e-12 and abs(hi - 1.37) < 1e-12)
lo, hi = E.cbb_ratio(a[:10], a[:10], 500)     # L clipped to n//4; wrap must stay in range
check('cbb_ratio with L > n is clipped and stays in range', abs(lo - 1) < 1e-12)

# ---------------------------------------------------------------- dsr
trials = rng.normal(0.0, 0.1, 33)
sr, T, sk, ku = 0.25, 200, -0.3, 4.5
got, sr0 = E.dsr(sr, T, sk, ku, trials)
g = 0.5772156649
sr0_ref = trials.std(ddof=1) * ((1 - g) * stats.norm.ppf(1 - 1 / 33) + g * stats.norm.ppf(1 - 1 / (33 * math.e)))
ref = stats.norm.cdf((sr - sr0_ref) * math.sqrt(T - 1) / math.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2))
check('dsr matches the closed form (non-excess kurtosis)', abs(got - ref) < 1e-12 and abs(sr0 - sr0_ref) < 1e-12,
      f'{got:.6f} vs {ref:.6f}')
more = E.dsr(sr, T, sk, ku, rng.normal(0.0, 0.1, 330))[0]
wider = E.dsr(sr, T, sk, ku, trials * 2)[0]
check('dsr falls with more trials and with wider trial dispersion', more < got and wider < got,
      f'{got:.3f} -> {more:.3f} (330 trials), {wider:.3f} (2x dispersion)')

print('ALL PASS' if not FAIL else f'{len(FAIL)} FAILED: {FAIL}')
sys.exit(1 if FAIL else 0)
