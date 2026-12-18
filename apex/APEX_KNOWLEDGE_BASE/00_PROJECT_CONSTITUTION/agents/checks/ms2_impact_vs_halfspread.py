"""MS2 (agent 02): square-root impact formula vs the BASE half-spread, for every root that has a cost preset.

Context. Atlas 02 §3.6 (R10) computed I = Y * sigma_D * P * sqrt(Q / V_D) for ES and NQ only (ES 0.12 ticks per lot,
NQ 0.82) and concluded that "negligible" cannot be asserted in general. Atlas 16 and KB21 §4 say "assumed
negligible". The architecture has no order-size input and no impact term (ARCH §11.1). This check extends the
arithmetic to all eight futures roots with an E12/ARCH cost preset, so the disagreement is stated per instrument.

What is computed (arithmetic on local daily bars; nothing is tested and nothing is fitted):
- P = last daily close; sigma_D = standard deviation of daily close-to-close log returns over the last N sessions;
  V_D = median daily volume over the last 20 sessions (atlas 02 §3.6 formula). N = 20 (atlas form) and N = 60.
- Y = 0.5, the atlas placeholder. Y is not known per instrument; the result is an order of magnitude (L4).
- I in ticks for Q = 1 and Q = 10 contracts, set beside the BASE half-spread and the BASE per-side market-order cost
  (half-spread + 0.5 tick slippage) from E12 A3 / ARCH §11.1.
- The local 1D files are the data lab's session-aware daily bars of the vendor's continuous series (front contract,
  raw); their volume around a roll is the active contract's, and the median damps roll days.
- Sanity check: the ES and NQ rows must reproduce atlas 02 R10 when the window ends where R10's did.

Run (from the repository root): python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ms2_impact_vs_halfspread.py
Output: ms2_impact_vs_halfspread.out.txt next to this file.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "apex", "validation", "python"))
import apexdata as ad  # noqa: E402

# root: (tick, BASE spread round trip in ticks) from E12 A3 / ARCH §11.1; slippage 0.5 tick per side for all
PRESETS = {"ES": (0.25, 1.0), "MES": (0.25, 1.0), "NQ": (0.25, 1.5), "MNQ": (0.25, 1.5),
           "YM": (1.0, 1.0), "RTY": (0.10, 1.25), "GC": (0.10, 1.5), "CL": (0.01, 1.0)}
Y = 0.5
SLIP = 0.5


def impact_ticks(P, sig, V, Q, tick):
    return Y * sig * P * np.sqrt(Q / V) / tick


def main():
    rows = []
    for root, (tick, spr) in PRESETS.items():
        d = ad.load(root, "1D")
        d = d[d.volume > 0].reset_index(drop=True)
        last = pd.to_datetime(d.time.iloc[-1], unit="ms", utc=True).date()
        lr = np.diff(np.log(d.close.to_numpy(float)))
        P = float(d.close.iloc[-1])
        V = float(np.median(d.volume.to_numpy(float)[-20:]))
        for N in (20, 60):
            if len(lr) < N:
                continue
            sig = float(np.std(lr[-N:], ddof=1))
            i1 = impact_ticks(P, sig, V, 1, tick)
            i10 = impact_ticks(P, sig, V, 10, tick)
            hs = spr / 2.0
            rows.append((root, str(last), N, P, sig, V, i1, i10, hs, hs + SLIP))
    lines = ["MS2 square-root impact (Y = 0.5) vs BASE half-spread, per preset root. Arithmetic, L4.", "",
             "| Root | last day | sigma window | P | sigma_D | V_D (median 20) | I(1 lot) ticks | I(10 lots) ticks | "
             "BASE half-spread ticks | BASE per-side market cost ticks | I(1)/half-spread |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]:,.2f} | {r[4]:.2%} | {r[5]:,.0f} | {r[6]:.2f} | {r[7]:.2f} | "
                     f"{r[8]:.3f} | {r[9]:.3f} | {r[6] / r[8]:.2f} |")
    # sanity: reproduce atlas 02 R10 inputs exactly (P, sigma, V given there)
    lines.append("")
    lines.append("Sanity check with atlas 02 R10 inputs: ES P 7,058 sigma 1.07% V 1.70M -> "
                 f"{impact_ticks(7058, 0.0107, 1.70e6, 1, 0.25):.2f} / {impact_ticks(7058, 0.0107, 1.70e6, 10, 0.25):.2f}"
                 " ticks (atlas: 0.12 / 0.37); NQ P 26,091 sigma 1.22% V 597K -> "
                 f"{impact_ticks(26091, 0.0122, 597e3, 1, 0.25):.2f} / {impact_ticks(26091, 0.0122, 597e3, 10, 0.25):.2f}"
                 " ticks (atlas: 0.82 / 2.61)")
    out = "\n".join(lines)
    print(out)
    with open(os.path.join(HERE, "ms2_impact_vs_halfspread.out.txt"), "w") as f:
        f.write(out + "\n")


if __name__ == "__main__":
    main()
