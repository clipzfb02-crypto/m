#!/usr/bin/env python3
"""Pre-registration hash inventory for experiments E1-E17 and KB tracks K1-K8.

Read-only. For every stored hash file it prints:
  - the stored SHA-256 (first 8 hex) and the stored timestamp text, if any;
  - FROZEN-COPY: MATCH / MATCH-NL / DIFF / none, i.e. whether a frozen copy of the pre-registration that sits next to the
    hash file (prereg_snapshot.md, prereg_frozen*.md, prereg_partA.md, PREREG.md, ...) still hashes to the stored value
    (MATCH-NL: it does once its final newline is removed or added; DIFF: it does not, which can mean the copy is a
    different extraction of the same section, so a DIFF is a lead to read, not a verdict);
  - QUOTED: yes / no, i.e. whether the experiment report or KB document quotes the same 8-hex prefix.
Experiments with no stored hash file are listed as such (their freeze evidence is the report text or git history).

Run from the repository root:
    python3 -I apex/APEX_KNOWLEDGE_BASE/37_EXPERIMENTS/checks/prereg_inventory.py
The `out/` folders are git-ignored, so the result depends on the local working tree; the script says so per row.
"""
import hashlib
import os
import re
import sys

ROOT = os.getcwd()
EXP = "apex/validation/python/experiments"
KB = "apex/validation/python/kb"
REP = "apex/research/experiments"
KBD = "apex/APEX_KNOWLEDGE_BASE"

# (id, hash file, frozen copy that the hash should cover or None, report that should quote the prefix)
ROWS = [
    ("E1", None, None, f"{REP}/E1_forecast_paths.md"),
    ("E2", f"{EXP}/E2_signals/out/prereg.sha256", f"{EXP}/E2_signals/out/prereg_frozen.md", f"{EXP}/E2_signals/out/report_tables.txt"),
    ("E2 section A of the report", f"{EXP}/E2_signals/out/prereg.sha256", (f"{REP}/E2_signals.md", "## A. PRE-REGISTRATION", None), f"{EXP}/E2_signals/out/report_tables.txt"),
    ("E3", f"{EXP}/E3_dol_hypotheses/out/prereg_stamp.txt", f"{EXP}/E3_dol_hypotheses/out/prereg_snapshot.md", f"{REP}/E3_dol_hypotheses.md"),
    ("E4", None, None, f"{REP}/E4_regime_calibration.md"),
    ("E5", None, None, f"{REP}/E5_statslib.md"),
    ("E6", f"{EXP}/E6_sweep_lifecycle/out/prereg.sha256", f"{EXP}/E6_sweep_lifecycle/out/prereg_snapshot.md", f"{REP}/E6_sweep_lifecycle.md"),
    ("E7", f"{EXP}/E7_structure_rules/out/prereg.sha256", None, f"{REP}/E7_structure_rules.md"),
    ("E7 addendum", f"{EXP}/E7_structure_rules/out/prereg_addendum.sha256", f"{EXP}/E7_structure_rules/out/prereg_addendum.md", f"{REP}/E7_structure_rules.md"),
    ("E8", f"{EXP}/E8_session_time/out/prereg.sha256", f"{EXP}/E8_session_time/out/prereg_partA.md", f"{REP}/E8_session_time.md"),
    ("E9", f"{EXP}/E9_momentum_factors/out/prereg.sha256", None, f"{REP}/E9_momentum_factors.md"),
    ("E9 pre-outcome deviations", f"{EXP}/E9_momentum_factors/out/deviations_preoutcome.sha256", None, f"{REP}/E9_momentum_factors.md"),
    ("E10 section A", f"{EXP}/E10_volume_vwap/out/prereg.sha256", None, f"{REP}/E10_volume_vwap.md"),
    ("E10 section E", f"{EXP}/E10_volume_vwap/out/prereg_sectionE.sha256", None, f"{REP}/E10_volume_vwap.md"),
    ("E11", f"{EXP}/E11_mtf_intermarket/out/prereg_sha256.txt", f"{EXP}/E11_mtf_intermarket/prereg.md", f"{REP}/E11_mtf_intermarket.md"),
    ("E11 addendum C6", f"{EXP}/E11_mtf_intermarket/out/prereg_c6_sha256.txt", f"{EXP}/E11_mtf_intermarket/prereg_addendum_c6.md", f"{REP}/E11_mtf_intermarket.md"),
    ("E12", f"{EXP}/E12_tradeability/results/prereg.sha256", f"{EXP}/E12_tradeability/results/prereg_frozen_secA.md", f"{REP}/E12_tradeability.md"),
    ("E13", None, None, f"{REP}/E13_stress_suite.md"),
    ("E14 (last of 3)", f"{EXP}/E14_pine_prototypes/out/prereg_sha256.txt", f"{EXP}/E14_pine_prototypes/PREREG.md", f"{REP}/E14_pine_prototypes.md"),
    ("E15", f"{EXP}/E15_ml_models/out/prereg.sha256", None, f"{REP}/E15_ml_models.md"),
    ("E16 prereg", f"{EXP}/E16_setups/out/prereg.sha256", None, f"{REP}/E16_setups.md"),
    ("E16 dev decisions", f"{EXP}/E16_setups/out/dev_decisions.sha256", f"{EXP}/E16_setups/out/dev_decisions.json", f"{REP}/E16_setups.md"),
    ("E17 prereg", f"{EXP}/E17_horizons_targets/out/prereg.sha256", f"{EXP}/E17_horizons_targets/out/prereg_frozen.md", f"{REP}/E17_horizons_targets.md"),
    ("E17 dev choices", f"{EXP}/E17_horizons_targets/out/dev_choices.sha256", f"{EXP}/E17_horizons_targets/out/dev_choices.json", f"{REP}/E17_horizons_targets.md"),
    ("K1", f"{KB}/K1_econometrics_ts/out/prereg.sha256", f"{KB}/K1_econometrics_ts/PREREG.md", f"{KBD}/16_ECONOMETRICS/ECONOMETRICS.md"),
    ("K2", f"{KB}/K2_information_theory/out/prereg.sha256", f"{KB}/K2_information_theory/PREREG.md", f"{KBD}/18_INFORMATION_THEORY/INFORMATION_THEORY.md"),
    ("K3", f"{KB}/K3_machine_learning/out/prereg.sha256", f"{KB}/K3_machine_learning/PREREG.md", f"{KBD}/19_MACHINE_LEARNING/MACHINE_LEARNING.md"),
    ("K4", f"{KB}/K4_asset_classes/out/prereg.sha256", f"{KB}/K4_asset_classes/PREREG.md", f"{KBD}/23_FUTURES/FUTURES.md"),
    ("K4 addendum 2", f"{KB}/K4_asset_classes/out/prereg2.sha256", f"{KB}/K4_asset_classes/PREREG2.md", f"{KBD}/23_FUTURES/FUTURES.md"),
    ("K4 addendum 3", f"{KB}/K4_asset_classes/out/prereg3.sha256", f"{KB}/K4_asset_classes/PREREG3.md", f"{KBD}/23_FUTURES/FUTURES.md"),
    ("K5", f"{KB}/K5_macro_news/out/prereg.sha256", f"{KB}/K5_macro_news/PREREG.md", f"{KBD}/29_MACROECONOMICS/MACROECONOMICS.md"),
    ("K6", f"{KB}/K6_exchange_discovery/out/prereg.sha256", f"{KB}/K6_exchange_discovery/PREREG.md", f"{KBD}/04_PRICE_DISCOVERY/PRICE_DISCOVERY.md"),
    ("K6 addendum", f"{KB}/K6_exchange_discovery/out/prereg_addendum.sha256", f"{KB}/K6_exchange_discovery/PREREG_ADDENDUM_PD_T4_T5.md", f"{KBD}/04_PRICE_DISCOVERY/PRICE_DISCOVERY.md"),
    ("K7 (last stored)", f"{KB}/K7_risk_math/out/prereg.sha256", f"{KB}/K7_risk_math/PREREG.md", f"{KBD}/21_RISK_MANAGEMENT/RISK_MATHEMATICS.md"),
    ("K8", f"{KB}/K8_signal_bt_data/out/prereg.sha256", f"{KB}/K8_signal_bt_data/PREREG.md", f"{KBD}/31_SIGNAL_ENGINEERING/SIGNAL_ENGINEERING.md"),
    ("K8 R10", f"{KB}/K8_signal_bt_data/out/r10_prereg.sha256", f"{KB}/K8_signal_bt_data/R10_PREREG.md", f"{KBD}/31_SIGNAL_ENGINEERING/SIGNAL_ENGINEERING.md"),
]

HEX = re.compile(r"\b[0-9a-f]{64}\b")


def sha_variants(path):
    """SHA-256 of the file, and of the file with its final newline removed or one added (an extracted section is
    sometimes hashed without the newline that ends it on disk)."""
    data = open(path, "rb").read()
    exact = hashlib.sha256(data).hexdigest()
    loose = {hashlib.sha256(data.rstrip(b"\n")).hexdigest(), hashlib.sha256(data.rstrip(b"\n") + b"\n").hexdigest()}
    return exact, loose


def section_hash(spec):
    """SHA-256 of a report section: from the start marker to the end marker (or the end of the file)."""
    path, start, end = spec
    data = open(path, "rb").read()
    i = data.find(start.encode())
    j = data.find(end.encode(), i + 1) if end else -1
    return hashlib.sha256(data[i:] if j < 0 else data[i:j]).hexdigest()


def pick(text, frozen):
    """The stored hash: the last hash on a line that names the frozen copy's file name, else the first hash."""
    lines = text.splitlines()
    if frozen and isinstance(frozen, str):
        base = os.path.basename(frozen)
        named = [h for ln in lines if base in ln for h in HEX.findall(ln)]
        if named:
            return named[-1]
    hashes = HEX.findall(text)
    return hashes[0] if hashes else ""


def main():
    print("| id | stored hash | stored text (truncated) | frozen copy | quoted in report |")
    print("|---|---|---|---|---|")
    counts = {"MATCH": 0, "MATCH-NL": 0, "DIFF": 0, "none": 0, "no-hash-file": 0}
    for rid, hf, frozen, report in ROWS:
        if hf is None or not os.path.exists(hf):
            note = "no stored hash file" if hf is None else f"missing: {hf}"
            counts["no-hash-file"] += 1
            print(f"| {rid} | - | {note} | - | - |")
            continue
        text = open(hf, encoding="utf-8", errors="replace").read()
        stored = pick(text, frozen)  # E14 and K7 store several versions of one file; the last named is the current one
        stamp = " ".join(HEX.sub("", text).split())[:70]
        if isinstance(frozen, tuple):
            st = "MATCH" if section_hash(frozen) == stored else "DIFF"
        elif frozen and os.path.exists(frozen):
            exact, loose = sha_variants(frozen)
            st = "MATCH" if exact == stored else ("MATCH-NL" if stored in loose else "DIFF")
        else:
            st = "none"
        counts[st] += 1
        quoted = "n/a"
        if report and os.path.exists(report):
            quoted = "yes" if stored[:8] in open(report, encoding="utf-8", errors="replace").read() else "no"
        print(f"| {rid} | `{stored[:8]}…` | {stamp} | {st} | {quoted} |")
    print()
    print("summary:", ", ".join(f"{k} {v}" for k, v in counts.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
