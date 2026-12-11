"""R10 red-team verification of E11 families A and L (MTF alignment, HTF leakage).

What this does (independently of the E11 author's own checks):
  1. Rebuilds the DAY and SCALP L=3 frames with e11lib from the data lab and compares every column with the stored
     out/frames_*_L3.pkl (data drift / non-determinism check).
  2. Re-implements the HTF reads from scratch in plain Python as a bar-by-bar STREAM (own session binning with
     pandas tz conversion, own online HTF aggregation, own pivot / close-rule structure state). At each chart bar it
     only uses bars <= t. Compares CONF / LEAK / candle-CONF with e11lib on every chart bar of every dataset.
     This tests correctness, not just causality (the author's prefix test proves causality only).
  3. Recomputes the four primary A statistics, the Holm adjustment, the 8 leak cells and the leak-flip table from
     the rebuilt frames with the author's scoring functions and compares them with out/mtf_L3.json.
  4. NEW: the A statistics under the Pine read the report tells the engine to SHIP ([1] + lookahead_on, i.e. the
     previous HTF bar's state on every chart bar of the current bin). The report asserted "this does not change any
     conclusion" without computing it.
  5. NEW: roll-gap sensitivity. E11 used unadjusted vendor-stitched futures (ES 1h has 4 roll jumps of ~50 points,
     the 2026 5m files one each). Frames are rebuilt with apexdata adjust='panama' where a confirmed roll table
     exists and the A statistics recomputed.
Outputs r10/out/r10_mtf.json.
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.argv = [sys.argv[0]]                       # e11_mtf parses argv[1] as the pivot length
import e11lib as E  # noqa: E402
import e11_mtf as M  # noqa: E402

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
T0 = time.time()
RES = {}


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


# --------------------------------------------------------------------------------------------- 2. stream re-impl
def local_minutes(t_ms, session):
    """(session origin key, minutes since session origin) using pandas tz conversion only."""
    # as_unit("ns"): pandas 3 returns microsecond resolution here; the asi8 arithmetic below is in ns. (The first
    # R10 run of 2026-12-03 omitted this and split every CME session at midnight New York -> spurious DAY mismatches.)
    ts = pd.to_datetime(t_ms, unit="ms", utc=True).as_unit("ns")
    if session == "CRYPTO_24x7":
        loc = ts.tz_localize(None)
        day = loc.normalize()
        m = ((loc - day).total_seconds() // 60).astype(int).to_numpy()
        return day.asi8, m, 1440
    loc = ts.tz_convert("America/New_York").tz_localize(None)
    day = loc.normalize()
    assert str(day.dtype) == "datetime64[ns]", day.dtype
    mins = ((loc - day).total_seconds() // 60).astype(int).to_numpy()
    # session day starts 18:00 NY of the previous calendar day
    origin = np.where(mins >= 18 * 60, day.asi8 + 18 * 3600 * 10**9, day.asi8 - 6 * 3600 * 10**9)
    m = np.where(mins >= 18 * 60, mins - 18 * 60, mins + 6 * 60)
    return origin, m, 23 * 60                    # session end 17:00 NY = 1380 min after 18:00


def stream_reads(df, chart_tf, htf, session, L=3, R=3):
    t = df["time"].to_numpy(); o = df["open"].to_numpy(); h = df["high"].to_numpy()
    lo_ = df["low"].to_numpy(); c = df["close"].to_numpy()
    origin, m, send = local_minutes(t, session)
    ctf = {"1h": 60, "5m": 5}[chart_tf]
    step = {"1D": None, "4h": 240, "1h": 60, "15m": 15}[htf]
    n = len(t)
    CONF = np.zeros(n, np.int8); PINE1 = np.zeros(n, np.int8); DCONF = np.zeros(n, np.int8)
    binid = np.zeros(n, np.int64)
    H, Lw, C, O = [], [], [], []           # completed HTF bars
    st = 0; lsh = np.nan; lsl = np.nan
    st_after = []                          # state after each pushed bin
    cur = None; acc = None; pushed = False; nb = -1; pine1 = 0; lastdir = 0

    def push(a):
        nonlocal st, lsh, lsl, lastdir
        O.append(a[0]); H.append(a[1]); Lw.append(a[2]); C.append(a[3])
        k = len(H) - 1
        i = k - R
        if i >= L:
            if H[i] > max(H[i - L:i]) and H[i] >= max(H[i + 1:i + R + 1]):
                lsh = H[i]
            if Lw[i] < min(Lw[i - L:i]) and Lw[i] <= min(Lw[i + 1:i + R + 1]):
                lsl = Lw[i]
        up = (not np.isnan(lsh)) and C[k] > lsh
        dn = (not np.isnan(lsl)) and C[k] < lsl
        if up and not dn:
            st = 1
        elif dn and not up:
            st = -1
        lastdir = int(np.sign(C[k] - O[k]))
        st_after.append(st)

    for j in range(n):
        mj = m[j]
        insess = mj < send
        if step is None:
            b = origin[j]; bend = send
        else:
            b = origin[j] + (mj // step) * step * 60 * 10**9
            bend = min((mj // step) * step + step, send)
        if b != cur:
            if cur is not None and not pushed:
                push(acc)                      # previous bin known complete once a new bin starts
            cur = b; acc = [o[j], h[j], lo_[j], c[j]]; pushed = False; nb += 1
            pine1 = st                         # [1] read: state of the last bin completed before this bin
            pdir = lastdir
        else:
            acc[1] = max(acc[1], h[j]); acc[2] = min(acc[2], lo_[j]); acc[3] = c[j]
        binid[j] = nb
        if insess and mj + ctf >= bend and not pushed:
            push(acc); pushed = True
        CONF[j] = st; DCONF[j] = lastdir; PINE1[j] = pine1
    if not pushed:
        push(acc)
    LEAK = np.array(st_after, np.int8)[binid]
    return dict(conf=CONF, leak=LEAK, dconf=DCONF, pine1=PINE1)


# --------------------------------------------------------------------------------------------- stats helpers
def a_stats(F, hi="HI_conf", lo="LO_conf", coefs=None):
    Dd = M.dir_rows(F, 12, hi, lo)
    Dl, coefs = M.dol_rows(F, hi, lo, coefs)
    out = {}
    for on, D in (("DIR", Dd), ("DOL", Dl)):
        out[on] = {s: M.delta(D, s, "rest") for s in ("IS", "OOS")}
    return out, coefs


def cmp(a, b, tol=1e-9):
    return abs(a - b) <= tol


def main():
    stored = json.load(open(os.path.join(EXP, "out", "mtf_L3.json")))
    RES["checks"] = {}
    frames = {}
    for hn, spec in M.HIER.items():
        fr = []
        for rid, st, en in spec["ds"]:
            F, _ = E.build_frame(rid, spec["tf"], spec["rows"], st, en, L=3, R=3, block=spec["block"])
            fr.append(F)
        F = pd.concat(fr, ignore_index=True)
        frames[hn] = F
        log(hn, "rebuilt", len(F))
        # 1. column-by-column identity with the stored frames
        S = pd.read_pickle(os.path.join(EXP, "out", f"frames_{hn}_L3.pkl"))
        same_shape = S.shape == F.shape
        diffs = {}
        if same_shape:
            for col in S.columns:
                a = S[col].to_numpy(); b = F[col].to_numpy()
                if a.dtype.kind == "f":
                    eq = (a == b) | (np.isnan(a) & np.isnan(b))
                else:
                    eq = a.astype(str) == b.astype(str) if a.dtype == object or b.dtype == object else a == b
                nd = int((~np.asarray(eq)).sum())
                if nd:
                    diffs[col] = nd
        RES["checks"][f"{hn}_frame_identical"] = dict(same_shape=bool(same_shape), stored=list(S.shape),
                                                       rebuilt=list(F.shape), cols_differing=diffs)
        log(hn, "frame identical:", same_shape and not diffs, diffs)

    # 2. independent stream re-implementation of the HTF reads
    RES["stream"] = []
    pine_cols = {}
    for hn, spec in M.HIER.items():
        F = frames[hn]
        for rid, st, en in spec["ds"]:
            df = E.load(rid, spec["tf"], st, en)
            sess = E.session_of(rid)
            sub = F[F.rid == rid]
            assert len(sub) == len(df) and (sub.time.to_numpy() == df.time.to_numpy()).all()
            for name, htf in spec["rows"]:
                r = stream_reads(df, spec["tf"], htf, sess)
                row = dict(hier=hn, rid=rid, row=name, htf=htf, n=len(df))
                for k_s, k_f in (("conf", "conf"), ("leak", "leak"), ("dconf", "dconf")):
                    row[f"mismatch_{k_s}"] = int((r[k_s] != sub[f"{name}_{k_f}"].to_numpy()).sum())
                row["pine1_ne_conf"] = int((r["pine1"] != sub[f"{name}_conf"].to_numpy()).sum())
                RES["stream"].append(row)
                pine_cols.setdefault(hn, {}).setdefault(name, []).append(pd.Series(r["pine1"], index=sub.index))
                log("stream", hn, rid, name, {k: v for k, v in row.items() if k.startswith(("mism", "pine"))})

    # 3. recompute primaries, Holm, leak cells and the leak flip from the rebuilt frames
    RES["A"] = {}
    ps = []
    coefs_all = {}
    for hn in ("DAY", "SCALP"):
        F = frames[hn]
        a, coefs = a_stats(F)
        coefs_all[hn] = coefs
        RES["A"][hn] = a
        for on in ("DIR", "DOL"):
            for s in ("IS", "OOS"):
                mine = a[on][s]; theirs = stored[hn][on]["delta_rest"][s]
                ok = all(cmp(mine[k], theirs[k]) for k in ("est", "lo", "hi", "p")) and mine["n1"] == theirs["n1"]
                RES["checks"][f"A_{hn}_{on}_{s}_match"] = bool(ok)
            ps.append(a[on]["OOS"]["p"])
        log(hn, "A", {on: {k: round(v, 4) for k, v in a[on]["OOS"].items() if k in ("est", "lo", "hi", "p")}
                      for on in ("DIR", "DOL")})
    rej, padj = E.AS.holm([ps[0], ps[1], ps[2], ps[3]])
    RES["holm"] = dict(p=ps, p_holm=list(map(float, padj)))
    RES["checks"]["holm_match"] = bool(np.allclose(padj, stored["holm"]["p_holm"]))
    RES["leak"] = {}
    for hn in ("DAY", "SCALP"):
        F = frames[hn]
        for r in ("HI", "LO"):
            for f in ("struct", "candle"):
                lc = M.leak_cells(F, r, f)
                o = lc["OOS"]["LEAK_minus_CONF"]; so = stored[hn]["leak"][f"{r}_{f}"]["OOS"]["LEAK_minus_CONF"]
                RES["leak"][f"{hn}_{r}_{f}"] = dict(LEAK_minus_CONF=o, DEV_minus_CONF=lc["OOS"]["DEV_minus_CONF"],
                                                    n=lc["OOS"]["n"], match=bool(cmp(o["est"], so["est"])))
        for var in ("leak", "dev"):
            a, _ = a_stats(F, f"HI_{var}", f"LO_{var}", coefs_all[hn])
            RES.setdefault("A_with", {})[f"{hn}_{var}"] = a
            for on in ("DIR", "DOL"):
                RES["checks"][f"A_with_{var}_{hn}_{on}_match"] = bool(
                    cmp(a[on]["OOS"]["est"], stored[hn][f"A_with_{var}"][on]["OOS"]["est"]))
    log("leak + flip recomputed")

    # 4. NEW: the shipped Pine read ([1] + lookahead_on)
    RES["A_pine1"] = {}
    for hn in ("DAY", "SCALP"):
        F = frames[hn].copy()
        for name in ("HI", "LO"):
            F[f"{name}_pine1"] = pd.concat(pine_cols[hn][name]).sort_index().to_numpy()
        a, _ = a_stats(F, "HI_pine1", "LO_pine1", coefs_all[hn])
        RES["A_pine1"][hn] = a
        RES["A_pine1"][f"{hn}_share_bars_differing_from_conf"] = {
            n_: float((F[f"{n_}_pine1"] != F[f"{n_}_conf"]).mean()) for n_ in ("HI", "LO")}
        log(hn, "A pine1", {on: {k: round(v, 4) for k, v in a[on]["OOS"].items() if k in ("est", "lo", "hi", "p")}
                            for on in ("DIR", "DOL")})
    ps1 = [RES["A_pine1"][h][o]["OOS"]["p"] for h in ("DAY", "SCALP") for o in ("DIR", "DOL")]
    RES["A_pine1"]["holm"] = list(map(float, E.AS.holm(ps1)[1]))

    # 5. NEW: roll-gap sensitivity (panama-adjusted where a confirmed roll table exists)
    orig_load = E.load

    def load_adj(rid, tf, start=None, end=None):
        try:
            df = E.AD.load(rid, tf, clean=True, start=start, end=end, adjust="panama")
            RES.setdefault("panama_used", {})[f"{rid}_{tf}"] = True
        except (ValueError, KeyError):
            df = E.AD.load(rid, tf, clean=True, start=start, end=end)
            RES.setdefault("panama_used", {})[f"{rid}_{tf}"] = False
        return df[["time", "open", "high", "low", "close"]].dropna().reset_index(drop=True)

    E.load = load_adj
    RES["A_panama"] = {}
    for hn, spec in M.HIER.items():
        fr = []
        for rid, st, en in spec["ds"]:
            if rid in ("BTC", "NQL"):         # spot / back-adjusted already: reuse
                fr.append(frames[hn][frames[hn].rid == rid])
                continue
            F, _ = E.build_frame(rid, spec["tf"], spec["rows"], st, en, L=3, R=3, block=spec["block"])
            fr.append(F)
        F = pd.concat(fr, ignore_index=True)
        a, _ = a_stats(F)
        RES["A_panama"][hn] = a
        # how many chart-bar states changed
        RES["A_panama"][f"{hn}_share_changed"] = {
            col: float((F[col].to_numpy() != frames[hn][col].to_numpy()).mean()) for col in ("c", "HI_conf", "LO_conf")}
        log(hn, "A panama", {on: {k: round(v, 4) for k, v in a[on]["OOS"].items() if k in ("est", "lo", "hi", "p")}
                             for on in ("DIR", "DOL")}, RES["A_panama"][f"{hn}_share_changed"])
    E.load = orig_load
    json.dump(RES, open(os.path.join(OUT, "r10_mtf.json"), "w"), indent=1,
              default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    log("done")


if __name__ == "__main__":
    main()
