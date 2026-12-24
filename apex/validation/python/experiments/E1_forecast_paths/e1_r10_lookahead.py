"""E1 · R10 (red-team verifier). Usage: python3 -I e1_r10_lookahead.py SERIES N   e.g. NQ_1h 3500
End-to-end lookahead test for e1_run.run():
replace every bar after N by an unrelated synthetic random walk (same timestamps), rerun the whole
walk-forward pipeline and require that every WF forecast (all methods, all H, all band anchors j)
at origins t <= N is bit-identical to the run on the real data."""
import sys, os, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # experiment code dir
import e1_run as R

series, N = sys.argv[1], int(sys.argv[2])
orig_load = R.load


def load_perturbed(s):
    d = orig_load(s)
    rng = np.random.default_rng(7)
    c0 = d['close'].iloc[N]
    m = len(d) - N - 1
    r = rng.standard_t(3, m) * 0.004
    c = c0 * np.exp(np.cumsum(r))
    o = np.r_[c0, c[:-1]] * np.exp(rng.normal(0, 0.0005, m))
    hi = np.maximum(o, c) * np.exp(np.abs(rng.normal(0, 0.002, m)))
    lo = np.minimum(o, c) * np.exp(-np.abs(rng.normal(0, 0.002, m)))
    d.loc[N + 1:, 'open'] = o; d.loc[N + 1:, 'close'] = c
    d.loc[N + 1:, 'high'] = hi; d.loc[N + 1:, 'low'] = lo
    d.loc[N + 1:, 'volume'] = rng.integers(1, 1000, m)
    return d


res = {}
for tag, loader in (('real', orig_load), ('pert', load_perturbed)):
    R.OUT = tempfile.mkdtemp(prefix=f'e1pert_{tag}_')
    R.load = loader
    R.run(series)
    res[tag] = dict(np.load(os.path.join(R.OUT, f'{series}.npz')))
org = res['real']['org']
keep = org <= N
assert np.array_equal(org, res['pert']['org'])
bad, checked, changed_after = [], 0, 0
for k in res['real']:
    if k.startswith('WF_dT_') or k.startswith('WF_dJ_') or k.startswith('sig_'):
        a, b = res['real'][k], res['pert'][k]
        checked += 1
        if not np.array_equal(a[keep], b[keep], equal_nan=True):
            bad.append((k, int(np.sum(a[keep] != b[keep]))))
        if not np.array_equal(a[~keep], b[~keep], equal_nan=True):
            changed_after += 1
print(series, 'N', N, 'origins <= N:', int(keep.sum()), 'arrays checked', checked,
      'arrays differing at t<=N:', bad or 'none', '| arrays that do change after N (sanity):', changed_after)
