"""Agent-05 check QM4: does the scale choice alone explain E17's "+4 to +6 pp" over-prediction of the touch formula?

E17 T2 model L1 is the Brownian touch formula 2*Phi(-d/(s*sqrt(H))) with s = the training SD of the one-bar close change
in ATR14 units (E17 report, T2 definition), scored with a non-strict touch on selected pools. MATH F-28 ships the same
formula with s = 0.625 and a strict touch. QM1 measured the observed every-bar strict-touch rates on a fixed distance
grid and printed, per dataset, the SD of the one-bar close change in ATR units.

This script reads QM1's printed output only (no market data, nothing fitted) and re-scores the observed rates with
(a) s = 0.625 (must reproduce QM1's printed mean errors: self-test) and (b) s = the dataset's SD (E17's choice).
What it isolates: the effect of the scale. What it does not: E17's selected pools and its non-strict touch rule.

Run from the repository root:
    python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/qm4_sd_scale_citl.py \
        > apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/qm4_sd_scale_citl.out.txt
"""

import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
QM1_OUT = os.path.join(HERE, "qm1_fallback_prior.out.txt")
SIGMA1 = 0.625
DS = [0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0]


def touch(d, s, h):
    """Driftless Brownian touch probability 2*Phi(-d/(s*sqrt(h))) = erfc(d/(s*sqrt(2h)))."""
    return math.erfc(d / (s * math.sqrt(2.0 * h)))


def parse(path):
    """Return {dataset: {"sd": float, "obs": {H: [7 rates]}, "printed": {H: mean(p0 - obs) pp}}} from QM1's output."""
    out = {}
    blocks = re.split(r"\n=== ", open(path, encoding="utf-8").read())
    for b in blocks[1:]:
        name = b.split(":")[0].strip()
        m = re.search(r"sd ([0-9.]+), 1\.4826\*MAD", b)
        if not m:
            continue
        rec = {"sd": float(m.group(1)), "obs": {}, "printed": {}}
        h = None
        for line in b.splitlines():
            mh = re.match(r"\s*H=(\d+)\s+obs\s+(.*?)\|", line)
            if mh:
                h = int(mh.group(1))
                rec["obs"][h] = [float(x) for x in mh.group(2).split()[:7]]
                continue
            mp = re.search(r"mean\(p0 - obs\)\s+([+-]?[0-9.]+) pp", line)
            if mp and h is not None:
                rec["printed"][h] = float(mp.group(1))
        if rec["obs"]:
            out[name] = rec
    return out


def mean_err(obs, s, h):
    return 100.0 * sum(touch(d, s, h) - o for d, o in zip(DS, obs)) / len(DS)


def main():
    data = parse(QM1_OUT)
    assert len(data) == 8, f"expected 7 datasets + control in QM1 output, found {len(data)}"
    # Self-test 1: the touch formula at s = 0.625 reproduces QM1's printed p0 rows (d = 1, H = 20: 0.721; d = 2,
    # H = 60: 0.680; d = 5, H = 120: 0.465), to the printed 3 decimals.
    for d, h, ref in ((1.0, 20, 0.721), (2.0, 60, 0.680), (5.0, 120, 0.465)):
        assert abs(touch(d, SIGMA1, h) - ref) <= 5e-4 + 1e-12, (d, h, touch(d, SIGMA1, h))
    # Self-test 2: re-scoring at s = 0.625 reproduces QM1's printed mean(p0 - obs) to rounding (0.1 pp).
    worst = 0.0
    for rec in data.values():
        for h, obs in rec["obs"].items():
            worst = max(worst, abs(mean_err(obs, SIGMA1, h) - rec["printed"][h]))
    # Tolerance: observed rates are printed to 3 decimals (at most +/-0.05 pp on their mean) and the means to 0.1 pp
    # (+/-0.05 pp), so the two can differ by at most 0.1 pp.
    assert worst <= 0.1 + 1e-9, f"re-scored mean error differs from QM1's print by {worst:.3f} pp"
    print(f"Self-test: PASS (touch formula; re-scoring at sigma1 = 0.625 reproduces QM1's printed means within {worst:.3f} pp)")
    print()
    print("Agent-05 check QM4 - mean over d in {0.5, 1, 1.5, 2, 3, 4, 5} ATR of (formula - observed strict-touch rate), pp,")
    print("on QM1's every-bar observed rates. Columns: s = 0.625 (MATH F-28 as shipped) | s = SD of the one-bar close change")
    print("in ATR units (E17 T2 L1's scale) | the ratio SD/0.625.")
    print()
    hs = [5, 20, 60, 120]
    head = f"{'dataset':42s} {'SD':>6s} {'SD/0.625':>9s} | " + "  ".join(f"H={h:<3d} 0.625 / SD " for h in hs)
    print(head)
    rows = []
    for name, rec in data.items():
        cells = []
        for h in hs:
            a = mean_err(rec["obs"][h], SIGMA1, h)
            b = mean_err(rec["obs"][h], rec["sd"], h)
            cells.append((a, b))
        rows.append((name, rec["sd"], cells))
        print(f"{name[:42]:42s} {rec['sd']:6.3f} {rec['sd'] / SIGMA1:9.2f} | "
              + "  ".join(f"{a:+6.1f} / {b:+5.1f}  " for a, b in cells))
    print()
    real = [r for r in rows if not r[0].startswith("control")]
    for h_i, h in enumerate(hs):
        sd_vals = [r[2][h_i][1] for r in real]
        print(f"Real sets, H = {h:3d}: SD-scaled formula mean error {min(sd_vals):+.1f} to {max(sd_vals):+.1f} pp; "
              f"shipped 0.625: {min(r[2][h_i][0] for r in real):+.1f} to {max(r[2][h_i][0] for r in real):+.1f} pp")


if __name__ == "__main__":
    main()
