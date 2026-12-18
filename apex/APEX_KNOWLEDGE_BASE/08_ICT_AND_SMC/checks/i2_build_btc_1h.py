"""Rebuild the BTC 1h input of check I2 (classic_tools/btc_1h.csv) without the session scratchpad.

Why. Check I2 (i2_pd_horizon_rebaseline.py) first read the ict_pd study's local file classic_tools/btc_1h.csv from
the session scratchpad ($SP/brief/study). apex/validation/fetch_data.sh copies that file into
apex/validation/data/raw/study_cache/classic_tools/ only when the scratchpad still holds it. This script rebuilds it
from the pinned Bitstamp 1-minute file that fetch_data.sh fetches from github.com/ff137/bitstamp-btcusd-minute-data
(apex/research/DATA_CATALOG.md §6: rows to 2025-01-07 are CC BY-SA 4.0, attribution "Zielak (mczielinski), Bitcoin
Historical Data, Kaggle"). Data stay git-ignored: never commit the output.

Method. The resampling is the study's own script (classic_tools/mk_btc1h.py, copied here unchanged in substance):
UTC 1-minute bars from 2016-01-01, resampled to 1h with label and closed on the left; open first, high max, low min,
close last, volume sum; empty hours dropped.

Result (2026-12-17, pandas 3.1.1): 79,057 rows, 2016-01-01 00:00:00 to 2025-01-07 00:00:00, the same as the study
file. datetime, open, high, low and close are identical (SHA-256 of `cut -d, -f1-5` = 395827932cb0f615…); volume
differs in the last float digits on about half the rows (summation order), and I2 does not read volume. I2 accepts
the rebuilt file on the five-column hash.

Run:  python3 -I i2_build_btc_1h.py [IN_1MIN_CSV_GZ] [OUT_CSV]
      defaults: apex/validation/data/raw/bitstamp-btcusd-minute-data/data/historical/btcusd_bitstamp_1min_2012-2025.csv.gz
                apex/validation/data/raw/study_cache/classic_tools/btc_1h.csv (created if absent; never overwritten)
"""
import hashlib
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.normpath(os.path.join(HERE, "..", "..", "..", "validation", "data", "raw"))
IN_DEFAULT = os.path.join(RAW, "bitstamp-btcusd-minute-data", "data", "historical",
                          "btcusd_bitstamp_1min_2012-2025.csv.gz")
OUT_DEFAULT = os.path.join(RAW, "study_cache", "classic_tools", "btc_1h.csv")
IN_SHA = "1be152060b39327b669cbed236eeb283191fadaf3862f76c1e974be54ceb1a20"  # data/raw/SHA256SUMS.txt
OHLC_SHA = "395827932cb0f6156b7f79c0fc0a702ab534e9a6026811bf7732d99451cce194"


def sha(path, ohlc_only=False):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for line in fh:
            if ohlc_only:
                line = b",".join(line.rstrip(b"\r\n").split(b",")[:5]) + b"\n"
            h.update(line)
    return h.hexdigest()


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else IN_DEFAULT
    out = sys.argv[2] if len(sys.argv) > 2 else OUT_DEFAULT
    if os.path.exists(out):
        sys.exit(f"{out} exists; not overwritten")
    if sha(src) != IN_SHA:
        sys.exit(f"{src}: SHA-256 differs from the pinned Bitstamp file")
    df = pd.read_csv(src, usecols=["timestamp", "open", "high", "low", "close", "volume"])
    df["datetime"] = pd.to_datetime(df.timestamp, unit="s")
    df = df[df.datetime >= "2016-01-01"].set_index("datetime")
    h = df.resample("1h", label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna().reset_index()
    os.makedirs(os.path.dirname(out), exist_ok=True)
    h.to_csv(out, index=False)
    ok = sha(out, ohlc_only=True) == OHLC_SHA
    print(len(h), h.datetime.min(), h.datetime.max(), "OHLC hash", "matches" if ok else "DIFFERS")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
