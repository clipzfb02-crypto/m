"""Agent-08 check FE2: the cost horizon and the edge a plan must have to pay its costs (arithmetic only).

No market data are read. Inputs are E12 T2 (`apex/research/experiments/E12_tradeability.md` §B2, the table "T2.
Primary swing stop ... and nearest DOL target"), parsed from the report so that nothing is hand-transcribed, and the
round-trip presets of atlas 17 ("Cost presets by asset class") / ARCH §11.1 / E12 A3 for BASE and STRESS.

For each instrument x timeframe cell at the median geometry (S_p50 in ticks, RR_gross p50):
  CRR        = c / S_p50 (the median cell CRR; E12's own CRR p50 is printed beside it as a parse check);
  BE0        = 1 / (1 + RR)          geometric break-even hit rate (zero drift, decided races; ARCH §11.2 BE with c = 0);
  BE         = (1 + CRR) / (1 + RR)  net break-even (ARCH §11.2; atlas 17 "Reward-to-risk and breakeven");
  dp         = BE - BE0 = CRR/(1 + RR), the hit-rate edge (in probability) a plan needs over geometry to break even;
  gross edge = CRR in R (O7 unit R = S): the gross expectation a plan needs (ARCH §11.2 drag_R = -CRR);
  n80        = (z_0.975 + z_0.80)^2 * BE0 (1 - BE0) / dp^2: independent decided trades needed to detect dp with a
               two-sided 5% test at 80% power (normal approximation, one-sample proportion against BE0). It ignores
               overlap, time exits and clustering, all of which raise the real number: read it as a lower bound;
  BEATS?     whether the engine's verdict margin (+0.02 R gross, ARCH §12.8) is at least the median CRR, i.e. whether a
             BEATS verdict at the median cell cost would also imply a positive net expectation.
Cost horizon per instrument: the bar length (minutes) at which the median CRR crosses 0.05 (the OK band edge) and
0.10 (POOR), by log-log interpolation between adjacent E12 timeframes (1, 5, 15, 60 min). The timeframe law of KB23 §3
(ATR ~ minutes^0.548) predicts CRR ~ minutes^-0.548 at a fixed stop in ATR; the local exponents are printed as a check.
NQ and MNQ come from NQL (2022-12 .. 2025-12); the other futures from the 2026 CME files (1m-15m) and 2025-26 1h
(GC and CL 1h from 1m); BTC 1m-15m from MBT (5 weeks), BTC 1h from Bitstamp 2016-2025. Periods differ by cell (E12 A2).

Run (from the repository root; the standard library is enough):
  python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/fe2_cost_horizon.py \
      > apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/fe2_cost_horizon.out.txt
"""
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
E12 = os.path.join(REPO, "apex", "research", "experiments", "E12_tradeability.md")

# Round trip in ticks (futures) or bp (BTC): BASE and STRESS (atlas 17 preset table = E12 A3/C3; ARCH §11.1).
COST = {"ES": (2.46, 5.46), "MES": (3.46, 6.46), "NQ": (3.65, 7.15), "MNQ": (6.14, 9.64), "YM": (3.15, 6.15),
        "RTY": (3.40, 6.65), "GC": (3.13, 6.63), "CL": (2.60, 5.60), "BTC": (12.5, 17.0)}
TF_MIN = {"1m": 1, "5m": 5, "15m": 15, "1h": 60}
Z = 1.959964 + 0.841621
MARGIN = 0.02


def parse_t2():
    txt = open(E12, encoding="utf-8").read()
    start = txt.index("**T2. Primary swing stop**")
    end = txt.index("**T2b.", start)
    rows = []
    for line in txt[start:end].splitlines():
        if not line.startswith("| ") or line.startswith("| Instr") or line.startswith("|---"):
            continue
        f = [x.strip() for x in line.strip("|").split("|")]
        if len(f) < 17:
            continue
        # columns: Instr TF Data n no-stop no-target S_ticks_p50 S_ATR_p25/50/75 D_ATR_p50 RR_gross_p50 RR_net_p50
        #          P(RR_net>=1) P(RR_net>=2) CRR_p50 CRR_p90 P(CRR>=0.10) P(CRR>=0.25)
        rows.append(dict(ins=f[0], tf=f[1], data=f[2], n=int(f[3].replace(",", "")), s_ticks=float(f[6]),
                         s_atr=f[7], rr=float(f[9]), rr_net=float(f[10]), crr50=float(f[13]),
                         crr90=float(f[14]), p10=float(f[15])))
    return rows


def n80(be0, dp):
    return Z * Z * be0 * (1 - be0) / (dp * dp)


def crossing(points, level):
    """points: [(minutes, crr)] sorted by minutes. Log-log interpolation of the first crossing below `level`."""
    if points[0][1] < level:
        return f"< {points[0][0]}"
    for (m1, c1), (m2, c2) in zip(points, points[1:]):
        if c1 >= level > c2:
            k = math.log(c1 / c2) / math.log(m2 / m1)
            return f"{m1 * (c1 / level) ** (1 / k):.1f}"
    return f"> {points[-1][0]}"


def main():
    rows = parse_t2()
    print("FE2 cost horizon and break-even edge at E12 T2 median geometry (arithmetic; no market data read)")
    print(f"parsed {len(rows)} E12 T2 rows from {os.path.relpath(E12, REPO)}\n")
    hdr = (f"{'ins':<4}{'tf':>4} {'data':<6}{'S_p50':>7}{'RR':>6} | {'CRR':>6}{'E12':>7}{'BE0':>7}{'BE':>7}{'dp pp':>7}"
           f"{'n80':>9}{'BEATS>c':>8} | {'CRR_S':>6}{'BE_S':>7}{'dp_S pp':>8}{'n80_S':>9}")
    print("BASE (left) and STRESS (right) round-trip cost; dp in percentage points; n80 = independent decided trades")
    print(hdr)
    print("-" * len(hdr))
    by_ins = {}
    for r in rows:
        cb, cs = COST[r["ins"]]
        if r["ins"] == "BTC":
            # E12 BTC costs are a percentage of price, so CRR varies with price; scale E12's own median by STRESS/BASE
            crr_b = r["crr50"]
            crr_s = r["crr50"] * cs / cb
        else:
            crr_b, crr_s = cb / r["s_ticks"], cs / r["s_ticks"]
        be0 = 1 / (1 + r["rr"])
        out = []
        for crr in (crr_b, crr_s):
            be = (1 + crr) / (1 + r["rr"])
            dp = be - be0
            out.append((crr, be, dp, n80(be0, dp)))
        (b_crr, b_be, b_dp, b_n), (s_crr, s_be, s_dp, s_n) = out
        print(f"{r['ins']:<4}{r['tf']:>4} {r['data']:<6}{r['s_ticks']:>7.1f}{r['rr']:>6.2f} | {b_crr:>6.3f}"
              f"{r['crr50']:>7.3f}{be0:>7.3f}{b_be:>7.3f}{100 * b_dp:>7.2f}{b_n:>9,.0f}{'yes' if MARGIN >= b_crr else 'no':>8} | "
              f"{s_crr:>6.3f}{s_be:>7.3f}{100 * s_dp:>8.2f}{s_n:>9,.0f}")
        by_ins.setdefault(r["ins"], []).append((TF_MIN[r["tf"]], b_crr, s_crr))

    print("\nCost horizon: bar length (minutes) at which the median plan's CRR falls below 0.10 (leaves POOR) and 0.05 "
          "(reaches OK)")
    print(f"{'ins':<5}{'BASE <0.10':>11}{'BASE <0.05':>11}{'STRESS <0.10':>13}{'STRESS <0.05':>13}   local exponents "
          f"d ln CRR / d ln minutes (BASE; KB23 timeframe law predicts -0.548)")
    for ins, pts in by_ins.items():
        pts.sort()
        pb = [(m, b) for m, b, _ in pts]
        ps = [(m, s) for m, _, s in pts]
        ex = [math.log(c2 / c1) / math.log(m2 / m1) for (m1, c1), (m2, c2) in zip(pb, pb[1:])]
        print(f"{ins:<5}{crossing(pb, 0.10):>11}{crossing(pb, 0.05):>11}{crossing(ps, 0.10):>13}{crossing(ps, 0.05):>13}"
              f"   {', '.join(f'{e:+.2f}' for e in ex)}")

    print("\nParse check: max |c/S_p50 - E12 CRR p50| over futures cells (should be ~0: E12's CRR p50 is c/S at the "
          "median S when c is constant)")
    dev = [abs(COST[r["ins"]][0] / r["s_ticks"] - r["crr50"]) for r in rows if r["ins"] != "BTC"]
    print(f"  {max(dev):.4f} over {len(dev)} cells")


if __name__ == "__main__":
    main()
