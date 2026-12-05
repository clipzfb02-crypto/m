"""R10 red-team: the Q6 claim "the F3 state's 20-bar hit rate is below drift, negative in 6/6 markets both OOS and
IS" (report B0 item 6) had no table behind it. This prints, per dataset and split, the hit-rate excess exh20 of
every Q6 state and of the engine swing bias (A_SBIAS), plus the per-dataset OOS sign-flip null (from
out/null_sec_1h.pkl, written by e7checks.py), and the share of bars with R20 exactly 0 (tie bias of the
P(R20 > 0) baseline for down calls).
Run: python r10_q6hit.py -> out/r10_q6hit.md
"""
import os
import sys
import pickle
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e7lib as L  # noqa: E402

OUT = L.OUT


def main():
    FR = {n: pickle.load(open(os.path.join(OUT, f"frames_v1_{n}.pkl"), "rb")) for n in L.FAM_1H}
    sec = pickle.load(open(os.path.join(OUT, "null_sec_1h.pkl"), "rb"))
    lines = ["| frame | split | " + " | ".join(L.FAM_1H) + " | negative in |", "|---|---|" + "---|" * (len(L.FAM_1H) + 1)]
    for fr in ["Q6_F3", "Q6_F5", "Q6_ZA3", "Q6_HTF", "A_SBIAS"]:
        for s, lab in ((0, "IS"), (1, "OOS")):
            cells, neg = [], 0
            for n in L.FAM_1H:
                d = FR[n][fr]
                v = d[d.sp == s]["exh20"].dropna()
                m = v.mean()
                neg += int(m < 0)
                txt = f"{100 * m:+.1f} pp"
                if s == 1:
                    nv = []
                    for name, seed, ss in sec:
                        if name == n and (fr, "exh20") in ss:
                            a, b = ss[(fr, "exh20")]
                            nv.append(a / b if b else np.nan)
                    if nv:
                        lo, hi = np.nanpercentile(nv, [2.5, 97.5])
                        txt += f" (null [{100 * lo:+.1f}, {100 * hi:+.1f}])"
                cells.append(txt)
            lines.append(f"| {fr} | {lab} | " + " | ".join(cells) + f" | {neg}/6 |")
    z = []
    for n in L.FAM_1H:
        ds = L.load_real(n)
        z.append(f"{n} {100 * np.mean(ds.R[20][ds.sp == 1] == 0):.2f}%")
    lines += ["", "Share of eligible OOS bars with R20 exactly 0: " + "; ".join(z)]
    txt = "\n".join(lines)
    open(os.path.join(OUT, "r10_q6hit.md"), "w").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
