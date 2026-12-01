"""T0: synthetic/unit checks for the K4 asset-class mathematics (see PREREG.md T0)."""
import numpy as np
import pandas as pd
from k4lib import atr, write

lines = []
ok_all = True


def check(name, ok, detail):
    global ok_all
    ok_all &= bool(ok)
    lines.append(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")


rng = np.random.default_rng(42)
n = 5000
px = 100 + np.cumsum(rng.normal(0, 0.2, n))
px = np.round(px / 0.01) * 0.01
o = np.r_[px[0], px[:-1]]
h = np.maximum(o, px) + np.abs(rng.normal(0, 0.1, n))
lo = np.minimum(o, px) - np.abs(rng.normal(0, 0.1, n))
df = pd.DataFrame({"open": o, "high": h, "low": lo, "close": px})

# 1) G invariance under rescaling price and tick by c; fixed-point threshold not invariant
tick = 0.01
G1 = np.nanmedian(atr(df) / tick)
c = 37.0
df2 = df * c
G2 = np.nanmedian(atr(df2) / (tick * c))
check("G invariant to price/tick rescale", abs(G1 - G2) / G1 < 1e-9, f"G={G1:.4f} vs {G2:.4f}")
thr = 0.5   # a fixed 0.5-point threshold
e1 = np.mean(np.abs(np.diff(df.close)) > thr)
e2 = np.mean(np.abs(np.diff(df2.close)) > thr)
check("fixed-point threshold NOT invariant", abs(e1 - e2) > 0.2, f"exceedance {e1:.3f} -> {e2:.3f} after x{c}")

# 2) cost of carry exact vs linear
worst = 0.0
for rq in np.linspace(-0.02, 0.05, 29):
    for T in np.linspace(0, 0.25, 26):
        ex = np.exp(rq * T)
        lin = 1 + rq * T
        worst = max(worst, abs(ex - lin))
check("carry linearisation error < 0.05% of S (|r-q|<=5%, T<=0.25y)", worst < 5e-4, f"max error {worst*1e4:.2f} bp of S")

# 3) funding annualisation: f = 1 bp per 8 h
f = 1e-4
simple = 3 * 365 * f
comp = (1 + f) ** (3 * 365) - 1
check("funding 1bp/8h -> 10.95% simple p.a.", abs(simple - 0.1095) < 1e-12, f"simple {simple:.4%}, compounded {comp:.4%}")

# 4) roll yield sign: spot flat, curve backwardated F2 < F1: buy F2 later... use a decaying basis model
S = 100.0
F_back = 98.0          # backwardation: futures below spot; converges up to S at expiry
F_cont = 102.0         # contango: futures above spot; converges down to S
ry_back = S - F_back   # long P&L from convergence with spot unchanged
ry_cont = S - F_cont
check("roll yield sign", ry_back > 0 and ry_cont < 0, f"backwardation +{ry_back}, contango {ry_cont}")

# 5) square-root time scaling of ATR on a Gaussian random walk
r = rng.normal(0, 1, 400_000)
p = np.cumsum(r) + 1e4
med = {}
for k in [1, 2, 4, 8, 16, 48]:
    m = len(p) // k
    blk = p[: m * k].reshape(m, k)
    op = np.r_[p[0], blk[:-1, -1]]
    d = pd.DataFrame({"open": op, "high": np.maximum(blk.max(1), op), "low": np.minimum(blk.min(1), op), "close": blk[:, -1]})
    med[k] = np.nanmedian(atr(d))
ks = np.array(list(med))
sl = np.polyfit(np.log(ks), np.log([med[k] for k in ks]), 1)[0]
check("ATR scales ~ k^0.5 on a random walk (aggregation)", 0.47 <= sl <= 0.53,
      f"slope {sl:.3f}; ATR(k)/ATR(1): " + ", ".join(f"{k}:{med[k]/med[1]:.2f}" for k in ks))
# note: aggregated range includes intrabar extremes; ratio at k=1 is a TR of a 1-step bar (|r| plus 0 wicks)

# 5b) DEVIATION (run 1 design flaw): 1-step bars have no intrabar extremes, so ATR(1) is biased low and the
# slope from k=1 is too steep. Corrected check: base bar = 10 random-walk steps; aggregate 1..48 base bars.
med2 = {}
for k in [1, 2, 4, 8, 16, 48]:
    kk = 10 * k
    m = len(p) // kk
    blk = p[: m * kk].reshape(m, kk)
    op = np.r_[p[0], blk[:-1, -1]]
    d = pd.DataFrame({"open": op, "high": np.maximum(blk.max(1), op), "low": np.minimum(blk.min(1), op), "close": blk[:, -1]})
    med2[k] = np.nanmedian(atr(d))
sl2 = np.polyfit(np.log(ks), np.log([med2[k] for k in ks]), 1)[0]
check("ATR scales ~ k^0.5 when base bars contain 10 steps (corrected check)", 0.47 <= sl2 <= 0.53,
      f"slope {sl2:.3f}; ratios " + ", ".join(f"{k}:{med2[k]/med2[1]:.2f}" for k in ks))
# 5c) DEVIATION (run 2): the remaining excess is the discrete-monitoring bias. For an n-step Gaussian walk,
# E[max] ~ sigma*(sqrt(2n/pi) - beta), beta = -zeta(1/2)/sqrt(2*pi) = 0.5826, so E[range] ~ 2*sigma*(sqrt(2n/pi) - beta).
from scipy.special import zeta
beta = -zeta(0.5) / np.sqrt(2 * np.pi)
r3 = rng.normal(0, 1, 4_000_000)
p3 = np.cumsum(r3)
pred, obs = {}, {}
for nstep in [10, 20, 40, 80, 160, 480]:
    m = len(p3) // nstep
    blk = p3[: m * nstep].reshape(m, nstep)
    op = np.r_[0.0, blk[:-1, -1]]
    rngs = np.maximum(blk.max(1), op) - np.minimum(blk.min(1), op)
    obs[nstep] = rngs.mean()
    pred[nstep] = 2 * (np.sqrt(2 * nstep / np.pi) - beta)
err = max(abs(obs[k] / pred[k] - 1) for k in obs)
check("mean range vs discrete-corrected formula 2(sqrt(2n/pi)-0.5826)", err < 0.03,
      f"beta={beta:.4f}; obs/pred " + ", ".join(f"{k}:{obs[k]/pred[k]:.3f}" for k in obs))
fine = {}
for k in [1, 2, 4, 8, 16, 48]:
    nstep = 200 * k
    m = len(p3) // nstep
    blk = p3[: m * nstep].reshape(m, nstep)
    op = np.r_[0.0, blk[:-1, -1]]
    fine[k] = np.mean(np.maximum(blk.max(1), op) - np.minimum(blk.min(1), op))
sl3 = np.polyfit(np.log(ks), np.log([fine[k] for k in ks]), 1)[0]
check("range scales ~ k^0.5 with 200 steps per base bar (pre-registered band [0.47,0.53])", 0.47 <= sl3 <= 0.53,
      f"slope {sl3:.3f}")
lines.append("NOTE: check 5 is kept as run-1 evidence of discretisation bias (few-step bars -> slope > 0.5).")
lines.append("ALL PASS" if ok_all else "SOME FAILED")
write("t0_unit_checks.txt", "\n".join(lines))
