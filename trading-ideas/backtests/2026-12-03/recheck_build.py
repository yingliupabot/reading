"""Independent recheck data build for r53 (written fresh from PRE_REGISTER.md only).

Rebuilds, from the same public sources:
  (1) committee_monthly_mine.csv - for each month-end 2014-12-31..2026-11-30, the
      latest committee-membership-current.yaml version committed no later than
      month-end + 1 day; only 4-char (full) committees.
  (2) legislators_mine.csv - static legislator identity (bioguide, first, last,
      nickname, official_full, last-term state) for terms ending >= 2013-01-01.
  (3) sector_hist_mine.csv - ticker -> GICS sector, latest version wins, walking
      data/constituents.csv history old -> new.
Usage: python3 recheck_build.py DATA_DIR
"""
import io
import os
import subprocess
import sys

import pandas as pd
import yaml

D = sys.argv[1]


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", repo, *args], capture_output=True, text=True, check=True
    ).stdout


# (1) committee monthly snapshots
cl = os.path.join(D, "cl")
log_lines = git(
    cl, "log", "--format=%H %cI", "--", "committee-membership-current.yaml"
).splitlines()
log = pd.DataFrame(
    [line.split() for line in log_lines], columns=["h", "t"]
)
log["t"] = pd.to_datetime(log["t"], utc=True).dt.tz_localize(None)
log = log.sort_values("t")

rows = []
for me in pd.date_range("2014-12-31", "2026-11-30", freq="M"):
    cand = log[log["t"] <= me + pd.Timedelta(days=1)]
    if cand.empty:
        continue
    h = cand["h"].iloc[-1]
    doc = yaml.safe_load(git(cl, "show", f"{h}:committee-membership-current.yaml"))
    for code, members in doc.items():
        if len(code) != 4 or not members:
            continue
        for m in members:
            rows.append(
                (
                    me.date(),
                    h[:10],
                    code,
                    m.get("name", ""),
                    m.get("bioguide", ""),
                    m.get("title", ""),
                )
            )
cm = pd.DataFrame(
    rows,
    columns=["month_end", "commit", "committee", "name", "bioguide", "title"],
)
cm.to_csv(os.path.join(D, "committee_monthly_mine.csv"), index=False)
print(
    "committee rows",
    len(cm),
    "months",
    cm["month_end"].nunique(),
    "commits",
    cm["commit"].nunique(),
)

# (2) legislators (static identity)
leg = []
for fname in ["legislators-current.yaml", "legislators-historical.yaml"]:
    for person in yaml.safe_load(open(os.path.join(cl, fname))):
        terms = person.get("terms", [])
        if not terms or terms[-1].get("end", "") < "2013-01-01":
            continue
        n = person["name"]
        leg.append(
            (
                person["id"]["bioguide"],
                n.get("first", ""),
                n.get("last", ""),
                n.get("nickname", ""),
                n.get("official_full", ""),
                terms[-1].get("state", ""),
            )
        )
pd.DataFrame(
    leg,
    columns=["bioguide", "first", "last", "nickname", "official_full", "state"],
).to_csv(os.path.join(D, "legislators_mine.csv"), index=False)
print("legislators", len(leg))

# (3) sector history, latest version wins
spc = os.path.join(D, "spc")
hist = [
    line
    for line in git(spc, "log", "--format=%H %cI", "--", "data/constituents.csv").split(
        "\n"
    )
    if line
]
sec = {}
for line in reversed(hist):  # old -> new, later overwrites
    h = line.split()[0]
    try:
        df = pd.read_csv(io.StringIO(git(spc, "show", f"{h}:data/constituents.csv")))
    except Exception:
        continue
    scol = [c for c in df.columns if "sector" in c.lower()]
    if not scol:
        continue
    for t, s in zip(df.iloc[:, 0], df[scol[0]]):
        sec[str(t).strip().upper().replace(".", "-")] = s
pd.Series(sec, name="sector").rename_axis("ticker").to_csv(
    os.path.join(D, "sector_hist_mine.csv")
)
print("versions", len(hist), "tickers with sector", len(sec))
