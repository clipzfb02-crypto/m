"""W1 check for KB 09 (Wyckoff): what the published spring/UTAD samples can and cannot exclude.

No market data is read. Inputs are the per-event outcome variance and the sample sizes published by the study
(wyckoff_sd §0.1) and atlas 06 (R10 C7):
  * a spring "excess" is a binary outcome minus its geometric probability; atlas 06 uses SE = sqrt(0.22 / n),
    inflated by about 8% for the variance of a 6-surrogate null;
  * equivalence margin +/-3 pp (atlas 06 WYK-X1), alpha = 0.05 per one-sided test (TOST).

Printed:
  Part 1  n at which TOST can pass at a true excess of 0 (point estimate exactly 0), and n for 80% / 90% power.
  Part 2  for each published cell: SE, the 90% CI half-width (the TOST interval) and the smallest equivalence
          margin the cell could have established had its estimate been exactly 0.
  Part 3  the same for one tercile difference (WYK-X4: SE larger by sqrt(2)).

Run:  python3 w1_tost_power.py
"""
import math
from statistics import NormalDist

N = NormalDist()
VAR = 0.22
INFL = 1.08
MARGIN = 0.03
Z95 = N.inv_cdf(0.95)


def n_for(mult, infl):
    # need mult * SE < margin with SE = infl * sqrt(VAR / n)
    return VAR * (mult * infl / MARGIN) ** 2


print("Part 1. Sample size for TOST at +/-3 pp (alpha 0.05 each side), true excess 0")
for infl in (1.00, INFL):
    n_pass = n_for(Z95, infl)
    n80 = n_for(Z95 + N.inv_cdf(0.90), infl)   # power = 2*Phi(m/SE - z) - 1 >= 0.80
    n90 = n_for(Z95 + N.inv_cdf(0.95), infl)
    print("  SE inflation %.2f: pass at estimate 0 needs n > %.0f; 80%% power n >= %.0f; 90%% power n >= %.0f"
          % (infl, n_pass, n80, n90))

print()
print("Part 2. Published cells (study wyckoff_sd §0.1): what each can exclude")
cells = [("spring, canonical set A", 209, 0.007, 0.032), ("spring, canonical set B", 301, 0.018, 0.027),
         ("spring, BTC", 137, 0.022, 0.040), ("UTAD, set A", None, -0.024, 0.038),
         ("UTAD, set B", None, -0.049, 0.032), ("UTAD, BTC", None, 0.079, 0.044)]
print("  cell                      n     excess   SE(published)  90%-CI                 smallest margin at est 0")
for name, n, ex, se in cells:
    lo, hi = ex - Z95 * se, ex + Z95 * se
    print("  %-24s  %-5s  %+.3f   %.3f          [%+.3f, %+.3f]       +/-%.3f" % (
        name, n if n else "-", ex, se, lo, hi, Z95 * se))

print()
print("Part 3. Tercile difference (WYK-X4): SE x sqrt(2); events per tercile needed to pass at a true 0")
for infl in (1.00, INFL):
    print("  SE inflation %.2f: n per tercile > %.0f" % (infl, 2 * n_for(Z95, infl)))
