"""RT_math (Phase 4 maths red team), 2026-12-03. Reproduces the two simulation facts cited in
APEX_ARCHITECTURE.md §10.5 and APEX_MATHEMATICS.md B12.3:
 Part 1: design effect of S = Σ(y − p) for a calibrated zero-drift probe stream (H = 60, S_p = 5, W = 10,000
         bars) and the bias of the block-cluster variance V at W_blk = 120 / 288 / 400 / 1,000 bars.
 Part 2: gate clause (c) [overall equivalence] with clause (e) written as "no PROVEN cell bias" vs as an
         equivalence for the current cell, under a one-tercile or one-session prior bias, OE50 per bucket as built.
Simulator: Gaussian increments 0.625 ATR per bar (ATR fixed at 1), 4 sub-steps per bar for high/low; probes at
the 7 bucket midpoints on both sides at every issue bar. Pure numpy; seeds fixed. Runtime a few minutes.
Run: $SP/apexvenv/bin/python -I apex/APEX_TESTS/math/rt_math_gate_sim.py
"""
import numpy as np, math
from numpy.lib.stride_tricks import sliding_window_view as swv
rng = np.random.default_rng(20261203)
H, Sp, N, nsub, sig = 60, 5, 10000, 4, 0.625
mids = np.array([0.5, 1.0, 1.5, 2.125, 3.0, 4.25, 5.5])
nstream = 400
Y_all = []   # per stream: (n_issue, 2, 7) outcomes
for s in range(nstream):
    inc = rng.normal(0, sig/np.sqrt(nsub), size=(N, nsub))
    path = np.cumsum(inc.ravel()).reshape(N, nsub)
    close = path[:, -1]
    hi = path.max(axis=1); lo = path.min(axis=1)
    issue = np.arange(0, N - H, Sp)
    fmax = swv(hi[1:], H)[issue]     # bars issue+1 .. issue+H
    fmin = swv(lo[1:], H)[issue]
    up = fmax.max(axis=1) - close[issue]; dn = close[issue] - fmin.min(axis=1)
    y = np.stack([(up[:, None] > mids[None, :]), (dn[:, None] > mids[None, :])], axis=1).astype(np.int8)
    Y_all.append(y)
Y = np.stack(Y_all)                   # (stream, issue, side, bucket)
p = Y.mean(axis=(0, 1, 2))            # calibrated truth per bucket (both sides pooled)
print("p_true per bucket:", np.round(p, 3))
R = Y - p[None, None, None, :]
nI = Y.shape[1]
def stats(sel_buckets, label):
    r = R[:, :, :, sel_buckets]                       # stream, issue, side, b
    per_issue = r.sum(axis=(2, 3))                    # residual sum per issue bar
    nrec = r.shape[2] * r.shape[3] * nI
    S = per_issue.sum(axis=1)
    pq = (p[sel_buckets] * (1 - p[sel_buckets])).sum() * 2 * nI
    deff = S.var(ddof=1) / pq
    out = [f"{label}: records/stream {nrec}, deff(true) {deff:.1f}"]
    for Wb in (2*H, 288, 400, 1000):
        g = (np.arange(nI) * Sp) // Wb
        G = g.max() + 1
        Eg = np.stack([per_issue[:, g == j].sum(axis=1) for j in range(G)], axis=1)   # stream x G
        Ng = np.array([(g == j).sum() for j in range(G)]) * r.shape[2] * r.shape[3]
        ebar = S / nrec
        V = G / (G - 1) * ((Eg - Ng[None, :] * ebar[:, None]) ** 2).sum(axis=1)
        out.append(f"W_blk {Wb:4}: G {G}, mean V / Var(S) = {V.mean()/S.var(ddof=1):.2f}")
    print(" | ".join(out))
    return deff
d14 = stats(np.arange(7), "14 probes/issue bar")
d7 = stats(np.array([0, 2, 4, 6]), "8 probes/issue bar (buckets 1,3,5,7)")
d1 = stats(np.array([1]), "2 probes/issue bar (bucket 2)")

print("--- Part 2 ---")
rng = np.random.default_rng(7)
rho, alpha = 10.0, 0.05
u = lambda v: math.sqrt((v + rho) * math.log((v + rho) / (rho * alpha ** 2)))
def sim(N):
    inc = rng.normal(0, sig / np.sqrt(nsub), size=(N, nsub)); path = np.cumsum(inc.ravel()).reshape(N, nsub)
    close, hi, lo = path[:, -1], path.max(1), path.min(1)
    issue = np.arange(0, N - H, Sp)
    up = swv(hi[1:], H)[issue].max(1) - close[issue]; dn = close[issue] - swv(lo[1:], H)[issue].min(1)
    y = np.stack([(up[:, None] > mids), (dn[:, None] > mids)], 1).astype(float)   # issue, side, bucket
    return issue, y
def markov_labels(n, k=3, stay=1 - 1 / 40):
    lab = np.empty(n, int); lab[0] = rng.integers(k)
    sw = rng.random(n) > stay; nxt = rng.integers(1, k, n)
    for i in range(1, n): lab[i] = (lab[i - 1] + nxt[i]) % k if sw[i] else lab[i - 1]
    return lab
def session_labels(issue, barsPerDay=288):
    tod = (issue % barsPerDay) / barsPerDay   # Asia 25%, London 20%, NY 40%, other 15%
    return np.where(tod < 0.25, 0, np.where(tod < 0.45, 1, np.where(tod < 0.85, 2, 3)))
def gate(issue, y, cell, biased_cell, delta, Wb=288):
    nI = len(issue); pt = np.broadcast_to(p, y.shape)
    pp = pt + delta * (cell == biased_cell)[:, None, None] if biased_cell is not None else pt + delta
    pp = np.clip(pp, 0.01, 0.99)
    nb = np.full(7, 2.0 * nI); Kb = y.sum((0, 1)); Eb = pp.sum((0, 1))
    shift = (Kb - Eb) / (50 + nb)
    pd = np.clip(pp + shift, 0.01, 0.99)
    r = y - pd; per_issue = r.sum((1, 2)); n = r.size
    g = (issue // Wb); G = g.max() + 1
    def cs(mask_issue):
        ri = per_issue * mask_issue; nn = mask_issue.sum() * 14
        S = ri.sum(); Eg = np.bincount(g, ri, G); Ng = np.bincount(g, mask_issue * 14.0, G); eb = S / nn
        V = G / (G - 1) * ((Eg - Ng * eb) ** 2).sum()
        return S / nn, u(V) / nn, nn, V / (pd[mask_issue.astype(bool)] * (1 - pd[mask_issue.astype(bool)])).sum()
    citl, hw, nn, deff = cs(np.ones(nI))
    c_pass = abs(citl) + hw <= 0.05
    out = dict(c_pass=c_pass, deff=deff)
    if biased_cell is not None:
        m = (cell == biased_cell).astype(float)
        cg, hg, ng, _ = cs(m)
        out["e_fires"] = abs(cg) - hg > 0.05                  # ARCH clause (e): proven bias
        out["e_equiv_pass"] = abs(cg) + hg <= 0.05            # proposed: equivalence in the current cell
        out["citl_true_cell"] = (pt - pd)[m.astype(bool)].mean()
    return out
for N in (10000, 20000):
    for kind in ("tercile", "session"):
        for delta in (0.10, -0.10, 0.07):
            res = []
            for s in range(150):
                issue, y = sim(N)
                cell = markov_labels(len(issue)) if kind == "tercile" else session_labels(issue)
                bc = 2
                res.append(gate(issue, y, cell, bc, delta))
            cp = np.mean([r["c_pass"] for r in res]); ef = np.mean([r["e_fires"] for r in res])
            fl = np.mean([r["c_pass"] and not r["e_fires"] and abs(r["citl_true_cell"]) > 0.05 for r in res])
            eq = np.mean([r["c_pass"] and r["e_equiv_pass"] for r in res])
            fl_eq = np.mean([r["c_pass"] and r["e_equiv_pass"] and abs(r["citl_true_cell"]) > 0.05 for r in res])
            ct = np.mean([r["citl_true_cell"] for r in res]); dd = np.mean([r["deff"] for r in res])
            print(f"N {N} {kind:7} delta {delta:+.2f}: deff {dd:.1f}  (c) pass {cp:.2f}  (e) fires {ef:.2f}  true CITL in cell {ct:+.3f}  "
                  f"FALSE LABEL at end (ARCH gate, bar in that cell) {fl:.2f}  | equivalence-(e) gate ON {eq:.2f}, false {fl_eq:.2f}")
    # availability of the equivalence variant on calibrated streams
    res = []
    for s in range(150):
        issue, y = sim(N); cell = markov_labels(len(issue))
        res.append(gate(issue, y, cell, 0, 0.0))
    print(f"N {N} calibrated: (c) pass {np.mean([r['c_pass'] for r in res]):.2f}; equivalence-(e) also passes in a tercile {np.mean([r['c_pass'] and r['e_equiv_pass'] for r in res]):.2f}")
