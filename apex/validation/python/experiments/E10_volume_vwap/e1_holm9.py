"""E10 extension E1: Holm over the 9 primary OOS hypotheses (A8), parsed from the unchanged q1/q2/q3 outputs.
R10 note (2026-12-04): the parsed p values come from 2,000 resamples at one seed. H1.4's 0.005 is at the lucky end of its
Monte Carlo spread; r10/r10_bootp.py recomputes all 9 with 50,000 resamples (H1.4 p 0.0083 -> Holm(9) 0.075).
This script is kept unchanged so that its output stays reproducible."""
import re
import sys
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402

q1 = open(L.OUT + "q1_volume_events.txt").read().splitlines()
q2 = open(L.OUT + "q2_vwap_deviation.txt").read().splitlines()
q3 = open(L.OUT + "q3_profiles.txt").read().splitlines()
rows = []
for cls, feat, tag in [("HOLD", "rvol", "H1.1"), ("REJECT", "rvol", "H1.2"), ("HOLD", "vpct", "H1.3"), ("REJECT", "vpct", "H1.4")]:
    ln = [s for s in q1 if s.startswith(f"  N1 NQ 5m     {cls:6s} {feat} OOS")][0]
    rows.append((tag, float(re.search(r"p=([0-9.]+)", ln).group(1)), ln.strip()))
# Q2: the first block is IS, the second OOS (primary N1 5m H=12)
blk = q2[:q2.index("  PRIMARY FAMILY (N1 5m OOS, H=12, Holm over 3):")]
oos = blk[[i for i, s in enumerate(blk) if " OOS H=12" in s][0]:]
for key, tag in [("H2.1", "H2.1"), ("H2.2", "H2.2"), ("H2.3", "H2.3")]:
    ln = [s for s in oos if s.strip().startswith(key)][0]
    rows.append((tag, float(re.search(r"p=([0-9.]+)", ln).group(1)), ln.strip()))
ln = [s for s in q3 if "H3.1 POC OOS" in s][0]
rows.append(("H3.1", float(re.search(r"p=([0-9.]+)", ln).group(1)), ln.strip()))
ln = [s for s in q3 if s.startswith("  N1 NQ      H3.2 OOS")][0]
rows.append(("H3.2", float(re.search(r"p=([0-9.]+)", ln).group(1)), ln.strip()))
adj = L.holm([r[1] for r in rows])
out = ["E10 E1: Holm over all 9 primary OOS hypotheses (raw two-sided bootstrap p from the unchanged outputs)"]
for (tag, p, src), a in zip(rows, adj):
    out.append(f"  {tag}: raw p {p:.3f}  Holm(9) {a:.3f}   <- {src[:150]}")
out.append(f"  any Holm(9) < 0.05: {bool((adj < 0.05).any())}")
print("\n".join(out))
open(L.OUT + "e1_holm9.txt", "w").write("\n".join(out) + "\n")
