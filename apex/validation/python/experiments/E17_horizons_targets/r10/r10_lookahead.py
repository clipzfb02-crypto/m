"""R10 check 2: end-to-end lookahead and purge test of the unchanged e17run.py.

For a dataset, every bar after a cut N is replaced by an unrelated random walk (shuffled close-to-close changes and
shuffled wick sizes of the same series; timestamps, bad, seg and sess flags unchanged, so the origin set and the
split boundaries are identical). The full pipeline is rerun, and every forecast / fitted-parameter array is compared
with the unperturbed run at the origins t <= N.

  cut 'test': N = first TEST origin + 5. Every prediction at t <= N (all WF folds and the first TEST rows) must be
              bit-identical; the TEST models are fitted on DEV only.
  cut 'wf3' : N = first wf3 evaluation origin + 5. wf1, wf2 and the wf3 rows at t <= N must be bit-identical:
              this needs the 121-bar purge, because without it the last 120 training labels of wf3 reach past N.
  positive control: the 'wf3' cut rerun with PURGE = 0 (baseline also with PURGE = 0): the wf3 rows must change,
              which shows the test has power to detect a missing purge.
Usage: r10_lookahead.py NAME [NAME ...]  -> out/r10/lookahead.txt"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
import e17data  # noqa: E402
import e17run  # noqa: E402

BASE = os.path.join(EXP, "out", "r10", "look")
os.makedirs(BASE, exist_ok=True)
_orig_load = e17data.load
PRED = ["pdir", "pliq", "pfp", "qmag", "u3term", "gam1", "gam3", "pwin_clim", "lm20_phat", "lm60_phat",
        "lm120_phat", "a", "b", "s", "scen", "terc", "regime", "lvr", "atr", "c", "validk", "t", "split"]


def perturbed_loader(N, seed):
    def load(name):
        df, meta = _orig_load(name)
        df = df.copy()
        o, h, l, c = (df[k].values.astype(float).copy() for k in ("open", "high", "low", "close"))
        n = len(c)
        rng = np.random.default_rng(seed)
        dc = np.diff(c)
        up = h - np.maximum(o, c)
        dn = np.minimum(o, c) - l
        k = n - (N + 1)
        dcs = rng.choice(dc, size=k)
        ups = rng.choice(up, size=k)
        dns = rng.choice(dn, size=k)
        prev = c[N]
        for i in range(k):
            t = N + 1 + i
            o[t] = prev
            c[t] = prev + dcs[i]
            h[t] = max(o[t], c[t]) + ups[i]
            l[t] = min(o[t], c[t]) - dns[i]
            prev = c[t]
        df["open"], df["high"], df["low"], df["close"] = o, h, l, c
        return df, meta
    return load


def run_variant(name, tag, N=None, purge=121):
    out = os.path.join(BASE, tag)
    os.makedirs(out, exist_ok=True)
    e17run.OUT = out
    e17run.PURGE = purge
    e17run.e17data.load = perturbed_loader(N, 12345) if N is not None else _orig_load
    try:
        e17run.run(name)
    finally:
        e17run.e17data.load = _orig_load
        e17run.PURGE = 121
    return dict(np.load(os.path.join(out, f"{name}.npz")))


def cmp(a, b, rows, keys=PRED):
    bad = []
    for k in keys:
        x, y = a[k][rows], b[k][rows]
        if not np.array_equal(x, y, equal_nan=True):
            bad.append(k)
    return bad


def main(name):
    lines = []
    z0 = dict(np.load(os.path.join(EXP, "out", f"{name}.npz")))
    t, sp = z0["t"], z0["split"]
    t_test0 = int(t[sp == 4].min())
    t_wf3 = int(t[sp == 2].min())
    # cut 'test'
    N = t_test0 + 5
    z1 = run_variant(name, f"{name}_cut_test", N)
    keep = t <= N
    lines.append(f"{name} cut test N={N}: rows t<=N {keep.sum()} (TEST rows among them {(keep & (sp == 4)).sum()}); "
                 f"arrays differing at t<=N: {cmp(z0, z1, keep) or 'none'}; kalman params equal: "
                 f"{np.array_equal(z0['kalman'], z1['kalman'])}")
    lab = (t + 120 <= N)
    lines.append(f"   labels yliq/yfp/ydir/ZH at t+120<=N equal: "
                 f"{not cmp(z0, z1, lab, ['yliq', 'yfp', 'ydir', 'ZH'])}; TEST rows t>N differing in pliq: "
                 f"{int((~np.isclose(z0['pliq'][~keep], z1['pliq'][~keep], equal_nan=True)).any(axis=(1, 2)).sum())}")
    # cut 'wf3'
    N = t_wf3 + 5
    z2 = run_variant(name, f"{name}_cut_wf3", N)
    keep = (sp <= 1) | ((sp == 2) & (t <= N))
    lines.append(f"{name} cut wf3 N={N}: wf1+wf2 rows {(sp <= 1).sum()}, wf3 rows t<=N {((sp == 2) & (t <= N)).sum()}; "
                 f"arrays differing: {cmp(z0, z2, keep) or 'none'}; later-fold rows changed (expected): "
                 f"{int((~np.isclose(z0['pliq'][sp >= 3], z2['pliq'][sp >= 3], equal_nan=True)).any(axis=(1, 2)).sum())}")
    # positive control: no purge
    zb = run_variant(name, f"{name}_nopurge_base", None, purge=0)
    zp = run_variant(name, f"{name}_nopurge_cut_wf3", N, purge=0)
    w3 = (sp == 2) & (t <= N)
    lines.append(f"{name} POSITIVE CONTROL purge=0, cut wf3: wf3 rows t<=N with changed pliq: "
                 f"{int((~np.isclose(zb['pliq'][w3], zp['pliq'][w3], equal_nan=True)).any(axis=(1, 2)).sum())} of {w3.sum()}; "
                 f"arrays differing: {cmp(zb, zp, w3)}; wf1+wf2 differing: {cmp(zb, zp, sp <= 1) or 'none'}")
    return lines


if __name__ == "__main__":
    allr = []
    for nm in sys.argv[1:]:
        r = main(nm)
        for x in r:
            print(x, flush=True)
        allr += r
    with open(os.path.join(EXP, "out", "r10", "lookahead.txt"), "a") as fh:
        fh.write("\n".join(allr) + "\n")
