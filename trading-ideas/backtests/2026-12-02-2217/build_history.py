"""r53 数据准备：从 git 历史重建 (1) 每月末时点的正委员会名单，(2) ticker -> GICS 行业（各历史版本并集）。
用法：python build_history.py DATA -> DATA/committee_monthly.csv、DATA/sector_hist.csv
"""
import sys, os, subprocess, io
import pandas as pd, yaml
D = sys.argv[1]

def git(repo, *a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, check=True).stdout

# (1) 委员会：每个月末取不晚于月末的最新版本
cl = os.path.join(D, "cl")
log = [l.split() for l in git(cl, "log", "--format=%H %cI", "--", "committee-membership-current.yaml").splitlines()]
log = pd.DataFrame(log, columns=["h", "t"]); log["t"] = pd.to_datetime(log.t, utc=True).dt.tz_localize(None)
log = log.sort_values("t")
rows = []
for me in pd.date_range("2014-12-31", "2026-11-30", freq="ME"):
    c = log[log.t <= me + pd.Timedelta(days=1)]
    if c.empty: continue
    h = c.h.iloc[-1]
    y = yaml.safe_load(git(cl, "show", f"{h}:committee-membership-current.yaml"))
    for code, mem in y.items():
        if len(code) != 4 or not mem: continue
        for m in mem:
            rows.append((me.date(), h[:10], code, m.get("name", ""), m.get("bioguide", ""), m.get("title", "")))
cm = pd.DataFrame(rows, columns=["month_end", "commit", "committee", "name", "bioguide", "title"])
cm.to_csv(os.path.join(D, "committee_monthly.csv"), index=False)
print("committee rows", len(cm), "months", cm.month_end.nunique(), "commits", cm.commit.nunique())

# 姓名/州：legislators-current + historical（当前版本即可，静态属性）
leg = []
for f in ["legislators-current.yaml", "legislators-historical.yaml"]:
    for p in yaml.safe_load(open(os.path.join(cl, f))):
        terms = p.get("terms", [])
        if not terms or terms[-1].get("end", "") < "2013-01-01": continue
        n = p["name"]
        leg.append((p["id"]["bioguide"], n.get("first", ""), n.get("last", ""), n.get("nickname", ""), n.get("official_full", ""), terms[-1].get("state", "")))
pd.DataFrame(leg, columns=["bioguide", "first", "last", "nickname", "official_full", "state"]).to_csv(os.path.join(D, "legislators.csv"), index=False)

# (2) 行业：constituents.csv 各历史版本
spc = os.path.join(D, "spc")
hs = git(spc, "log", "--format=%H %cI", "--", "data/constituents.csv").split("\n")
sec = {}
for line in reversed([l for l in hs if l]):  # 从旧到新，新版本覆盖
    h = line.split()[0]
    try:
        df = pd.read_csv(io.StringIO(git(spc, "show", f"{h}:data/constituents.csv")))
    except Exception:
        continue
    scol = [c for c in df.columns if "sector" in c.lower()]
    if not scol: continue
    for t, s in zip(df.iloc[:, 0], df[scol[0]]):
        sec[str(t).strip().upper().replace(".", "-")] = s
pd.Series(sec, name="sector").rename_axis("ticker").to_csv(os.path.join(D, "sector_hist.csv"))
print("versions", len([l for l in hs if l]), "tickers with sector", len(sec), pd.Series(sec).value_counts().to_dict())
