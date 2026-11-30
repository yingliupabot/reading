"""r5 detection: 14-calendar-day window, month-end scans.

Vectorized equivalent of r3's detect_clusters.py logic with window=14d:
window = (scan-14d, scan]  <=>  0 <= (scan - filing_date).days < 14
(each filing maps to at most one month-end scan, the first scan >= filing date).
Outputs cohorts_r5_14d.csv: one row per (issuer, scan) with >=2 distinct owners.
main flag = distinct owners >= 2 AND distinct accessions >= 2.
naive flag = distinct owners >= 2 (any accessions).
"""
import numpy as np
import pandas as pd
from pathlib import Path

R3 = Path.home() / "workspace/trading-ideas/sweeps/marathon/r3-insider-cluster"
DATA = R3 / "data"
OUT = Path(__file__).parent

df = pd.read_csv(DATA / "purchases.csv.gz", compression="gzip",
                 parse_dates=["FILING_DATE", "TRANS_DATE"],
                 dtype={"ISSUERCIK": str, "RPTOWNERCIK": str,
                        "ISSUERTRADINGSYMBOL": str, "ISSUERNAME": str})
print("purchases rows:", len(df), "doc types:", df["DOCUMENT_TYPE"].unique(),
      "trans codes:", df["TRANS_CODE"].unique(),
      "A/D:", df["TRANS_ACQUIRED_DISP_CD"].unique())
# purchases.csv.gz is already the Form-4 P-buy subset per r3 REPORT; re-assert filters
df = df[(df["TRANS_CODE"] == "P") & (df["TRANS_ACQUIRED_DISP_CD"] == "A")]
df = df[df["FILING_DATE"].between("2006-01-01", "2025-12-31")]
print("after P/A + filing-date filter:", len(df))

scans = pd.date_range("2006-01-31", "2025-12-31", freq="M")
scan_np = scans.values.astype("datetime64[D]")
fdates = df["FILING_DATE"].values.astype("datetime64[D]")
idx = np.searchsorted(scan_np, fdates, side="left")
valid = idx < len(scans)
df = df[valid].copy()
idx = idx[valid]
cand = scan_np[idx]
diff = (cand - df["FILING_DATE"].values.astype("datetime64[D]")).astype(int)
df["scan_date"] = pd.to_datetime(cand)
df["diff_days"] = diff
df = df[(df["diff_days"] >= 0) & (df["diff_days"] < 14)]
print("filings inside a 14d scan window:", len(df))

df = df.sort_values(["ISSUERCIK", "scan_date", "FILING_DATE"])
df["leg"] = df["ACCESSION_NUMBER"].astype(str) + "|" + df["NONDERIV_TRANS_SK"].astype(str)
rows = []
for (cik, scan), g in df.groupby(["ISSUERCIK", "scan_date"], sort=False):
    owners = g["RPTOWNERCIK"].dropna().unique()
    if len(owners) < 2:
        continue
    accs = g["ACCESSION_NUMBER"].dropna().unique()
    _, first_idx = np.unique(g["leg"].values, return_index=True)
    leg_dollars = float(np.nansum(g["dollar_value"].values[np.sort(first_idx)]))
    rows.append({
        "issuer_cik": cik,
        "symbol": g["ISSUERTRADINGSYMBOL"].iloc[-1],
        "issuer_name": g["ISSUERNAME"].iloc[0],
        "scan_date": pd.Timestamp(scan).date().isoformat(),
        "n_owners": int(len(owners)),
        "n_filings": int(len(g)),
        "n_accessions": int(len(accs)),
        "window_dollar": leg_dollars,
        "trigger_filing_date": pd.Timestamp(g["FILING_DATE"].iloc[-1]).date().isoformat(),
    })
coh = pd.DataFrame(rows)
coh["main"] = (coh["n_owners"] >= 2) & (coh["n_accessions"] >= 2)
print(f"naive cohorts (owners>=2): {len(coh)}")
print(f"main cohorts (owners>=2 & accessions>=2): {int(coh['main'].sum())}")
print(f"joint-only cohorts excluded by main: {int((~coh['main']).sum())}")
print(coh.groupby(coh["scan_date"].str[:4]).size().to_string())
coh.to_csv(OUT / "cohorts_r5_14d.csv", index=False)

# ---- validation: brute-force r3-style loop on 30 random issuers ----
rng = np.random.default_rng(42)
sample_ciks = rng.choice(df["ISSUERCIK"].unique(), size=30, replace=False)
full = pd.read_csv(DATA / "purchases.csv.gz", compression="gzip",
                   parse_dates=["FILING_DATE"],
                   dtype={"ISSUERCIK": str, "RPTOWNERCIK": str})
full = full[(full["TRANS_CODE"] == "P") & (full["TRANS_ACQUIRED_DISP_CD"] == "A")]
mismatch = 0
for cik in sample_ciks:
    g = full[full["ISSUERCIK"] == cik].sort_values("FILING_DATE")
    fdates_b = g["FILING_DATE"].values
    owners_b = g["RPTOWNERCIK"].values
    accs_b = g["ACCESSION_NUMBER"].values
    for s in scans:
        lo = np.datetime64(s - pd.Timedelta(days=14))
        hi = np.datetime64(s)
        li = np.searchsorted(fdates_b, lo, side="right")
        ri = np.searchsorted(fdates_b, hi, side="right")
        w_owners = [o for o in owners_b[li:ri] if not pd.isna(o)]
        n_own = len(set(w_owners))
        n_acc = len(set(accs_b[li:ri])) if ri > li else 0
        vec = coh[(coh["issuer_cik"] == cik) & (coh["scan_date"] == pd.Timestamp(s).date().isoformat())]
        if n_own >= 2:
            if len(vec) != 1 or int(vec["n_owners"].iloc[0]) != n_own or int(vec["n_accessions"].iloc[0]) != n_acc:
                mismatch += 1
                print("MISMATCH", cik, s.date(), n_own, n_acc, vec[["n_owners", "n_accessions"]].to_dict("records"))
        else:
            if len(vec) != 0:
                mismatch += 1
                print("EXTRA", cik, s.date(), vec[["n_owners"]].to_dict("records"))
print(f"brute-force validation on 30 issuers x {len(scans)} scans: mismatches = {mismatch}")
