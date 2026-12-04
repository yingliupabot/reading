"""r60 数据准备：congress-legislators 的现任 + 历史名单 -> (1) legislators.csv（同 2026-12-02-2217/build_history.py 的姓名/州表）
(2) terms_party.csv（bioguide, type, start, end, party），用于按申报日取党派。
用法：python3 build_party.py DATA
"""
import sys, os
import pandas as pd, yaml
D = sys.argv[1]
cl = os.path.join(D, "cl")
leg, terms = [], []
for f in ["legislators-current.yaml", "legislators-historical.yaml"]:
    for p in yaml.safe_load(open(os.path.join(cl, f))):
        ts = p.get("terms", [])
        if not ts or ts[-1].get("end", "") < "2013-01-01":
            continue
        n = p["name"]; b = p["id"]["bioguide"]
        leg.append((b, n.get("first", ""), n.get("last", ""), n.get("nickname", ""), n.get("official_full", ""), ts[-1].get("state", "")))
        for t in ts:
            if t.get("end", "") >= "2013-01-01":
                terms.append((b, t["type"], t["start"], t["end"], t.get("party", "")))
pd.DataFrame(leg, columns=["bioguide", "first", "last", "nickname", "official_full", "state"]).to_csv(os.path.join(D, "legislators.csv"), index=False)
tp = pd.DataFrame(terms, columns=["bioguide", "type", "start", "end", "party"])
tp.to_csv(os.path.join(D, "terms_party.csv"), index=False)
print("legislators", len(leg), "terms", len(tp), tp.party.value_counts().to_dict())
