"""I2 check for KB 08 (ICT and SMC): re-baseline the study's premium/discount race with the horizon-conditioned null.

Background. The ict_pd study (dev-notes/study/ict_pd.final.md §2.6, test "E4") measured, from position
p = (C - L) / (H - L) inside a dealing range, P(range high is reached before range low) and compared it with p,
the driftless gambler's-ruin value. Its sampler keeps only DECIDED races (a range extreme was hit within the cap
of 400 bars on CME 1h, 1,500 on BTC 1h) and drops the rest. Check I1 shows that p is the right null only for an
unbounded horizon: conditional on a decision within H bars, the nearer extreme is favoured beyond p
(MATH F-34). This check rebuilds the study's sample with the study's rules and adds the zero-drift F-34 baseline
for every sampled bar:

    base_F34 = P_top(T) / (P_top(T) + P_bot(T)),  x = p * W, W = (H - L) / A_s, T = bars left in the cap,
    per-bar sd s1 = 0.625 * A_s (A_s = Wilder ATR14 at the sampled close), continuous monitoring (bar highs and
    lows see the path extreme, so the continuous series is the matching null).

Sample rules copied from the study (re-implemented, not imported): every 3rd bar from bar 50; ranges "pivot"
(last confirmed 5/5 fractal high and low, each extended by later highs/lows) and "ipda20" (prior 20 completed
trading days; CME trading day starts 18:00 ET); price strictly inside the range; touches count (high >= H);
same-bar double hits score 0.5. CME symbols ES, NQ, RTY, YM, CL (the study left GC out); no roll guard (the
study had none). Standard errors are cluster-robust over blocks of 200 sampled-bar indices, as in the study.

Sensitivity: s1 x 0.8 and x 1.25 (realised volatility over the next 400 bars need not equal 0.625 * ATR14).

Run:  python3 -I i2_pd_horizon_rebaseline.py [--data-root DIR]   (or set I2_DATA_ROOT)

Inputs (durability pass CR-7, 2026-12-17). The six input files are pinned by SHA-256 below and checked before use;
a missing or different file stops the run with a message on stderr (stdout, i.e. the .out.txt, is unchanged).
Data roots tried, first match wins: --data-root / I2_DATA_ROOT; the repository's own data folder
apex/validation/data/raw (git-ignored; layout cme-futures-ohlc/<SYM>/ and study_cache/classic_tools/); the study
copies in the session scratchpad $SP/brief/study (layout amt_data/cme/<SYM>/ and classic_tools/), which is where the
first run (2026-12-11) read them. Both layouts hold byte-identical files (hashes below).
Regeneration without the scratchpad:
  * CME 1h (ES, NQ, RTY, YM, CL): `bash apex/validation/fetch_data.sh` fetches github.com/axb0306/cme-futures-ohlc
    at the pinned commit 60abd3fb6369c6ce0b6a4a65b0f2562fc96b1264 into apex/validation/data/raw/cme-futures-ohlc
    (apex/research/DATA_CATALOG.md §6; vendor data with no licence file, research use only: never commit them).
  * BTC 1h: fetch_data.sh copies classic_tools/btc_1h.csv from the study cache when the scratchpad has it. Without
    it, `python3 -I i2_build_btc_1h.py` (this folder) rebuilds the file from the pinned Bitstamp 1-minute file that
    fetch_data.sh also fetches. The rebuild matches the study file exactly on datetime, open, high, low and close;
    only the unused volume column differs in the last float digits (pandas summation order), so the BTC input is
    accepted on the hash of those five columns.
Verified 2026-12-17: the output is identical to i2_pd_horizon_rebaseline.out.txt with each of the three sources
(repository data folder, scratchpad copies, rebuilt BTC file).
"""
import argparse
import hashlib
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_RAW = os.path.normpath(os.path.join(HERE, "..", "..", "..", "validation", "data", "raw"))
SP_STUDY = os.path.join(os.environ.get("SP", "."), "brief", "study")
DEFAULT_ROOT = os.environ.get("I2_DATA_ROOT")
# file name, SHA-256 of the whole file (as recorded in apex/validation/data/raw/SHA256SUMS.txt)
CME_INPUTS = {
    "ES": ("ES_1h_20250321_20260415.csv", "29c4c18cd850aba3541ba9b78fee0706594a36fbe1fd5e03c90639d4efdaad5b"),
    "NQ": ("NQ_1h_20250321_20260415.csv", "324da92b1e3967caeb9a45f7a34dfcb93ecb56179af8d928007a0d8e64e56676"),
    "RTY": ("RTY_1h_20250321_20260415.csv", "dd724f67176253ce8f3de25c1488a8ffc32714254ffdd8de2c510abed94542e0"),
    "YM": ("YM_1h_20250321_20260415.csv", "6867b2998fea0bfe54402a3117f9903fc9a53682078882f0f006fac9941d0390"),
    "CL": ("CL_1h_20250601_20260415.csv", "a105abc70dc79e3035466a6ec7412d6d1d73b8793c65f5f6c58634a88823e83a"),
}
BTC_FILE_SHA = "9b5ad27b32f0a1ef181d3891084812aff9570cba08b1c6fef2e7c81aa846bcd4"
# SHA-256 of the first five comma-separated fields of every line (datetime, open, high, low, close), i.e. the
# output of `cut -d, -f1-5 btc_1h.csv | sha256sum`; the check does not read the volume column.
BTC_OHLC_SHA = "395827932cb0f6156b7f79c0fc0a702ab534e9a6026811bf7732d99451cce194"
LAYOUTS = [("cme-futures-ohlc/{sym}/{f}", "study_cache/classic_tools/btc_1h.csv"),
           ("amt_data/cme/{sym}/{f}", "classic_tools/btc_1h.csv")]
S1 = 0.625
ZONES = [(0.0, 0.25, "deep DISC"), (0.25, 0.5, "DISC"), (0.5, 0.75, "PREM"), (0.75, 1.0, "deep PREM")]


def p_top_by_T(x, L, T, s, nmax=600):
    """Vectorised: P(top at L hit before bottom at 0, and by time T), start x, per-step sd s (arrays)."""
    r = x / L
    tot = r.copy()
    k = (math.pi * s) ** 2 * T / (2.0 * L * L)
    for n in range(1, nmax + 1):
        tot -= 2.0 * (-1) ** (n + 1) / (n * math.pi) * np.sin(n * math.pi * r) * np.exp(-n * n * k)
    return np.clip(tot, 0.0, 1.0)


def atr14(h, l, c):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    a = np.full(len(c), np.nan)
    if len(c) > 14:
        a[14] = tr[1:15].mean()
        for i in range(15, len(c)):
            a[i] = a[i - 1] + (tr[i] - a[i - 1]) / 14.0
    return a


def pivots(H_, L_, p=5):
    n = len(H_)
    ph, pl = np.full(n, np.nan), np.full(n, np.nan)
    hs, ls = pd.Series(H_), pd.Series(L_)
    lmaxH = hs.shift(1).rolling(p).max().values
    rmaxH = hs[::-1].shift(1).rolling(p).max().values[::-1]
    lminL = ls.shift(1).rolling(p).min().values
    rminL = ls[::-1].shift(1).rolling(p).min().values[::-1]
    for c in np.flatnonzero((H_ > lmaxH) & (H_ >= rmaxH)):
        if c + p < n:
            ph[c + p] = H_[c]
    for c in np.flatnonzero((L_ < lminL) & (L_ <= rminL)):
        if c + p < n:
            pl[c + p] = L_[c]
    return ph, pl


def ranges(df, kind, cme):
    Hh, Ll = df.high.values.astype(float), df.low.values.astype(float)
    n = len(Hh)
    if kind == "pivot":
        ph, pl = pivots(Hh, Ll, 5)
        rH, rL = np.full(n, np.nan), np.full(n, np.nan)
        cH = cL = np.nan
        for i in range(n):
            if not np.isnan(ph[i]):
                cH = ph[i]
            if not np.isnan(pl[i]):
                cL = pl[i]
            if not np.isnan(cH):
                cH = max(cH, Hh[i])
            if not np.isnan(cL):
                cL = min(cL, Ll[i])
            rH[i], rL[i] = cH, cL
        return rH, rL
    day = (df.t + pd.Timedelta(hours=6)).dt.date.values if cme else df.t.dt.date.values
    dd = pd.DataFrame({"day": day, "h": Hh, "l": Ll}).groupby("day").agg(h=("h", "max"), l=("l", "min"))
    dd["H20"] = dd.h.shift(1).rolling(20).max()
    dd["L20"] = dd.l.shift(1).rolling(20).min()
    m = pd.DataFrame({"day": day}).merge(dd[["H20", "L20"]], left_on="day", right_index=True, how="left")
    return m.H20.values, m.L20.values


def first_idx(mask):
    w = np.flatnonzero(mask)
    return int(w[0]) if len(w) else -1


def sample(df, tag, kind, cap, cme):
    Hh, Ll, C = (df[k].values.astype(float) for k in ("high", "low", "close"))
    A = atr14(Hh, Ll, C)
    rH, rL = ranges(df, kind, cme)
    n = len(C)
    rows, undecided = [], 0
    for s in range(50, n - 2, 3):
        hi, lo = rH[s], rL[s]
        if not (np.isfinite(hi) and np.isfinite(lo)) or hi <= lo or not (lo < C[s] < hi) or not np.isfinite(A[s]):
            continue
        e = min(n, s + 1 + cap)
        a = first_idx(Hh[s + 1:e] >= hi)
        b = first_idx(Ll[s + 1:e] <= lo)
        if a < 0 and b < 0:
            undecided += 1
            continue
        y = 1.0 if (a >= 0 and (b < 0 or a < b)) else 0.0 if (b >= 0 and (a < 0 or b < a)) else 0.5
        rows.append((tag, (C[s] - lo) / (hi - lo), y, (hi - lo) / A[s], e - s - 1, f"{tag}{s // 200}"))
    return rows, undecided


def summ(r, clu):
    m = r.mean()
    g = pd.Series(r - m).groupby(clu).sum().values
    se = math.sqrt((g ** 2).sum()) / len(r)
    return m, (m / se if se > 0 else float("nan"))


def _sha(path, ohlc_only=False):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for line in fh:
            if ohlc_only:
                line = b",".join(line.rstrip(b"\r\n").split(b",")[:5]) + b"\n"
            h.update(line)
    return h.hexdigest()


def resolve_inputs(root):
    """Return ({sym: path}, btc_path) from the first data root that holds all six pinned inputs; exit otherwise."""
    roots = [root] if root else [REPO_RAW, SP_STUDY]
    tried = []
    for r in roots:
        for cme_fmt, btc_rel in LAYOUTS:
            cme = {s: os.path.join(r, cme_fmt.format(sym=s, f=f)) for s, (f, _) in CME_INPUTS.items()}
            btc = os.path.join(r, btc_rel)
            if all(os.path.isfile(x) for x in list(cme.values()) + [btc]):
                bad = [s for s, (_, h) in CME_INPUTS.items() if _sha(cme[s]) != h]
                if _sha(btc) != BTC_FILE_SHA and _sha(btc, ohlc_only=True) != BTC_OHLC_SHA:
                    bad.append("BTC")
                if bad:
                    sys.exit(f"I2: input hash mismatch under {r} for {bad}; see the module docstring")
                return cme, btc
            tried.append(os.path.join(r, cme_fmt.split("/")[0]))
    sys.exit("I2: pinned inputs not found; tried " + ", ".join(tried) + ". See the module docstring.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", default=DEFAULT_ROOT)
    cme_paths, btc_path = resolve_inputs(ap.parse_args().data_root)
    sets = []
    for sym in ("ES", "NQ", "RTY", "YM", "CL"):
        d = pd.read_csv(cme_paths[sym])
        d["t"] = pd.to_datetime(d.datetime).dt.tz_localize("UTC").dt.tz_convert("America/New_York")
        sets.append(("CME1h", sym, d.reset_index(drop=True), 400, True))
    b = pd.read_csv(btc_path)
    b["t"] = pd.to_datetime(b.datetime)
    sets.append(("BTC1h", "BTC", b.reset_index(drop=True), 1500, False))

    print("I2. Premium/discount race re-baselined: study null p vs zero-drift horizon-conditioned F-34 null")
    print("    edge = mean(y) - mean(null), pp; z cluster-robust (200-bar blocks). s1 = 0.625 ATR14 per bar.")
    for grp in ("CME1h", "BTC1h"):
        for kind in ("pivot", "ipda20"):
            rows, und = [], 0
            for g, tag, d, cap, cme in sets:
                if g != grp:
                    continue
                r, u = sample(d, tag, kind, cap, cme)
                rows += r
                und += u
            R = pd.DataFrame(rows, columns=["tag", "p", "y", "W", "Tb", "clu"])
            W, T, p = R.W.values, R.Tb.values.astype(float), R.p.values
            base = {}
            for f in (0.8, 1.0, 1.25):
                s = S1 * f
                up = p_top_by_T(p * W, W, T, s)
                dn = p_top_by_T((1 - p) * W, W, T, s)
                base[f] = np.where(up + dn > 0, up / np.maximum(up + dn, 1e-300), p)
            tau = (S1 ** 2) * T / W ** 2
            print(f"\n{grp} {kind}: decided n = {len(R)}, undecided dropped = {und} "
                  f"({100 * und / (und + len(R)):.1f}%); W/ATR median {np.median(W):.1f} "
                  f"[p10 {np.percentile(W, 10):.1f}, p90 {np.percentile(W, 90):.1f}]; "
                  f"tau = s1^2 T / W^2 median {np.median(tau):.3f}")
            print("  zone       n      hit    null p  edge_p (z)      null F34  edge_F34 (z)    "
                  "F34 edge at s1 x0.8 / x1.25")
            for lo_, hi_, name in ZONES:
                k = (p > lo_) & (p <= hi_)
                if k.sum() < 30:
                    continue
                y, clu = R.y.values[k], R.clu.values[k]
                ep, zp = summ(y - p[k], clu)
                ef, zf = summ(y - base[1.0][k], clu)
                e08, _ = summ(y - base[0.8][k], clu)
                e125, _ = summ(y - base[1.25][k], clu)
                print(f"  {name:9s} {k.sum():6d}  {100 * y.mean():5.1f}  {100 * p[k].mean():5.1f}   "
                      f"{100 * ep:+5.1f} ({zp:+.1f})    {100 * base[1.0][k].mean():5.1f}    "
                      f"{100 * ef:+5.1f} ({zf:+.1f})      {100 * e08:+5.1f} / {100 * e125:+5.1f}")


if __name__ == "__main__":
    main()
