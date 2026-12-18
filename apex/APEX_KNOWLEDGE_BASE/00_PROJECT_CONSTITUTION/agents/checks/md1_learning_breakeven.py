"""Agent-07 check MD1: when does on-chart learning beat a frozen prior? (log-loss break-even of calibration learners)

Purpose. The engine ships frozen offline-fitted predictive weights (the NONE prior F-28, the RESEARCH logit F-29) and
one bounded on-chart learner, OE50 (MATH F-50: per distance bucket, shift_b = (K_b - E_b)/(50 + n_b), added to the
prior in probability space). Experiments report: OE50 costs +0.33 % to +1.32 % log loss where the prior is already
right and repairs a wrong prior (E4 R4); continued on-chart learning on top of a good frozen fit hurts (KB19 T2, SGD-W);
LR15's margin over the 6-parameter HEUR2 is about 1 % (E15). This check is pure arithmetic and simulation on synthetic
data (no market data). It quantifies the trade-off those results imply:

  Part 1  exact cost of a constant logit error delta in a probability p:
          KL(Bern(p) || Bern(sigmoid(logit p + delta))) in nats, against the second-order form 0.5 * delta^2 * p(1-p),
          and as a share of the entropy H(p) (the oracle's log loss);
  Part 2  the break-even error a learner with k free parameters must face before it pays for itself:
          0.5 * delta^2 * p(1-p) = k / (2 n_eff)  =>  delta* = sqrt(k / (n_eff p(1-p))), printed in logit and in pp;
          plus the cost of the intercept errors E15 reports (median Test CITL, logit units, e15analyze.citl);
  Part 3  a prequential simulation (predict, then learn from the resolved outcome) of seven distance buckets with true
          touch probabilities 0.85 ... 0.25, comparing, against the oracle:
            FROZEN    the prior, never updated;
            OE50      per-bucket shrunk shift, m = 50 (MATH F-50, without the PAV projection; for a monotone truth the
                      projection can only shorten the weighted L2 distance to it, so omitting it errs against OE50);
            GLOBAL50  one shrunk shift for all buckets, m = 50 (an intercept-only learner);
            PLATT2    two-parameter logistic recalibration a + b * logit(prior), ridge lambda = 10 towards (0, 1)
                      (about the Fisher information of 50 outcomes at p(1-p) = 0.2, matching m = 50), refitted by
                      Newton every 50 resolved outcomes; NOT the gated Platt of atlas 13 R8-G (no gate here);
            EMP       per-bucket Laplace rate (K_b + 1)/(n_b + 2), i.e. learning from zero with no prior;
            OE50D     OE50 with its prior weight counted in independent outcomes: m = 50 * c (identical to OE50 when
                      c = 1); a variant that knows the design effect, for the deff-scaled proposal (not shipped);
          for priors that are right (delta 0), off by a constant logit delta in {0.1, 0.2, 0.4}, or over-confident
          (prior logit = logit(p)/0.7, i.e. true calibration slope 0.7, inside the 0.58-0.80 p0 measured at H = 5 by
          agent 05 QM1); stream lengths n in {500, 2000, 8000}; and dependence: c = 1 (independent outcomes) or c = 10
          (outcomes arrive in clusters of 10 identical labels, all predicted before any of them resolves: the
          overlapping-label case, design effect 10).
          Reported: mean excess log loss over the oracle, as % of the oracle's log loss, and each learner minus FROZEN
          as % of FROZEN's log loss (positive = the learner costs), with the share of replications where the learner
          beats FROZEN.
  Part 4  the smallest log-loss excess a forecast with calibration-in-the-large error c (in probability units) can
          have: with logit errors delta_i, CITL = E[delta p(1-p)] to first order, and by Cauchy-Schwarz
          E[delta^2 p(1-p)] >= CITL^2 / E[p(1-p)], with equality for a uniform shift. So the excess is at least
          0.5 * c^2 / E[p(1-p)] nats. Applied to atlas 13 R8-G's broken GC 1h base (CITL -6.0 pp on all probes,
          -4.25 pp after the first 300) to ask how much of the gated online Platt's +5.59 % a level error can explain.

Run from the repository root (numpy only; recorded run with numpy 2.5.3):
  python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/md1_learning_breakeven.py \
      > apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/md1_learning_breakeven.out.txt
"""
import math
import sys

import numpy as np

SEED = 20261216
R = 200                       # replications per configuration
PTRUE = np.linspace(0.85, 0.25, 7)
M_OE = 50.0
LAM = 10.0
REFIT_EVERY = 50              # resolved outcomes between PLATT2 refits
LEARNERS = ["ORACLE", "FROZEN", "OE50", "GLOBAL50", "PLATT2", "EMP", "OE50D"]


def logit(p):
    return np.log(p / (1.0 - p))


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def clip(p):
    return np.clip(p, 0.01, 0.99)


def bern_kl(p, q):
    return p * math.log(p / q) + (1 - p) * math.log((1 - p) / (1 - q))


def bern_h(p):
    return -(p * math.log(p) + (1 - p) * math.log(1 - p))


def part1():
    print("PART 1  cost of a constant logit error delta: KL(p || sigmoid(logit p + delta)), nats and % of H(p)")
    print(f"{'p':>5} {'delta':>6} {'KL exact':>10} {'0.5d2p(1-p)':>12} {'ratio':>6} {'% of H(p)':>10}")
    for p in (0.10, 0.25, 0.50, 0.75):
        for d in (0.05, 0.10, 0.20, 0.40):
            q = 1 / (1 + math.exp(-(math.log(p / (1 - p)) + d)))
            kl = bern_kl(p, q)
            ap = 0.5 * d * d * p * (1 - p)
            print(f"{p:5.2f} {d:6.2f} {kl:10.6f} {ap:12.6f} {kl / ap:6.3f} {100 * kl / bern_h(p):9.3f}%")
    print()


def part2():
    print("PART 2  break-even logit error delta* = sqrt(k / (n_eff p(1-p))) at which k fitted parameters pay for")
    print("        themselves (fixed-n out-of-sample estimation cost k/(2 n_eff) nats = bias cost 0.5 delta^2 p(1-p));")
    print("        pp shown at p = 0.5 (dp ~ p(1-p) delta)")
    print(f"{'k':>3} " + " ".join(f"{'n_eff ' + str(n):>18}" for n in (100, 300, 1000, 5000)))
    for k in (1, 2, 7, 16):
        cells = []
        for n in (100, 300, 1000, 5000):
            dstar = math.sqrt(k / (n * 0.25))
            cells.append(f"{dstar:6.3f} ({100 * 0.25 * dstar:4.1f} pp)")
        print(f"{k:3d} " + " ".join(f"{c:>18}" for c in cells))
    print()
    print("        cost of the median Test intercept errors E15 reports (CITL in logit units, target a20), using")
    print("        0.5 delta^2 E[p(1-p)] with the model's Test Brier score as a proxy for E[p(1-p)]:")
    for name, citl, brier, ll in (("HEUR1", 0.086, 0.2071, 0.6049), ("HEUR2", 0.057, 0.1953, 0.5743),
                                  ("LR15", 0.073, 0.1923, 0.5672)):
        cost = 0.5 * citl * citl * brier
        print(f"        {name:6s} CITL {citl:+.3f}  -> {cost:.6f} nats = {100 * cost / ll:.3f} % of its log loss {ll}")
    print()


def platt_fit(K, N, x, a, b):
    """Ridge MLE of logit p = a + b x on grouped counts; vectorised over replications."""
    for _ in range(8):
        mu = sigmoid(a[:, None] + b[:, None] * x[None, :])
        r = K - N * mu
        w = N * mu * (1 - mu)
        ga = r.sum(1) - LAM * a
        gb = (r * x[None, :]).sum(1) - LAM * (b - 1.0)
        haa = w.sum(1) + LAM
        hab = (w * x[None, :]).sum(1)
        hbb = (w * x[None, :] ** 2).sum(1) + LAM
        det = haa * hbb - hab * hab
        a = a + (hbb * ga - hab * gb) / det
        b = b + (haa * gb - hab * ga) / det
    return a, b


def simulate(prior, n, c, rng):
    m = n // c
    bidx = rng.integers(0, 7, size=(R, m))
    y = (rng.random((R, m)) < PTRUE[bidx]).astype(float)
    K = np.zeros((R, 7))
    N = np.zeros((R, 7))
    a = np.zeros(R)
    b = np.ones(R)
    xl = logit(prior)
    rows = np.arange(R)
    loss = {k: np.zeros(R) for k in LEARNERS}
    refit = max(1, REFIT_EVERY // c)
    for j in range(m):
        bj = bidx[:, j]
        yj = y[:, j]
        pr = prior[bj]
        kb = K[rows, bj]
        nb = N[rows, bj]
        ktot = K.sum(1)
        ntot = N.sum(1)
        etot = (N * prior[None, :]).sum(1)
        preds = {
            "ORACLE": PTRUE[bj],
            "FROZEN": pr,
            "OE50": clip(pr + (kb - nb * pr) / (M_OE + nb)),
            "GLOBAL50": clip(pr + (ktot - etot) / (M_OE + ntot)),
            "PLATT2": clip(sigmoid(a + b * xl[bj])),
            "EMP": (kb + 1.0) / (nb + 2.0),
            "OE50D": clip(pr + (kb - nb * pr) / (M_OE * c + nb)),
        }
        for k, p in preds.items():
            loss[k] += c * -(yj * np.log(p) + (1 - yj) * np.log(1 - p))
        K[rows, bj] += c * yj
        N[rows, bj] += c
        if (j + 1) % refit == 0:
            a, b = platt_fit(K, N, xl, a, b)
    return {k: v / (m * c) for k, v in loss.items()}


def part3():
    print("PART 3  prequential simulation; 7 buckets, true p = " + ", ".join(f"{p:.3f}" for p in PTRUE))
    print(f"        R = {R} replications per row; seed {SEED}. Columns 'xs': excess over ORACLE as % of ORACLE log loss.")
    print("        Columns 'vs F': learner minus FROZEN as % of FROZEN log loss (positive = costs), mean (SE), and")
    print("        'win' = share of replications where the learner's log loss is below FROZEN's.")
    rng = np.random.default_rng(SEED)
    scen = [("right (delta 0)", PTRUE.copy()),
            ("logit +0.1", sigmoid(logit(PTRUE) + 0.1)),
            ("logit +0.2", sigmoid(logit(PTRUE) + 0.2)),
            ("logit +0.4", sigmoid(logit(PTRUE) + 0.4)),
            ("slope 0.7", sigmoid(logit(PTRUE) / 0.7))]
    for name, prior in scen:
        print()
        print(f"  prior {name}: prior p = " + ", ".join(f"{p:.3f}" for p in prior))
        hdr = f"  {'n':>5} {'c':>3} {'oracle LL':>9} " + " ".join(f"{k + ' xs':>12}" for k in LEARNERS[1:])
        print(hdr)
        rows_vs = []
        for n in (500, 2000, 8000):
            for c in (1, 10):
                res = simulate(prior, n, c, rng)
                o = res["ORACLE"]
                xs = [100 * np.mean((res[k] - o) / o) for k in LEARNERS[1:]]
                print(f"  {n:5d} {c:3d} {np.mean(o):9.4f} " + " ".join(f"{v:11.3f}%" for v in xs))
                fr = res["FROZEN"]
                vs = []
                for k in ("OE50", "GLOBAL50", "PLATT2", "EMP", "OE50D"):
                    d = 100 * (res[k] - fr) / fr
                    vs.append(f"{np.mean(d):+7.3f}({np.std(d, ddof=1) / math.sqrt(R):.3f}) win {np.mean(d < 0):4.2f}")
                rows_vs.append(f"  {n:5d} {c:3d}  " + " | ".join(vs))
        print(f"  {'n':>5} {'c':>3}  vs F: " + " | ".join(f"{k:^31}" for k in ("OE50", "GLOBAL50", "PLATT2", "EMP", "OE50D")))
        for r_ in rows_vs:
            print(r_)
    print()


def part4():
    print("PART 4  minimum log-loss excess implied by a calibration-in-the-large error c: 0.5 c^2 / E[p(1-p)] nats")
    print("        (equality for a uniform logit shift); as % of a log loss LL")
    print(f"{'c (pp)':>7} {'E[p(1-p)]':>10} {'nats':>9} {'% of LL 0.55':>13} {'% of LL 0.65':>13}")
    for c in (2.0, 4.25, 6.0):
        for v in (0.15, 0.20, 0.25):
            x = 0.5 * (c / 100) ** 2 / v
            print(f"{c:7.2f} {v:10.2f} {x:9.5f} {100 * x / 0.55:12.2f}% {100 * x / 0.65:12.2f}%")
    print("        check of the bound by simulation: p ~ U(0.1, 0.9); uniform shift vs a bucket-alternating shift with")
    print("        the same CITL (exact KL, 200,000 draws):")
    rng = np.random.default_rng(SEED + 4)
    p = rng.uniform(0.1, 0.9, 200000)
    v = p * (1 - p)
    for c in (0.0425, 0.06):
        d_u = c / v.mean()
        q_u = sigmoid(logit(p) + d_u)
        alt = np.where((np.floor(p * 7) % 2) == 0, 1.0, -0.4)
        d_a = alt * c / (alt * v).mean()
        q_a = sigmoid(logit(p) + d_a)

        def kl(pp, qq):
            return pp * np.log(pp / qq) + (1 - pp) * np.log((1 - pp) / (1 - qq))

        print(f"        c {100 * c:4.2f} pp: CITL uniform {100 * np.mean(q_u - p):+.3f} pp, KL {np.mean(kl(p, q_u)):.5f}; "
              f"alternating CITL {100 * np.mean(q_a - p):+.3f} pp, KL {np.mean(kl(p, q_a)):.5f}; "
              f"bound {0.5 * c * c / v.mean():.5f}")
    print()


if __name__ == "__main__":
    print(f"MD1 learning break-even. numpy {np.__version__}, python {sys.version.split()[0]}")
    print()
    part1()
    part2()
    part3()
    part4()
