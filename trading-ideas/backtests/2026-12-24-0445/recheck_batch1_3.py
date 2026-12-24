"""独立复核 r914b / r13 / r647 / r91 / r94：从头另写，不引用本轮任何脚本，也不引用 gate.py。
做法和原脚本不同：先把 5 分钟线摆成「天 × 78」的矩阵，逐天生成一张「每根 bar 开盘时持有几股」的表，再用逐 bar 的价差算盈亏；
成本公式照 AGENT.md 自己重写。用法：WORK=... python3 recheck_batch1_3.py"""
import os, json, math
import numpy as np, pandas as pd
W = os.environ["WORK"]; HERE = os.path.dirname(os.path.abspath(__file__))
px = pd.read_parquet(W + "/data/sp/prices.parquet", columns=["date", "ticker", "open", "close", "adj_close"])
A = {t: px[px.ticker == t].set_index("date").sort_index() for t in ("SPY", "QQQ")}
rl = [l.split(",") for l in open(W + "/rf_daily_hybrid.csv") if l[:8].isdigit()]
RF = pd.Series([float(x[4]) / 100 for x in rl], index=pd.to_datetime([x[0] for x in rl]))


def load(s):
    f = pd.read_csv(f"{W}/intra/{s}-5m.tsv", sep="\t"); ts = pd.to_datetime(f.Date, format="%m/%d/%Y %H:%M:%S")
    f["d"] = ts.dt.normalize(); f["k"] = ((ts - f.d).dt.total_seconds() / 60 - 570) / 5; f["k"] = f.k.astype(int)
    M = {c: f.pivot(index="d", columns="k", values=c).reindex(columns=range(78)) for c in ("Open", "High", "Low", "Close", "Volume")}
    keep = M["Close"].index.isin(A["SPY"].index); M = {c: m[keep] for c, m in M.items()}
    end = M["Close"].apply(lambda r: r.last_valid_index(), axis=1); live = np.arange(78)[None] <= end.values[:, None]
    hole = live & M["Close"].isna().values                      # 停牌缺的 bar：高低收拿停牌前收盘，开盘拿复牌后第一根的开盘，成交量 0
    if hole.any(): print(s, "盘中缺 bar", int(hole.sum()), "根，在", [str(x.date()) for x in M["Close"].index[hole.any(1)]])
    fc, fo = M["Close"].ffill(axis=1), M["Open"].bfill(axis=1); fc = fc.fillna(fo)
    return {c: (m.fillna(0) if c == "Volume" else m.where(~hole, fo if c == "Open" else fc)).where(live) for c, m in M.items()}


def side_cost(p, spread_bps):                       # 每股 0.005 佣金 + 半个价差（最少 1 美分）+ 卖出监管费摊半
    return (0.005 + max(0.01, p * spread_bps / 1e4) / 2 + 0.000003 + 0.0000975) / p + 0.103 / 1e4


def tstat(y, x, rf):                                # OLS 和 Newey-West 里小的
    y, x = y - rf, x - rf; n = len(y); X = np.c_[np.ones(n), x]; P = np.linalg.pinv(X); b = P @ y; e = y - X @ b
    V = np.linalg.inv(X.T @ X); o = b[0] / math.sqrt(e @ e / (n - 2) * V[0, 0]); L = int(4 * (n / 100) ** (2 / 9)); u = X * e[:, None]; S = u.T @ u
    for l in range(1, L + 1):
        G = u[l:].T @ u[:-l]; S = S + (1 - l / (L + 1)) * (G + G.T)
    return min(o, b[0] / math.sqrt((V @ S @ V)[0, 0]))


def pnl(o, c_last, m, hold, c):
    """hold[k] = 第 k 根开盘那一刻换成的股数（一直到下次变）。盈亏 = 逐根开盘到开盘 × 股数，最后一根到收盘；成本按成交金额"""
    p = np.append(o[:m], c_last); h = hold[:m]; tr = np.abs(np.diff(np.r_[0.0, h, 0.0]))
    return float((h * np.diff(p)).sum() - c * (tr * p).sum()), float((np.clip(-np.diff(np.r_[0.0, h]), 0, None) * (h < 0) * p[:-1]).sum())


def noise(M, c, vt, delay):
    O, H, L, C, V = (M[k].values for k in ("Open", "High", "Low", "Close", "Volume")); n = len(O); out = np.zeros(n)
    m = np.isfinite(C).sum(1); last = np.array([C[i, m[i] - 1] for i in range(n)]); ret = np.r_[np.nan, last[1:] / last[:-1] - 1]
    mv = np.abs(C / O[:, [0]] - 1)
    for i in range(15, n):
        band = pd.DataFrame(mv[i - 14:i]).mean().values; sd = np.std(ret[i - 14:i], ddof=1)
        q = (min(4.0, 0.02 / sd) if vt else 1.0) / O[i, 0]; hi, lo = max(O[i, 0], last[i - 1]), min(O[i, 0], last[i - 1])
        tp = (H[i] + L[i] + C[i]) / 3; vw = np.nancumsum(tp * V[i]) / np.nancumsum(V[i]); hold = np.zeros(78); st = 0
        for k in range(5, 72, 6):
            if k + 1 + delay >= m[i]: break
            U, D = hi * (1 + band[k]), lo * (1 - band[k]); z = C[i, k]
            # 任何整点：多头要在 max(U, VWAP) 上面才留；空头对称；没仓位的只看过没过 U / D
            if st == 1 and z >= max(U, vw[k]): new = 1
            elif st == -1 and z <= min(D, vw[k]): new = -1
            else:
                new = 1 if z > U else -1 if z < D else 0
                if new == st: new = 0
            st = new; hold[k + 1 + delay:] = st * q
        r, sh = pnl(O[i], last[i], m[i], hold, c); out[i] = r - sh * 0.005 / 252
    return pd.Series(out, index=M["Open"].index)


def opex(M, c, delay):
    O, C = M["Open"], M["Close"]; out = pd.Series(0.0, index=O.index)
    for (y, mo), g in out.groupby([O.index.year, O.index.month]):
        f = pd.date_range(f"{y}-{mo:02d}-01", periods=31); f = [x for x in f if x.month == mo and x.weekday() == 4][2]
        if f in out.index: out[f] = 1 - C.loc[f].dropna().iloc[-1] / O.loc[f, delay] - 2 * c - 0.005 / 252
    return out


def orb_sel(M, c, delay):
    O, H, L, C, V = (M[k].values for k in ("Open", "High", "Low", "Close", "Volume")); n = len(O); out = np.zeros(n)
    for i in range(20, n):
        b = C[i, 0] - O[i, 0]
        if b == 0 or abs(b) < 0.5 * (H[i, 0] - L[i, 0]) or V[i, 0] <= V[i - 20:i, 0].mean(): continue
        s = 1.0 if b > 0 else -1.0
        if s * (O[i, 1] - (H[i, 0] + L[i, 0] + C[i, 0]) / 3) <= 0: continue
        e = O[i, 1 + delay]; stp = L[i, 0] if s > 0 else H[i, 0]; R = s * (e - stp); q = min(0.01 / abs(R), 4 / e) if R else 4 / e
        if R <= 0: out[i] = -2 * c * q * e; continue
        m = int(np.isfinite(C[i]).sum()); x = C[i, m - 1]; T = e + s * 10 * R
        worst, best = (L[i], H[i]) if s > 0 else (H[i], L[i])
        for k in range(1 + delay, m):
            if s * (worst[k] - stp) <= 0:
                x = (O[i, k + 1] if k + 1 < m else C[i, k]) if delay else (O[i, k] if k > 1 and s * (O[i, k] - stp) <= 0 else stp); break
            if s * (best[k] - T) >= 0:
                x = (O[i, k + 1] if k + 1 < m else C[i, k]) if delay else (O[i, k] if k > 1 and s * (O[i, k] - T) >= 0 else T); break
        out[i] = q * (s * (x - e) - c * (e + x)) - (q * e * 0.005 / 252 if s < 0 else 0)
    return pd.Series(out, index=M["Open"].index)


def kauf(M, c, delay):
    O, H, L, C = (M[k].values for k in ("Open", "High", "Low", "Close")); n = len(O); m = np.isfinite(C).sum(1); out = np.zeros(n)
    last = np.array([C[i, m[i] - 1] for i in range(n)]); hh, ll = np.nanmax(H, 1), np.nanmin(L, 1); pc = np.r_[np.nan, last[:-1]]
    tr = np.nanmax(np.c_[hh - ll, np.abs(hh - pc), np.abs(ll - pc)], 1); a = tr[0]; atr = [a]
    for x in tr[1:]: a = a + (x - a) / 14; atr.append(a)
    ret = np.r_[np.nan, last[1:] / last[:-1] - 1]
    for i in range(15, n):
        q = 0.02 / np.std(ret[i - 14:i], ddof=1) / O[i, 0]; w = 0.5 * atr[i - 1]; st = 0; hold = np.zeros(78)
        for k in range(2, m[i] - 1, 3):
            z = C[i, k]
            if st and st * (z - O[i, 0]) <= 0: st = 0
            if st == 0: st = 1 if z > O[i, 0] + w else -1 if z < O[i, 0] - w else 0
            if k + 1 + delay < m[i]: hold[k + 1 + delay:] = st * q
        r, sh = pnl(O[i], last[i], m[i], hold, c); out[i] = r - sh * 0.005 / 252
    return pd.Series(out, index=M["Open"].index)


Q, S, T = load("qqq"), load("spy"), load("tqqq")
last = lambda M: M["Close"].apply(lambda r: r.dropna().iloc[-1], axis=1)
tl = last(T); raw = tl.copy()
for d, k in (("2017-01-12", 2), ("2018-05-24", 3), ("2021-01-21", 2), ("2022-01-13", 2), ("2025-11-20", 2)): raw[raw.index < d] *= k
cq, cs, ct = side_cost(last(Q).median(), .3), side_cost(last(S).median(), .3), side_cost(raw.median(), 2)
ix = Q["Open"].index; qr, sr = (A[t].adj_close.pct_change().reindex(ix) for t in ("QQQ", "SPY")); rf = RF.reindex(ix, method="ffill"); tq = tl.pct_change()
chk = (last(Q) / A["QQQ"].close.reindex(ix) - 1).abs(), (Q["Open"][0] / A["QQQ"].open.reindex(ix) - 1).abs()
print("5 分钟线对日线：收盘差中位 %.5f 最大 %.4f；开盘差中位 %.5f 最大 %.4f" % (chk[0].median(), chk[0].max(), chk[1].median(), chk[1].max()))
JOBS = {"r914b-qqq-noise-area-vwap-voltarget": (lambda c, d: noise(Q, c, True, d) + rf, cq, "QQQ", "2024-08-31"),
        "r13-noise-area-nq": (lambda c, d: noise(Q, c, False, d) + rf, cq, "QQQ", "2024-08-31"),
        "r647-qqq-opex-friday-short": (lambda c, d: opex(Q, c, d) + rf, cq, "QQQ", None),
        "r91-tqqq-5min-orb": (lambda c, d: orb_sel(T, c, d) + qr, ct, "MIX", None),
        "r94-concretum-atr-breakout-baseline": (lambda c, d: kauf(S, c, d) + rf, cs, "SPY", None)}
out = {}
for rid, (f, c, own, pub) in JOBS.items():
    J = json.load(open(f"{HERE}/results_{rid}.json"))["tier"]; a, z = J["window"]; m = (ix >= a) & (ix <= z)
    ow = {"QQQ": qr, "SPY": sr, "MIX": (qr + tq) / 2}[own]; ts = []; ps = []
    for d in (0, 1):
        y = f(c, d)
        ts += [tstat(y[m].values, b[m].values, rf[m].values) for b in (qr, sr, ow)]
        if pub:
            p = m & (ix > pub); ps += [tstat(y[p].values, b[p].values, rf[p].values) for b in (qr, sr)]
    t, p = min(ts), min(ps) if ps else None
    ok = abs(t - J["t"]) <= 0.1 and (p is None or abs(p - J["post_t"]) <= 0.1)
    out[rid] = {"t": round(float(t), 4), "t_main": J["t"], "post_t": p and round(float(p), 4), "post_t_main": J["post_t"], "ok": bool(ok)}; print(rid, out[rid])
json.dump(out, open(HERE + "/recheck_batch1_3.json", "w"), ensure_ascii=False, indent=1)
