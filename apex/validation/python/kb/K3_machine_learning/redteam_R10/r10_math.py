"""R10 red team of K3: independent recomputation of the document's closed-form numbers (no market data).
Each block re-derives a number quoted in MACHINE_LEARNING.md from first principles, not from the author's code.
Usage: python -I r10_math.py  -> out/r10_math.json"""
import json
import math
import os

import numpy as np
from scipy.stats import binom, norm

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
R = {}

# D3: design effect of overlapping H-bar labels under a Gaussian random walk.
H = 20
rho_sum = [1 - i / H for i in range(1, H)]
R["D3_DE_return_sums"] = 1 + 2 * sum(rho_sum)                                   # exactly H
# sign labels: corr(sign X, sign Y) = (2/pi) arcsin(rho) for a bivariate normal
rho_sign = [2 / math.pi * math.asin(r) for r in rho_sum]
R["D3_DE_sign_labels"] = 1 + 2 * sum(rho_sign)
# simulation check of the sign-label DE (variance of the mean of overlapping sign labels)
rng = np.random.default_rng(7)
n, reps = 4000, 3000
means = []
for _ in range(reps):
    e = rng.standard_normal(n + H)
    cs = np.cumsum(e)
    s = np.sign(cs[H:] - cs[:-H])
    means.append(s.mean())
R["D3_DE_sign_labels_sim"] = float(np.var(means) * n)   # Var(sign)=1, so n*Var(mean) = DE
R["D3_indep_labels_NQL_1h_test_5205"] = {"DE=H": 5205 / H, "DE=sign": 5205 / R["D3_DE_sign_labels"]}

# D4: AUC SE under H0 (exact Mann-Whitney variance) and the 80%-power MDE.
pw = {}
for neff in (250, 1000, 4000, 16000):
    n1 = n0 = neff / 2
    se = math.sqrt((n1 + n0 + 1) / (12 * n1 * n0))
    pw[str(neff)] = dict(se=se, mde=0.5 + (norm.ppf(0.975) + norm.ppf(0.8)) * se)
R["D4_power"] = pw

# D5: fundamental law arithmetic.
breadth_fut = 23 * 250 / 20
R["D5"] = dict(breadth_futures=breadth_fut, IR_fut_IC002=0.02 * math.sqrt(breadth_fut),
               breadth_xs=3000 * 12, IR_xs_IC002=0.02 * math.sqrt(3000 * 12),
               ratio_sqrt=math.sqrt(3000 * 12 / breadth_fut))

# D2: Gaussian MI of a correlation and the oracle log-loss gain share.
R["D2"] = {str(ic): dict(mi=-0.5 * math.log(1 - ic * ic), share_of_ln2=-0.5 * math.log(1 - ic * ic) / math.log(2))
           for ic in (0.02, 0.05, 0.10)}

# D6: df/(2 n_eff) excess.
R["D6"] = dict(excess=15 / (2 * 500), share=15 / (2 * 500) / math.log(2))

# D7: exact expected KL excess of the Laplace kNN vote, independent implementation.
d7 = {}
for k in (16, 32, 63, 126, 200):
    row = {}
    for p in (0.3, 0.5, 0.7):
        s = np.arange(k + 1)
        w = binom.pmf(s, k, p)
        q = (s + 1) / (k + 2)
        kl = p * np.log(p / q) + (1 - p) * np.log((1 - p) / (1 - q))
        row[str(p)] = dict(exact=float((w * kl).sum()), approx=k / (2 * (k + 2) ** 2))
    d7[str(k)] = row
R["D7_knn_laplace_excess"] = d7

# kNN radius scaling: the k-NN ball radius scales as (k/n)^(1/F) (uniform density). Numeric check, F = 15.
F, nn_ = 15, 250
X = rng.random((nn_, F))
q = rng.random((200, F))
d = np.sqrt(((q[:, None, :] - X[None, :, :]) ** 2).sum(2))
d.sort(1)
R["knn_radius_F15_n250"] = dict(median_nearest=float(np.median(d[:, 0])), median_16th=float(np.median(d[:, 15])),
                                median_pairwise=float(np.median(d)),
                                ratio_16th_to_typical=float(np.median(d[:, 15]) / np.median(d)))

# LSTM/GRU parameter and cost arithmetic.
R["LSTM"] = dict(params_H32_F15=4 * (32 * (32 + 15) + 32), madds_H16_F15=4 * 16 * (16 + 15),
                 nonlin_calls_H16=3 * 16 + 16 + 16, labels_per_param=(50000 / 20) / (4 * (32 * 47 + 32)))

# RL: steps to separate per-step Sharpe s from 0 at z = 2.
R["RL_steps_s002"] = (2 / 0.02) ** 2

# Bailey et al. MinBTL: expected max of N iid N(0,1) and the years for an annual SR of 1.
g = 0.5772156649
for N in (45,):
    em = (1 - g) * norm.ppf(1 - 1 / N) + g * norm.ppf(1 - 1 / (N * math.e))
    R["MinBTL_N45_years_SR1"] = em ** 2

# GKX transfer arithmetic (5.F 1-2)
R["GKX_transfer"] = dict(sqrt_ratio=math.sqrt(12 * 3000 / 290), rows_3y_1h=3 * 250 * 23, indep_3y=3 * 250 * 23 / 20)

# Token budget estimate (3.0): nodes held by 100,256 tokens at 5-10 tokens per node.
R["token_nodes"] = dict(lo=100256 / 10, hi=100256 / 5, forest_500x1000=500 * 1000)

json.dump(R, open(os.path.join(OUT, "r10_math.json"), "w"), indent=1)
print(json.dumps(R, indent=1))
