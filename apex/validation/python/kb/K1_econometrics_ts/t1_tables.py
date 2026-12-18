"""Format out/t1_unitroot.csv into markdown tables for the KB documents (no new computation)."""
import pandas as pd
import kbdata as K

df = pd.read_csv(f"{K.OUT}/t1_unitroot.csv")
f = df[df.part == "full"]
md = open(f"{K.OUT}/t1_tables.md", "w")


def pk(p):
    return "≤ 0.01" if p <= 0.0100001 else ("≥ 0.10" if p >= 0.0999999 else f"{p:.3f}")


def pv(p):
    return "< 0.001" if p < 0.001 else (f"{p:.3f}" if p < 0.1 else f"{p:.2f}")


md.write("| Series | n | log price: ADF-ct p | KPSS-ct p | KPSS-c p | PP-ct p | returns: ADF p | PP p | KPSS p | \\|r\\|: ADF p | KPSS p |\n")
md.write("|---|---|---|---|---|---|---|---|---|---|---|\n")
for (s, tf), g in f[f.tf != "1d"].groupby(["sym", "tf"], sort=False):
    g = g.set_index("series")
    md.write(f"| {s} {tf} | {int(g.loc['ret', 'n']):,} | {pv(g.loc['logP_ct', 'adf_p'])} | {pk(g.loc['logP_ct', 'kpss_p'])} | "
             f"{pk(g.loc['logP_c', 'kpss_p'])} | {pv(g.loc['logP_ct', 'pp_p'])} | {pv(g.loc['ret', 'adf_p'])} | "
             f"{pv(g.loc['ret', 'pp_p'])} | {pk(g.loc['ret', 'kpss_p'])} | {pv(g.loc['absret', 'adf_p'])} | "
             f"{pk(g.loc['absret', 'kpss_p'])} |\n")
md.write("\n| Series | days | log daily RV: ADF stat | ADF p | KPSS p | PP p | ADF p half 1 / half 2 |\n|---|---|---|---|---|---|---|\n")
for s, g in df[df.tf == "1d"].groupby("sym", sort=False):
    g = g.set_index("part")
    md.write(f"| {s} | {int(g.loc['full', 'n']):,} | {g.loc['full', 'adf']:.2f} | {pv(g.loc['full', 'adf_p'])} | "
             f"{pk(g.loc['full', 'kpss_p'])} | {pv(g.loc['full', 'pp_p'])} | {pv(g.loc['h1', 'adf_p'])} / {pv(g.loc['h2', 'adf_p'])} |\n")
# halves summary for intraday series
h = df[(df.part != "full") & (df.tf != "1d")]
lp = h[h.series == "logP_ct"]
rr = h[h.series == "ret"]
md.write("\nHalves (24 intraday half-samples): log price ADF-ct no reject in "
         f"{int((lp.adf_p > 0.05).sum())}/24, KPSS-ct reject in {int((lp.kpss_p < 0.05).sum())}/24; returns ADF reject in "
         f"{int((rr.adf_p < 0.05).sum())}/24, PP reject in {int((rr.pp_p < 0.05).sum())}/24, KPSS reject in "
         f"{int((rr.kpss_p < 0.05).sum())}/24.\n")
md.close()
print(open(f"{K.OUT}/t1_tables.md").read())
