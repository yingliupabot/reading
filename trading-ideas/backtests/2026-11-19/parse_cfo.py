"""r21 CFO parse: re-parse SEC Form 345 quarterly ZIPs (local, r3 data dir)
adding RPTOWNER_TITLE, so CFO open-market purchases can be filtered.
Same filters as r3 parse_insider.py (Form 4 only, code P, A/D='A',
filing date as disclosure date), plus title column.
Output: cfo_purchases.csv.gz (all P-buys with title; CFO filter applied later).
"""
import zipfile, json
from pathlib import Path
import pandas as pd

SRC = Path("_work/trading-ideas/sweeps/marathon/r3-insider-cluster/data")
OUT = Path("cfo_purchases.csv.gz")
SUB_COLS = ["ACCESSION_NUMBER", "FILING_DATE", "DOCUMENT_TYPE",
            "ISSUERCIK", "ISSUERNAME", "ISSUERTRADINGSYMBOL"]
TR_COLS = ["ACCESSION_NUMBER", "NONDERIV_TRANS_SK", "TRANS_DATE",
           "TRANS_CODE", "TRANS_SHARES", "TRANS_PRICEPERSHARE",
           "TRANS_ACQUIRED_DISP_CD"]
RO_COLS = ["ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNERNAME", "RPTOWNER_TITLE"]

frames, stats = [], {"quarters": 0, "p_rows": 0}
for zpath in sorted(SRC.glob("*_form345.zip")):
    with zipfile.ZipFile(zpath) as z:
        sub = pd.read_csv(z.open("SUBMISSION.tsv"), sep="\t", usecols=SUB_COLS, dtype=str)
        tr = pd.read_csv(z.open("NONDERIV_TRANS.tsv"), sep="\t", usecols=TR_COLS, dtype=str)
        ro = pd.read_csv(z.open("REPORTINGOWNER.tsv"), sep="\t", usecols=RO_COLS, dtype=str)
    f4 = sub[sub.DOCUMENT_TYPE == "4"]
    p = tr[(tr.TRANS_CODE == "P") & (tr.TRANS_ACQUIRED_DISP_CD == "A")].copy()
    p = p.drop_duplicates(subset=["ACCESSION_NUMBER", "NONDERIV_TRANS_SK"])
    m = p.merge(f4[SUB_COLS], on="ACCESSION_NUMBER", how="inner")
    m = m.merge(ro, on="ACCESSION_NUMBER", how="left")
    m["TRANS_SHARES"] = pd.to_numeric(m["TRANS_SHARES"], errors="coerce")
    m["TRANS_PRICEPERSHARE"] = pd.to_numeric(m["TRANS_PRICEPERSHARE"], errors="coerce")
    m["dollar_value"] = m["TRANS_SHARES"] * m["TRANS_PRICEPERSHARE"]
    frames.append(m)
    stats["quarters"] += 1
    stats["p_rows"] += len(m)
    print(zpath.name, len(m))
df = pd.concat(frames, ignore_index=True)
df.to_csv(OUT, index=False, compression="gzip")
print("total P-buy rows:", len(df), "filing range:",
      df["FILING_DATE"].min(), "->", df["FILING_DATE"].max())
print("title non-null frac:", round(float(df["RPTOWNER_TITLE"].notna().mean()), 4))
json.dump(stats, open("cfo_parse_stats.json", "w"), indent=2)
