"""r57 数据准备：从 datasets/s-and-p-500-companies 的 git 历史重建 ticker -> 总部所在州（各版本并集，新版本覆盖旧版本）。
用法：python3 build_hq.py DATA -> DATA/hq_hist.csv（ticker, hq_raw, hq_state）
"""
import sys, os, subprocess, io
import pandas as pd, re
D = sys.argv[1]
ST = {"Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA", "Colorado": "CO",
      "Connecticut": "CT", "Delaware": "DE", "District of Columbia": "DC", "Washington, D.C.": "DC", "D.C.": "DC",
      "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID", "Illinois": "IL", "Indiana": "IN", "Iowa": "IA",
      "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA",
      "Michigan": "MI", "Minnesota": "MN", "Mississippi": "MS", "Missouri": "MO", "Montana": "MT", "Nebraska": "NE",
      "Nevada": "NV", "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY",
      "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR", "Pennsylvania": "PA",
      "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX", "Utah": "UT",
      "Vermont": "VT", "Virginia": "VA", "Washington": "WA", "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
      "Puerto Rico": "PR"}

def state_of(loc):
    if not isinstance(loc, str):
        return None
    loc = re.sub(r"\[[^\]]*\]", "", loc).strip()   # 去掉维基脚注 [2]（数据清洗）
    if "," not in loc:
        return None
    s = loc.rsplit(",", 1)[1].strip()
    if s in ("D.C.", "DC") or loc.strip().startswith("Washington, D.C"):
        return "DC"
    return ST.get(s)      # 美国以外（Ireland、UK 等）→ None

def git(repo, *a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, check=True).stdout

spc = os.path.join(D, "spc")
hs = [l.split()[0] for l in git(spc, "log", "--format=%H", "--", "data/constituents.csv").splitlines() if l]
hq, nver = {}, 0
for h in reversed(hs):   # 旧 -> 新
    try:
        df = pd.read_csv(io.StringIO(git(spc, "show", f"{h}:data/constituents.csv")))
    except Exception:
        continue
    col = [c for c in df.columns if "headquarter" in c.lower() or c.lower() == "address of headquarters"]
    if not col:
        continue
    nver += 1
    for t, loc in zip(df.iloc[:, 0], df[col[0]]):
        hq[str(t).strip().upper().replace(".", "-")] = loc
out = pd.DataFrame({"ticker": list(hq), "hq_raw": list(hq.values())})
out["hq_state"] = out.hq_raw.map(state_of)
out.to_csv(os.path.join(D, "hq_hist.csv"), index=False)
print("versions with HQ", nver, "tickers", len(out), "with US state", int(out.hq_state.notna().sum()))
print("non-US / unparsed sample:", out[out.hq_state.isna()].hq_raw.head(15).tolist())
