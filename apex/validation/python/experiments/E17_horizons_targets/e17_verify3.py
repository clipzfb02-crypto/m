"""E17 verification part 3 (added on the second resume): independent re-computation of headline TEST point
estimates directly from out/<name>.npz with plain numpy (no bootstrap class, no shared helper), compared with
out/results_test.json. Also prints the fitted shrink coefficients gamma_k of P2/P4 and the mean predicted vs realised
touch rate of the 5-bar surface applied at 60 bars. Writes out/verify3.txt."""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e17data  # noqa: E402

HS = [5, 10, 20, 40, 60, 80, 100, 120]
KEYS = ("split", "ds", "ydir", "yliq", "yfp", "pdir", "pliq", "pfp", "interm", "pmae", "tr_netR", "ZH", "u3term",
        "gam1", "gam3", "lm60_pend", "lm60_reach", "lm60_fired")


def load(fam):
    out = {k: [] for k in KEYS}
    for i, nm in enumerate(e17data.FAMILIES[fam]):
        with np.load(os.path.join(HERE, "out", f"{nm}.npz")) as z:
            for k in KEYS:
                out[k].append(np.full(len(z["t"]), i) if k == "ds" else z[k])
    return {k: np.concatenate(v) for k, v in out.items()}


def ece10(p, y):
    b = np.clip((p * 10).astype(int), 0, 9)
    return sum(abs(p[b == j].sum() - y[b == j].sum()) for j in range(10)) / len(p)


def main():
    R = json.load(open(os.path.join(HERE, "out", "results_test.json")))
    lines = []
    hi = HS.index(60)
    h5 = HS.index(5)
    for fam in ("1m", "5m", "15m", "1h"):
        z = load(fam)
        te = z["split"] == 4
        E = R[fam]["eval"]
        chk = []
        for key, yk, pk, mi, name in (("liq", "yliq", "pliq", 2, "L2_surface"), ("fp", "yfp", "pfp", 3, "F3_logit"),
                                      ("dir", "ydir", "pdir", 5, "D6_logit")):
            y = z[yk][:, hi]
            p = z[pk][:, hi, mi]
            p0 = z[pk][:, hi, 0]
            m = te & np.isfinite(y) & np.isfinite(p) & np.isfinite(p0)
            pp = np.clip(p[m], 1e-6, 1 - 1e-6)
            bss = 1 - ((pp - y[m]) ** 2).mean() / ((np.clip(p0[m], 1e-6, 1 - 1e-6) - y[m]) ** 2).mean()
            chk.append((f"{name} BSS H60", bss, E[key]["60"][name]["bss"]))
            chk.append((f"{name} ECE H60", ece10(pp, y[m]), E[key]["60"][name]["ece"]))
        v = z["interm"][:, hi, 1]
        m = te & np.isfinite(v)
        chk.append(("U3 terminal cov H60", v[m].mean(), E["bands"]["60"]["U3"]["cov_terminal"]))
        for mi, nm in ((1, "P1_OLS_raw"), (4, "P4_Kalman_shrunk")):
            e0 = z["pmae"][:, hi, 0]
            em = z["pmae"][:, hi, mi]
            m = te & np.isfinite(e0) & np.isfinite(em)
            chk.append((f"{nm} PMAE ratio H60", em[m].mean() / e0[m].mean(), E["path"]["60"][nm]["pmae_ratio"]))
        nr = z["tr_netR"][:, hi]
        m = te & np.isfinite(nr)
        chk.append(("trade net R H60", nr[m].mean(), E["trade"]["60"]["net_R"]))
        pend = z["lm60_pend"].astype(bool) & te
        f1 = z["lm60_fired"][:, 0]
        r = z["lm60_reach"]
        chk.append(("I1 raw reach fired H60", r[pend & f1].mean(), None))
        chk.append(("I1 raw reach not fired H60", r[pend & ~f1].mean(), None))
        # transfer L2 5 -> 60
        y = z["yliq"][:, hi]
        p = z["pliq"][:, h5, 2]
        m = te & np.isfinite(y) & np.isfinite(p) & np.isfinite(z["pliq"][:, hi, 0])
        pp = np.clip(p[m], 1e-6, 1 - 1e-6)
        chk.append(("L2 5->60 ECE", ece10(pp, y[m]), R[fam]["transfer"]["L2"]["5->60"]["ece"]))
        lines.append(f"[{fam}] L2 fitted at 5, applied at 60: mean predicted {pp.mean():.3f} vs realised "
                     f"{y[m].mean():.3f}")
        # U3 5 -> 60 coverage raw and sqrt-rescaled
        zz = z["ZH"][:, hi]
        q = z["u3term"][:, h5, :]
        m = te & np.isfinite(zz) & np.isfinite(q[:, 0])
        raw = ((zz[m] >= q[m, 0]) & (zz[m] <= q[m, 1])).mean()
        sc = np.sqrt(60 / 5)
        res = ((zz[m] >= q[m, 0] * sc) & (zz[m] <= q[m, 1] * sc)).mean()
        chk.append(("U3 5->60 cov raw", raw, R[fam]["transfer"]["U3band"]["5->60"]["cov_raw"]))
        chk.append(("U3 5->60 cov sqrt", res, R[fam]["transfer"]["U3band"]["5->60"]["cov_sqrt_rescaled"]))
        for name, a, b in chk:
            ok = "" if b is None else ("OK" if abs(a - b) < 1e-6 else f"MISMATCH (json {b:.6f})")
            lines.append(f"[{fam}] {name}: {a:.6f} {ok}")
        for i, nm in enumerate(e17data.FAMILIES[fam]):
            q = te & (z["ds"] == i)
            if q.sum():
                r0 = np.flatnonzero(q)[0]
                lines.append(f"[{fam}] {nm} TEST-fit gamma_k (k = {HS}): P2 OLS {np.round(z['gam1'][r0], 3).tolist()}; "
                             f"P4 Kalman {np.round(z['gam3'][r0], 3).tolist()}")
    txt = "\n".join(lines) + "\n"
    open(os.path.join(HERE, "out", "verify3.txt"), "w").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
