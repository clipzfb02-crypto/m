"""R10: minimum detectable |edge| (80% power) for the P1a cells, from the bootstrap SEs in out/p1_reach_stats.csv, at an
unadjusted 5% level and at the first Holm step of the pre-registered 33-test family (alpha 0.05/33, two-sided)."""
import os, pandas as pd
from scipy.stats import norm
E8 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = pd.read_csv(E8 + "/out/p1_reach_stats.csv")
f = S[(S.group == "NQL") & (S.H == 60) & (S.split == "OOS") & S.key.isin(
    ["PD", "PW", "PM", "ASIA", "LON", "NYAM", "NYPM", "OR15", "OR30", "ON", "SW", "SES"])].copy()
zH, z0, zp = norm.ppf(1 - 0.05 / 66), norm.ppf(0.975), norm.ppf(0.8)
f["hw"] = 100 * (f.hi - f.lo) / 2; f["se"] = 100 * f.se
f["mde_raw"] = (z0 + zp) * f.se; f["mde_holm"] = (zH + zp) * f.se
grp = {"SW": ["SW"], "SES pooled": ["SES"], "each session/OR/ON": ["ASIA", "LON", "NYAM", "NYPM", "OR15", "OR30", "ON"],
       "PD": ["PD"], "PW/PM": ["PW", "PM"]}
L = ["NQL OOS H=60: 95% CI half-width, bootstrap SE and minimum detectable |edge| at 80% power (pp)"]
for tf in (5, 15, 60):
    for g, ks in grp.items():
        x = f[(f.tf == tf) & f.key.isin(ks)]
        L.append(f"  {tf:2d}m {g:20s} half-width {x.hw.min():4.1f}-{x.hw.max():4.1f}  SE {x.se.min():.1f}-{x.se.max():.1f}  "
                 f"MDE raw a=.05 {x.mde_raw.min():4.1f}-{x.mde_raw.max():4.1f}  MDE Holm(33) {x.mde_holm.min():4.1f}-{x.mde_holm.max():4.1f}")
print("\n".join(L)); open(E8 + "/out/r10/p1a_mde.txt", "w").write("\n".join(L) + "\n")
