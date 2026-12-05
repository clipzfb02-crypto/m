"""K5 event calendar built ONLY from official schedules fetched in this session (see events/ for raw files).

Sources (all fetched 2026-12-01 through a server-side scrape; the sandbox proxy blocks these hosts directly):
- FOMC statements: federalreserve.gov FOMC calendar page (transcribed in events/raw_fed_fomc_calendar_transcription.md).
  Statement time 14:00 ET, verified on one statement page.
- CPI: BLS "Consumer Price Index Archived News Releases" page (events/raw_bls_cpi_archive.md). Release date = the
  MMDDYYYY in each archive file name (cpi_MMDDYYYY.htm). Embargo 08:30 ET; the date convention and time were verified
  on cpi_10242025.htm ("8:30 a.m. (ET) Friday, October 24, 2025").
- Employment Situation (NFP): BLS archive page (events/raw_bls_empsit_archive.md), same convention; verified on
  empsit_11202025.htm ("8:30 a.m. (ET) Thursday, November 20, 2025").
- EIA Weekly Petroleum Status Report: eia.gov schedule page. Standard: Wednesday 10:30 ET. Exceptions on the page
  (2026+): 2026-01-22 Thu 12:00, 2026-02-19 Thu 12:00, 2026-05-28, 2026-09-10, 2026-10-15, 2026-11-12 (Thu 12:00).
  The page lists no 2025 exceptions, so EIA tests use only 2026 data (CME 1m 2026-01-20..2026-04-15).

Run:  python -I k5_events.py   -> events/events.csv
"""
import os
import re

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.path.join(HERE, "events")

FOMC_DECISION = """2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22 2021-11-03 2021-12-15
2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14
2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13
2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18
2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10
2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09""".split()
FOMC_SEP = set("""2021-03-17 2021-06-16 2021-09-22 2021-12-15 2022-03-16 2022-06-15 2022-09-21 2022-12-14
2023-03-22 2023-06-14 2023-09-20 2023-12-13 2024-03-20 2024-06-12 2024-09-18 2024-12-18 2025-03-19 2025-06-18
2025-09-17 2025-12-10 2026-03-18 2026-06-17 2026-09-16 2026-12-09""".split())
FOMC_MINUTES = """2022-01-05 2022-02-16 2022-04-06 2022-05-25 2022-07-06 2022-08-17 2022-10-12 2022-11-23
2023-01-04 2023-02-22 2023-04-12 2023-05-24 2023-07-05 2023-08-16 2023-10-11 2023-11-21
2024-01-03 2024-02-21 2024-04-10 2024-05-22 2024-07-03 2024-08-21 2024-10-09 2024-11-26
2025-01-08 2025-02-19 2025-04-09 2025-05-28 2025-07-09 2025-08-20 2025-10-08 2025-11-19 2025-12-30
2026-02-18 2026-04-08 2026-05-20 2026-07-08 2026-08-19 2026-10-07 2026-11-18""".split()
EIA_EXCEPTIONS_2026 = {  # standard Wednesday replaced by (date, time)
    "2026-01-21": ("2026-01-22", "12:00"), "2026-02-18": ("2026-02-19", "12:00"),
    "2026-05-27": ("2026-05-28", "12:00"), "2026-09-09": ("2026-09-10", "12:00"),
    "2026-10-14": ("2026-10-15", "12:00"), "2026-11-11": ("2026-11-12", "12:00"),
}


def _bls_dates(fname, prefix):
    txt = open(os.path.join(EV, fname), encoding="utf-8").read()
    # only archived-release links of this series, e.g. .../archives/cpi_10242025.htm
    ds = re.findall(r"news\.release/archives/%s_(\d{8})\.htm" % prefix, txt)
    out = sorted({pd.Timestamp(f"{d[4:8]}-{d[0:2]}-{d[2:4]}") for d in ds})
    return out


def build():
    rows = []
    for d in FOMC_DECISION:
        rows.append(dict(date=d, time_et="14:00", kind="FOMC", sep=d in FOMC_SEP, source="federalreserve.gov calendar"))
    for d in FOMC_MINUTES:
        rows.append(dict(date=d, time_et="14:00", kind="FOMC_MINUTES", sep=False,
                         source="federalreserve.gov calendar (time assumed, unverified)"))
    for d in _bls_dates("raw_bls_cpi_archive.md", "cpi"):
        rows.append(dict(date=d.strftime("%Y-%m-%d"), time_et="08:30", kind="CPI", sep=False, source="bls.gov CPI archive"))
    for d in _bls_dates("raw_bls_empsit_archive.md", "empsit"):
        rows.append(dict(date=d.strftime("%Y-%m-%d"), time_et="08:30", kind="NFP", sep=False, source="bls.gov empsit archive"))
    # EIA: 2026 only (exceptions published for 2026+)
    for d in pd.date_range("2026-01-01", "2026-12-31", freq="W-WED"):
        k = d.strftime("%Y-%m-%d")
        if k in EIA_EXCEPTIONS_2026:
            dd, tt = EIA_EXCEPTIONS_2026[k]
            rows.append(dict(date=dd, time_et=tt, kind="EIA", sep=False, source="eia.gov WPSR schedule (exception)"))
        else:
            rows.append(dict(date=k, time_et="10:30", kind="EIA", sep=False, source="eia.gov WPSR schedule (standard)"))
    ev = pd.DataFrame(rows)
    ev["date"] = pd.to_datetime(ev["date"])
    ev = ev[(ev.date >= "2021-01-01")].sort_values(["date", "kind"]).reset_index(drop=True)
    return ev


def load_events():
    p = os.path.join(EV, "events.csv")
    ev = pd.read_csv(p, parse_dates=["date"])
    return ev


if __name__ == "__main__":
    ev = build()
    ev.to_csv(os.path.join(EV, "events.csv"), index=False)
    print(ev.groupby("kind").date.agg(["count", "min", "max"]))
    for k in ["CPI", "NFP"]:
        e = ev[(ev.kind == k) & (ev.date >= "2022-12-26")]
        print(k, "weekday counts", e.date.dt.day_name().value_counts().to_dict())
    print(ev[(ev.kind.isin(["CPI", "NFP", "FOMC"])) & (ev.date >= "2025-03-21") & (ev.date <= "2026-04-15")]
          .groupby("kind").size())
