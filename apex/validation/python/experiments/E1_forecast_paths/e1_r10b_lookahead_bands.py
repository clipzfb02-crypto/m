"""E1 · R10 second pass (red-team verifier). Usage: python3 -I e1_r10b_lookahead_bands.py SERIES N [SERIES N ...]
End-to-end no-lookahead test of the forecast AND band pipeline (e1_run.run + e1_eval.bands_series).
Every bar after N is replaced by an unrelated synthetic random walk (same timestamps). Requirements:
  1. every WF forecast array (all methods, all H, all anchors j, clock sigma) is bit-identical at origins t <= N;
  2. every band edge (q10, q50, q90 times scale) of U0-U4 for the RW and g centres, W = 2000 and the
     post-hoc expanding window, is bit-identical at origins t <= N (a band at t may use only residuals
     realized by bar t);
  3. sanity: the arrays do change after N (so the test can fail).
Temporary outputs go to the system temp dir and are not kept.
"""
import sys, os, tempfile, shutil
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e1_run as R   # noqa: E402
import e1_eval as E  # noqa: E402

orig_load = R.load


def perturbed_loader(N):
    def load(s):
        d = orig_load(s)
        rng = np.random.default_rng(11)
        c0 = d['close'].iloc[N]
        m = len(d) - N - 1
        c = c0 * np.exp(np.cumsum(rng.standard_t(3, m) * 0.004))
        o = np.r_[c0, c[:-1]]
        d.loc[N + 1:, 'open'] = o
        d.loc[N + 1:, 'close'] = c
        d.loc[N + 1:, 'high'] = np.maximum(o, c) * np.exp(np.abs(rng.normal(0, 0.002, m)))
        d.loc[N + 1:, 'low'] = np.minimum(o, c) * np.exp(-np.abs(rng.normal(0, 0.002, m)))
        return d
    return load


def band_edges(z, m, W):
    cap = {}
    orig = E.band_scores

    def grab(r, scale, Q, A):
        cap.setdefault('x', []).append(np.c_[Q[:, 0] * scale, Q[:, 1] * scale, Q[:, 2] * scale])
        return orig(r, scale, Q, A)
    E.band_scores = grab
    try:
        res = E.bands_series(z, m, W)
    finally:
        E.band_scores = orig
    return dict(zip(res.keys(), cap['x']))


def check(series, N):
    out = {}
    dirs = []
    for tag, loader in (('real', orig_load), ('pert', perturbed_loader(N))):
        R.OUT = tempfile.mkdtemp(prefix=f'e1r10b_{tag}_')
        dirs.append(R.OUT)
        R.load = loader
        R.run(series)
        out[tag] = dict(np.load(os.path.join(R.OUT, f'{series}.npz')))
    R.load = orig_load
    a, b = out['real'], out['pert']
    keep = a['org'] <= N
    bad, n_arr, changed = [], 0, 0
    for k in a:
        if k.startswith(('WF_dT_', 'WF_dJ_', 'sig_')):
            n_arr += 1
            if not np.array_equal(a[k][keep], b[k][keep], equal_nan=True):
                bad.append(k)
            if not np.array_equal(a[k][~keep], b[k][~keep], equal_nan=True):
                changed += 1
    nb, bbad, bchanged = 0, [], 0
    for m in ('rw', 'g'):
        for W in (2000, 'exp'):
            ea, eb = band_edges(a, m, W), band_edges(b, m, W)
            for key in ea:
                nb += 1
                x, y = ea[key], eb[key]
                if not np.array_equal(x[keep], y[keep], equal_nan=True):
                    bbad.append((m, W) + key)
                if not np.array_equal(x[~keep], y[~keep], equal_nan=True):
                    bchanged += 1
    for d in dirs:
        shutil.rmtree(d, ignore_errors=True)
    print(f'{series} N={N}: origins<=N {int(keep.sum())} of {len(keep)} | forecast arrays {n_arr}, differing at t<=N: '
          f'{bad or "none"}, changed after N: {changed} | band-edge arrays {nb}, differing at t<=N: {bbad or "none"}, '
          f'changed after N: {bchanged}', flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    for i in range(0, len(a), 2):
        check(a[i], int(a[i + 1]))
