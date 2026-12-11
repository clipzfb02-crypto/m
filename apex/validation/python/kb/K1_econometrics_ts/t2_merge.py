"""T2 merge: combine the per-series resume runs of t2_acf.py (out/t2_acf_part_*.csv) into one table and score
the pre-registered predictions P4-P7. No new computation on data; this only reads the saved CSVs."""
import glob
import numpy as np
import pandas as pd
import kbdata as K

out = open(f"{K.OUT}/t2_merged.txt", "w")


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    out.write(s + "\n")


files = sorted(glob.glob(f"{K.OUT}/t2_acf_part_*.csv"))
df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
df = df.drop_duplicates(["sym", "tf"], keep="last")
order = {(s, "1h"): i for i, s in enumerate(K.SYM_1H)}
order.update({(s, "5m"): 10 + i for i, s in enumerate(K.SYM_5M)})
df["o"] = [order[(a, b)] for a, b in zip(df.sym, df.tf)]
df = df.sort_values("o").drop(columns="o").reset_index(drop=True)
df.to_csv(f"{K.OUT}/t2_acf_merged.csv", index=False)
P("files:", [f.split("/")[-1] for f in files])
P("series:", len(df))
pd.set_option("display.width", 250)
df["rho1_t_rob"] = df.rho1 / df.rho1_se
P("\n", df[["sym", "tf", "n", "rho1", "rho1_se", "rho1_iidse", "rho1_t_rob", "pacf1", "pacf2", "LB20_p", "Qrob20_p",
            "nsig_iid", "nsig_rob"]].round(4).to_string(index=False))
P("\n", df[["sym", "tf", "arho1", "arho5", "arho10", "arho20", "arho_d1", "arho_d2", "abs_pos_sig_1to10"]]
  .round(3).to_string(index=False))
f5 = df[df.tf == "5m"]
P("\n", f5[["sym", "h2_arho288_raw", "h2_arho288_ds", "h2_arho12_raw", "h2_arho12_ds"]].round(3).to_string(index=False))
P("\n", df[["sym", "tf", "oosR2_AR", "oosR2_ARMA", "DM_t_AR", "DM_t_ARMA", "AR_p"]].round(5).to_string(index=False))
P("\nP4 |rho1(r)|<0.05:", int((df.rho1.abs() < 0.05).sum()), "of", len(df),
  f"(max |rho1| = {df.rho1.abs().max():.4f})")
P("P5 |r| ACF k=1..10 all positive & robust t>2:", int((df.abs_pos_sig_1to10 == 10).sum()), "of", len(df))
P("P6 LB20 rejects:", int((df.LB20_p < 0.05).sum()), " robust Q*20 rejects:", int((df.Qrob20_p < 0.05).sum()), "of", len(df))
P("P6b deseasonalising reduces daily-lag |r| ACF:", int((f5.h2_arho288_ds < f5.h2_arho288_raw).sum()), "of", len(f5))
P("P7 OOS R2 <= 0.5% AR:", int((df.oosR2_AR <= 0.005).sum()), " ARMA:", int((df.oosR2_ARMA <= 0.005).sum()), "of", len(df),
  "; <=0 AR:", int((df.oosR2_AR <= 0).sum()), " ARMA:", int((df.oosR2_ARMA <= 0).sum()))
P(f"ranges: 1h arho1 {df[df.tf == '1h'].arho1.min():.3f}-{df[df.tf == '1h'].arho1.max():.3f}; "
  f"5m arho1 {f5.arho1.min():.3f}-{f5.arho1.max():.3f}; arho20 {df.arho20.min():.3f}-{df.arho20.max():.3f}; "
  f"oosR2 AR {df.oosR2_AR.min():.4f}..{df.oosR2_AR.max():.4f}; ARMA {df.oosR2_ARMA.min():.4f}..{df.oosR2_ARMA.max():.4f}")
out.close()

# markdown tables for the knowledge-base document (same numbers as above)
md = open(f"{K.OUT}/t2_tables.md", "w")
md.write("| Series | n | ρ₁ | robust SE | iid SE | ρ₁/robust SE | PACF₂ | LB Q(20) p | robust Q*(20) p | lags 1-20 sig. (iid / robust) |\n")
md.write("|---|---|---|---|---|---|---|---|---|---|\n")
for _, r in df.iterrows():
    md.write(f"| {r.sym} {r.tf} | {int(r.n):,} | {r.rho1:+.4f} | {r.rho1_se:.4f} | {r.rho1_iidse:.4f} | {r.rho1_t_rob:+.2f} | "
             f"{r.pacf2:+.4f} | {r.LB20_p:.2g} | {r.Qrob20_p:.3f} | {int(r.nsig_iid)} / {int(r.nsig_rob)} |\n")
md.write("\n| Series | ρ₁(\\|r\\|) | ρ₅ | ρ₁₀ | ρ₂₀ | ρ at one day (1h: 23, 24; 5m: 276, 288) | lags 1-10 positive with robust t > 2 | "
         "2nd half ρ₂₈₈ raw → deseasonalised | 2nd half ρ₁₂ raw → deseasonalised |\n")
md.write("|---|---|---|---|---|---|---|---|---|\n")
for _, r in df.iterrows():
    ds = (f"{r.h2_arho288_raw:.3f} → {r.h2_arho288_ds:.3f}" if r.tf == "5m" else "—")
    ds12 = (f"{r.h2_arho12_raw:.3f} → {r.h2_arho12_ds:.3f}" if r.tf == "5m" else "—")
    md.write(f"| {r.sym} {r.tf} | {r.arho1:.3f} | {r.arho5:.3f} | {r.arho10:.3f} | {r.arho20:.3f} | {r.arho_d1:.3f}, {r.arho_d2:.3f} | "
             f"{int(r.abs_pos_sig_1to10)}/10 | {ds} | {ds12} |\n")
md.write("\n| Series | OOS origins | AR(p) OOS R² | ARMA(1,1) OOS R² | DM t AR vs zero | DM t ARMA vs zero | AIC-chosen p per refit |\n")
md.write("|---|---|---|---|---|---|---|\n")
for _, r in df.iterrows():
    md.write(f"| {r.sym} {r.tf} | {int(r.n) - int(r.n) // 2:,} | {100 * r.oosR2_AR:+.2f} % | {100 * r.oosR2_ARMA:+.2f} % | "
             f"{r.DM_t_AR:+.2f} | {r.DM_t_ARMA:+.2f} | {r.AR_p} |\n")
md.close()
