"""T4 scoring from out/t4_real.csv (the scoring block of t4_kalman.py crashed on a pandas attribute name;
fixed there; this re-scores the saved results without refitting)."""
import pandas as pd
import kbdata as K
df = pd.read_csv(f"{K.OUT}/t4_real.csv")
out = open(f"{K.OUT}/t4_score.txt", "w")
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.write(s + "\n")
P("P14 scoring (12 series: 6 x 1h, 6 x 5m). MSE ratio vs random walk (H=1) / zero change (H>1)")
for H in (1, 12, 60):
    g = df[df.H == H]
    for k_ in g.est.unique():
        gg = g[g.est == k_]
        P(f"  H={H:2d} {k_:28s} beat RW by >=1% (ratio<=0.99): {(gg.mse_ratio <= 0.99).sum():2d}/{len(gg)}; "
          f"ratio>1: {(gg.mse_ratio > 1).sum():2d}/{len(gg)}; median {gg.mse_ratio.median():.4f} "
          f"[min {gg.mse_ratio.min():.4f}, max {gg.mse_ratio.max():.4f}]; median corr {gg['corr'].median():.3f}; "
          f"DM t>2 (worse) in {(gg.dm_t > 2).sum()}")
g = df[(df.H == 60) & (df.est == "potMu*H")]
P(f"  potMu MSE ratio > 1 at H=60: {(g.mse_ratio > 1).sum()}/{len(g)}")
for H in (12, 60):
    a = df[(df.H == H) & (df.est == "KF-LLT slope*H")].set_index("set")
    for L in (20, 50, 100):
        b = df[(df.H == H) & (df.est == f"OLS{L} slope*H")].set_index(["set", "tf"])
        aa = df[(df.H == H) & (df.est == "KF-LLT slope*H")].set_index(["set", "tf"])
        P(f"  H={H} OLS{L} worse than KF-LLT in {(b.mse_ratio > aa.mse_ratio).sum()}/{len(b)}")
P("\nCorrelation of slope estimate at t with realised OLS slope over (t, t+H], by series (H=12):")
P(df[(df.H == 12) & df.est.str.contains("slope")].pivot_table(index=["set", "tf"], columns="est", values="corr").round(3).to_string())
out.close()
