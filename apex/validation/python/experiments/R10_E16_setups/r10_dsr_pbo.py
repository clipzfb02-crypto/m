"""R10 red-team check 4: independent DSR and PBO (CSCV) over E16's declared variant family, rebuilt from the event
pickles with independently written formulas. Writes out/dsr_pbo.json."""
import itertools
import json
import math
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
OUT16 = os.path.join(HERE, "..", "E16_setups", "out")
sys.path.insert(0, os.path.join(HERE, "..", "E16_setups"))
import e16data  # noqa: E402
import e16setups  # noqa: E402

VARS = [f"k{k}_{tg}_{h}" for k in (0, 1, 2) for tg in ("S", "R2") for h in (24, 12)]
SET = e16setups.SETUPS


def matrix(fam, mode):
    cal = set()
    parts = []
    for ds in e16data.FAMILIES[fam]:
        e = pd.read_pickle(os.path.join(OUT16, f"events_{ds}{'_TEST' if mode == 'test' else ''}.pkl"))
        e = e[e.setup_name.isin(SET)]
        keep = ["setup_name", "sday"] + [f"nR_{v}" for v in VARS] + [f"st_{v}" for v in VARS]
        parts.append(e[keep])
        m = json.load(open(os.path.join(OUT16, f"meta_{ds}.json")))
        for s in (["2"] if mode == "test" else ["0", "1"]):
            cal |= set(m["days"][s])
    ev = pd.concat(parts, ignore_index=True)
    cal = np.array(sorted(cal), dtype="datetime64[D]")
    di = np.searchsorted(cal, pd.to_datetime(ev.sday).values.astype("datetime64[D]"))
    okd = (di < len(cal)) & (cal[np.minimum(di, len(cal) - 1)] == pd.to_datetime(ev.sday).values.astype("datetime64[D]"))
    cols, keys = [], []
    for s in SET:
        ms = (ev.setup_name.values == s) & okd
        for v in VARS:
            if not (ev[f"st_{v}"].values[ms] == 0).any():
                continue
            cols.append(np.bincount(di[ms], weights=np.nan_to_num(ev[f"nR_{v}"].values[ms]), minlength=len(cal)))
            keys.append(f"{s}|{v}")
    return np.column_stack(cols), keys, len(cal)


def dsr(x, sr_all, N, V=None):
    T = len(x)
    sr = x.mean() / x.std(ddof=1)
    z = (x - x.mean()) / x.std(ddof=0)
    g3 = float(np.mean(z ** 3)); g4 = float(np.mean(z ** 4))
    if V is None:
        V = float(np.var(sr_all, ddof=1))
    g = 0.5772156649015329
    sr0 = math.sqrt(V) * ((1 - g) * norm.ppf(1 - 1 / N) + g * norm.ppf(1 - 1 / (N * math.e)))
    return float(norm.cdf((sr - sr0) * math.sqrt(T - 1) / math.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr * sr))), sr, sr0


def psr0(x):
    T = len(x); sr = x.mean() / x.std(ddof=1)
    z = (x - x.mean()) / x.std(ddof=0)
    g3 = float(np.mean(z ** 3)); g4 = float(np.mean(z ** 4))
    return float(norm.cdf(sr * math.sqrt(T - 1) / math.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr * sr)))


def pbo(Mx, S=16):
    T, N = Mx.shape
    L = T // S
    Mx = Mx[:L * S]
    blocks = [Mx[i * L:(i + 1) * L] for i in range(S)]
    lam = []
    for comb in itertools.combinations(range(S), S // 2):
        cs = set(comb)
        IS = np.vstack([blocks[i] for i in range(S) if i in cs])
        OS = np.vstack([blocks[i] for i in range(S) if i not in cs])
        sdi = IS.std(0, ddof=1); sdo = OS.std(0, ddof=1)
        sri = np.where(sdi > 0, IS.mean(0) / np.where(sdi > 0, sdi, 1), 0)
        sro = np.where(sdo > 0, OS.mean(0) / np.where(sdo > 0, sdo, 1), 0)
        b = int(np.argmax(sri))
        rank = (sro < sro[b]).sum() + 0.5 * ((sro == sro[b]).sum() - 1) + 1
        w = rank / (N + 1)
        lam.append(math.log(w / (1 - w)))
    lam = np.array(lam)
    return float((lam <= 0).mean()), float(np.median(lam))


res = {}
for mode in ("dev", "test"):
    for fam in ("5m", "15m", "1h"):
        Mx, keys, T = matrix(fam, mode)
        N = Mx.shape[1]
        sd = Mx.std(0, ddof=1)
        srs = np.where(sd > 0, Mx.mean(0) / np.where(sd > 0, sd, 1), 0.0)
        jb = int(np.argmax(srs))
        d_best, sr_b, sr0_b = dsr(Mx[:, jb], srs, N)
        d_best_null, _, sr0_null = dsr(Mx[:, jb], srs, N, V=1.0 / T)
        prim = [(keys[j], dsr(Mx[:, j], srs, N)[0]) for j in range(N) if keys[j].endswith("|k0_S_24")]
        pb = pbo(Mx, 16)
        res[f"{mode}|{fam}"] = dict(N=N, T=T, best=keys[jb], best_sr=round(sr_b, 4), best_dsr=d_best, sr0=sr0_b,
                                    best_dsr_null_1_over_sqrtT=d_best_null, sr0_null=sr0_null,
                                    best_psr0=psr0(Mx[:, jb]), n_pos_sr=int((srs > 0).sum()),
                                    max_primary_dsr=max(p for _, p in prim),
                                    argmax_primary=max(prim, key=lambda z: z[1])[0], pbo=pb[0], pbo_median_logit=pb[1])
        print(mode, fam, res[f"{mode}|{fam}"], flush=True)
json.dump(res, open(os.path.join(OUT, "dsr_pbo.json"), "w"), indent=1)
