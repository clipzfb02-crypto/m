"""K3 T3 verification (PREREG.md T3): static v6 validation, PineTS runs of the five prototypes on NQ 1h, bar-by-bar parity
with the independent Python reference (out/t3_reference.csv), prefix (no-repaint) test at 6 cuts, kNN wall time.
Run after t3_build.py. Usage: python -I t3_verify.py"""
import json
import os
import subprocess
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PINE = os.path.join(HERE, "pine")
OUT = os.path.join(HERE, "out")
WORK = os.path.join(OUT, "t3_work")
os.makedirs(WORK, exist_ok=True)
HARN = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/pine_harness"
CSV = ("/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/brief/study/amt_data/cme/NQ/"
       "NQ_1h_20250321_20260415.csv")

d = pd.read_csv(CSV)
ts = pd.to_datetime(d["datetime"]).dt.tz_localize("UTC").astype("int64") // 10 ** 6
candles = [dict(open=float(r.open), high=float(r.high), low=float(r.low), close=float(r.close), volume=float(r.volume),
                openTime=int(t), closeTime=int(t) + 3599999) for r, t in zip(d.itertuples(), ts)]
n = len(candles)
ref = pd.read_csv(os.path.join(OUT, "t3_reference.csv"))


def write_candles(m, tag):
    p = os.path.join(WORK, f"candles_{tag}.json")
    if not os.path.exists(p):
        json.dump(candles[:m], open(p, "w"))
    return p


def run(src, data_path, tag):
    sp = os.path.join(WORK, f"{tag}.pine")
    open(sp, "w").write(src)
    op = os.path.join(WORK, f"{tag}.out.json")
    t0 = time.time()
    r = subprocess.run(["node", os.path.join(HARN, "run_pinets.mjs"), sp, data_path, op], capture_output=True,
                       text=True, cwd=HARN)
    wall = time.time() - t0
    if r.returncode != 0:
        return None, wall, (r.stderr or r.stdout)[-2000:]
    o = json.load(open(op))
    return {k: np.array([np.nan if v is None else v for v in vals], float) for k, vals in o.items()
            if not k.startswith("__")}, wall, ""


def parity(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    na_a, na_b = np.isnan(a), np.isnan(b)
    both = ~na_a & ~na_b
    diff = np.abs(a[both] - b[both])
    rel = diff / np.maximum(np.abs(b[both]), 1e-300)
    bad = (diff > 1e-12) & (rel > 1e-9)
    return dict(n=int(len(a)), na_mismatch=int((na_a != na_b).sum()), n_compared=int(both.sum()),
                n_bad=int(bad.sum()), max_abs=float(diff.max()) if len(diff) else 0.0,
                max_rel=float(rel[diff > 1e-12].max()) if (diff > 1e-12).any() else 0.0,
                first_bad=[int(i) for i in np.flatnonzero(both)[bad][:5]])


res = {}
files = [os.path.join(PINE, f) for f in ("k3_logit.pine", "k3_tree.pine", "k3_knn.pine", "k3_sgd.pine", "k3_hmm.pine")]
v = subprocess.run(["node", os.path.join(HARN, "validate.cjs")] + files, capture_output=True, text=True, cwd=HARN)
res["validate"] = v.stdout
print(v.stdout, flush=True)

full = write_candles(n, "full")
scripts = {
    "logit": ("k3_logit.pine", {"p_logit": "p_logit"}),
    "tree": ("k3_tree.pine", {"p_tree": "p_tree"}),
    "sgd": ("k3_sgd.pine", {"p_sgd": "p_sgd", "w1": "w1"}),
    "hmm": ("k3_hmm.pine", {"p_highvol": "p_highvol"}),
    "knn250": ("k3_knn.pine", {"p_knn": "p_knn_B250"}),
    "knn1000": ("k3_knn.pine", {"p_knn": "p_knn_B1000"}),
    "knn4000": ("k3_knn.pine", {"p_knn": "p_knn_B4000"}),
}
fulls = {}
res["runs"] = {}
for tag, (fn, cmp) in scripts.items():
    src = open(os.path.join(PINE, fn)).read()
    if tag.startswith("knn"):
        B = int(tag[3:])
        src = src.replace('input.int(250, "Buffer size B"', f'input.int({B}, "Buffer size B"')
    out, wall, err = run(src, full, tag)
    rr = dict(wall_s=round(wall, 2), error=err)
    if out is not None:
        fulls[tag] = out
        for plot_name, ref_col in cmp.items():
            rr[plot_name] = parity(out[plot_name], ref[ref_col].to_numpy())
    res["runs"][tag] = rr
    print(tag, json.dumps(rr)[:600], flush=True)

# smoothed vs filtered HMM on the same bars (descriptive)
ph, ps_ = ref["p_highvol"].to_numpy(), ref["p_highvol_smoothed_hmmlearn"].to_numpy()
m = np.isfinite(ph) & np.isfinite(ps_)
res["hmm_filtered_vs_smoothed"] = dict(maxabs=float(np.max(np.abs(ph[m] - ps_[m]))),
                                       meanabs=float(np.mean(np.abs(ph[m] - ps_[m]))),
                                       share_gt_0p2=float(np.mean(np.abs(ph[m] - ps_[m]) > 0.2)))
# prefix (no-repaint) test at 6 cuts: values on bars < cut must equal the full-history run
cuts = [int(n * q) for q in (0.15, 0.3, 0.45, 0.6, 0.75, 0.9)]
res["prefix"] = {}
for tag in ("logit", "tree", "sgd", "hmm", "knn250"):
    if tag not in fulls:
        continue
    fn = scripts[tag][0]
    src = open(os.path.join(PINE, fn)).read()
    tot = 0
    for ct in cuts:
        out, wall, err = run(src, write_candles(ct, f"cut{ct}"), f"{tag}_cut{ct}")
        if out is None:
            tot += 10 ** 6
            continue
        for k in out:
            a, b = out[k][:ct], fulls[tag][k][:ct]
            same = (np.isnan(a) & np.isnan(b)) | (a == b)
            tot += int((~same).sum())
    res["prefix"][tag] = dict(cuts=cuts, mismatches=tot)
    print("prefix", tag, tot, flush=True)
json.dump(res, open(os.path.join(OUT, "t3_verify.json"), "w"), indent=1)
print("done")
