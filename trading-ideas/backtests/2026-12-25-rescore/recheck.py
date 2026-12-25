"""独立复核：不引用 bt.py、rescore.py、gate.py。价格另下一份（query2），成交、成本、回归全部自己写。
复核及格的 r214、r681，和离 2 很近的 r193、r195、r364。t 和主脚本差 0.1 以内才算对上。"""
import io, itertools, json, math, os, sys, time, urllib.parse, urllib.request, zipfile
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
LAST = pd.Timestamp("2026-12-23")
FEE = {"SPY": 5, "QQQ": 5, "IWM": 5, "EFA": 5, "EEM": 8, "TLT": 5, "GLD": 5, "IEF": 5, "BIL": 5, "UUP": 5}   # 表外 20


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()


def bars(t):
    for host in ("query2", "query1", "query2"):
        try:
            z = json.loads(get("https://%s.finance.yahoo.com/v8/finance/chart/%s?period1=1072915200&period2=%d&interval=1d"
                               % (host, urllib.parse.quote(t), time.time())))["chart"]["result"][0]
            break
        except urllib.error.HTTPError:
            time.sleep(4)
    q, a = z["indicators"]["quote"][0], z["indicators"]["adjclose"][0]["adjclose"]
    i = pd.DatetimeIndex([pd.Timestamp(s, unit="s", tz="UTC").tz_convert("America/New_York").date() for s in z["timestamp"]])
    d = pd.DataFrame({"o": q["open"], "c": q["close"], "a": a}, index=i, dtype=float).dropna(subset=["c", "a"])
    d = d[~d.index.duplicated()]
    return pd.DataFrame({"C": d["a"], "O": (d["o"] * d["a"] / d["c"]).fillna(d["a"])}).loc[:LAST]


NAMES = "SPY QQQ IWM VNQ IEF TLT EFA EEM DBC GLD TIP BIL UUP VEA AGG".split()
B = {t: bars(t) for t in NAMES}
C = pd.DataFrame({t: B[t]["C"] for t in NAMES}).loc[lambda x: x["SPY"].notna()]
O = pd.DataFrame({t: B[t]["O"] for t in NAMES}).reindex(C.index)
raw = zipfile.ZipFile(io.BytesIO(get("https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip")))
RF = {}
for ln in raw.read(raw.namelist()[0]).decode("latin-1").splitlines():
    p = ln.split(",")
    if len(p) == 5 and p[0].strip().isdigit() and len(p[0].strip()) == 8:
        RF[pd.Timestamp(p[0].strip())] = float(p[4]) / 100
RF = pd.Series(RF).sort_index().reindex(C.index, method="ffill")

ym = C.index.year * 100 + C.index.month
ENDS = [g.iloc[-1] for _, g in pd.Series(C.index, index=C.index).groupby(ym) if g.iloc[-1] < pd.Timestamp("2026-12-01")]
M = C.loc[ENDS]


def chg(t, k, n):
    """第 k 个月末往回 n 个月的涨幅；不够长返回 nan。"""
    return M[t].iloc[k] / M[t].iloc[k - n] - 1 if k >= n else math.nan


def book(rule):
    W = {}
    for k, d in enumerate(ENDS):
        w = rule(k, d)
        if w:
            W[d] = w
    return W


def adaptive(k, d):
    s = {t: np.mean([chg(t, k, n) for n in (1, 3, 6, 12)]) for t in ("TLT", "GLD", "DBC")}
    return None if any(math.isnan(v) for v in s.values()) else {"SPY": .6, max(s, key=s.get): .4}


def haa_up(k, d):
    z = {t: sum(chg(t, k, n) for n in (1, 3, 6, 12)) for t in ("TIP", "SPY", "IEF", "BIL", "VEA")}
    if any(math.isnan(v) for v in z.values()):
        return None
    if min(z["TIP"], z["SPY"]) <= 0:
        return {"IEF": 1.} if z["IEF"] >= z["BIL"] else {"BIL": 1.}
    if all(12 * chg(t, k, 1) + 4 * chg(t, k, 3) + 2 * chg(t, k, 6) + chg(t, k, 12) > 0 for t in ("SPY", "VEA", "EEM", "AGG")):
        return {max(("SPY", "QQQ", "EEM"), key=lambda t: chg(t, k, 3) + chg(t, k, 6) + chg(t, k, 12)): 1.}
    return {"SPY": 1.}


def defense(k, d):
    s = {t: np.mean([chg(t, k, n) for n in (1, 3, 6, 12)]) for t in ("TLT", "GLD", "DBC", "UUP", "BIL")}
    if any(math.isnan(v) for v in s.values()):
        return None
    cash, w = s.pop("BIL"), {}
    for t, x in zip(sorted(s, key=s.get, reverse=True), (.4, .3, .2, .1)):
        u = t if s[t] >= cash else "SPY"
        w[u] = w.get(u, 0) + x
    return w


RET = C / C.shift(1) - 1


def triplet(k, d):
    z = {t: sum(chg(t, k, n) for n in (1, 3, 6, 12)) for t in ("TIP", "IEF", "BIL")}
    if any(math.isnan(v) for v in z.values()):
        return None
    if z["TIP"] <= 0:
        return {"IEF": 1.} if z["IEF"] > z["BIL"] else {"BIL": 1.}
    s = {t: np.mean([chg(t, k, n) for n in (3, 6, 12)]) for t in NAMES[:10]}
    floor = np.mean([chg("BIL", k, n) for n in (3, 6, 12)])
    good = [t for t in sorted(s, key=s.get, reverse=True) if s[t] > floor][:5]
    if len(good) < 3:
        return dict({t: 1 / 3 for t in good}, BIL=1 - len(good) / 3)
    e = C.index.get_loc(d)
    X = np.corrcoef(RET[good].iloc[e - 251:e + 1].values.T)
    i = min(itertools.combinations(range(len(good)), 3), key=lambda q: X[q[0], q[1]] + X[q[0], q[2]] + X[q[1], q[2]])
    return {good[j]: 1 / 3 for j in i}


def kh002():
    W, seven = {}, ("SPY", "EFA", "EEM", "VNQ", "IEF", "DBC", "GLD")
    for d in C.index[C.index.dayofweek == 4]:
        if d < pd.Timestamp("2007-03-01"):
            continue
        k = sum(x <= d for x in ENDS) - 1 if d < pd.Timestamp("2026-12-01") else len(ENDS) - 1
        fast = 12 * chg("TIP", k, 1) + 4 * chg("TIP", k, 3) + 2 * chg("TIP", k, 6) + chg("TIP", k, 12)
        if C.at[d, "TIP"] > M["TIP"].iloc[k - 11:k + 1].mean() and fast > 0:
            s = {t: chg(t, k, 12) for t in seven if not math.isnan(chg(t, k, 12))}
            W[d] = {t: .25 for t in sorted(s, key=s.get, reverse=True)[:4]}
        else:
            j = C.index.get_loc(d)
            W[d] = {"TLT" if C["SPY"].iloc[j] > C["SPY"].iloc[j - 9:j + 1].mean() else "UUP": 1.}
    return W


def tstat(y, x):
    """带截距的回归，截距的 t：普通和 Newey-West（滞后 4·(n/100)^(2/9)）取绝对值上更保守的那个。"""
    n = len(y); X = np.column_stack([np.ones(n), x]); inv = np.linalg.inv(X.T @ X)
    b = inv @ X.T @ y; e = y - X @ b
    s1 = math.sqrt(e @ e / (n - 2) * inv[0, 0])
    u = X * e[:, None]; S = u.T @ u; L = int(4 * (n / 100) ** (2 / 9))
    for l in range(1, L + 1):
        G = u[l:].T @ u[:-l]; S += (1 - l / (L + 1)) * (G + G.T)
    s2 = math.sqrt((inv @ S @ inv)[0, 0])
    return min(b[0] / s1, b[0] / s2)


def judge(W, cash=()):
    ts = sorted({t for w in W.values() for t in w}); idx = C.index
    T = np.zeros((len(idx), len(ts))); cur = np.zeros(len(ts))
    for i, d in enumerate(idx):
        if d in W and d >= pd.Timestamp("2006-01-01"):
            cur = np.array([W[d].get(t, 0.) for t in ts])
        T[i] = cur
    c, o, rf = C[ts].values, O[ts].values, RF.values
    fee = np.array([FEE.get(t, 20) for t in ts]) / 1e4
    a = int(np.argmax(T.sum(1) > 0)) + 2
    yo, yc = [], []
    for i in range(a, len(idx)):
        was, now = T[i - 2], T[i - 1]
        pay = np.abs(now - was) @ fee
        day = np.nan_to_num(c[i] / c[i - 1] - 1)
        stay = np.minimum(was, now)
        out = (was - stay) @ np.nan_to_num(o[i] / c[i - 1] - 1)
        inn = (now - stay) @ np.nan_to_num(c[i] / o[i] - 1)
        yo.append(stay @ day + (1 + out) * (1 + inn) - 1 - pay + (1 - now.sum()) * rf[i])
        yc.append(was @ day - pay + (1 - was.sum()) * rf[i])
    f = rf[a:]; risky = [j for j, t in enumerate(ts) if t not in cash]
    D = np.nan_to_num(c[a:] / c[a - 1:-1] - 1)
    live = np.isfinite(c[a - 1:-1][:, risky]) & np.isfinite(c[a:][:, risky])
    hold = (D[:, risky] * live).sum(1) / live.sum(1)
    top = D[:, max(risky, key=lambda j: T[:, j].mean())]
    q, s = (np.nan_to_num(C[t].values[a:] / C[t].values[a - 1:-1] - 1) for t in ("QQQ", "SPY"))
    r = {}
    for nm, y in (("开盘成交", np.array(yo)), ("收盘成交", np.array(yc))):
        for bn, x in (("QQQ", q), ("SPY", s), ("拿着不动", hold), ("拿得最多", top)):
            r[nm + "对" + bn] = round(tstat(y - f, x - f), 3)
    y = np.array(yo)
    return {"t": min(r.values()), "全部": r, "起": str(idx[a].date()), "年化": round(float(np.exp(np.log1p(y).sum() * 252 / len(y)) - 1), 4)}


if __name__ == "__main__":
    jobs = {"r193-carlson-adaptive-6040": (book(adaptive), ()), "r195-haa-simple-upgrade": (book(haa_up), ("BIL",)),
            "r364-defense-first": (book(defense), ()), "r214-haa-gated-triplet": (book(triplet), ("BIL",)),
            "r681-kh002-tip-gate-rotation": (kh002(), ())}
    res, bad = {}, 0
    for k, (w, cash) in jobs.items():
        z = judge(w, cash); main = json.load(open(os.path.join(HERE, "results_%s.json" % k), encoding="utf-8"))["tier"]
        z["主脚本 t"], z["差"] = main["t"], round(z["t"] - main["t"], 3)
        z["对上了"] = bool(abs(z["差"]) <= 0.1); bad += not z["对上了"]; res[k] = z
        print(k, "复核 t %.3f，主脚本 %.3f，差 %.3f，年化 %.2f%%/%.2f%%，%s" % (z["t"], main["t"], z["差"], 100 * z["年化"],
              100 * main["report_only"]["cagr"], "对上了" if z["对上了"] else "没对上"))
    json.dump(res, open(os.path.join(HERE, "recheck.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(bool(bad))
