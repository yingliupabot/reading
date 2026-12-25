"""第二批的独立复核：不引用 bt.py、rescore7.py、gate.py，沿用 recheck.py 另下的价格和自己写的成交、回归。
r626 的最小方差不用 scipy，逐个试哪几只顶到 25%、哪几只是 0，直接解方程。另外复核 r626b、r279、r651。"""
import itertools, json, os, sys
import numpy as np, pandas as pd
import recheck as rk
from recheck import C, ENDS, M, chg

POOL = ("SPY", "QQQ", "IWM", "EFA", "EEM", "VNQ", "GLD", "DBC", "IEF", "TLT")


def smallest_variance(V, cap=0.25):
    n, best = len(V), None
    for kind in itertools.product((0, 1, 2), repeat=n):                 # 0 = 空，1 = 顶到上限，2 = 中间
        x = np.where(np.array(kind) == 1, cap, 0.0); free = [i for i in range(n) if kind[i] == 2]; left = 1 - x.sum()
        if not free:
            if abs(left) > 1e-12:
                continue
        elif left <= 0:
            continue
        else:
            A = np.zeros((len(free) + 1,) * 2); A[:-1, :-1] = 2 * V[np.ix_(free, free)]; A[:-1, -1] = A[-1, :-1] = 1
            x[free] = np.linalg.solve(A, np.append(-2 * V[np.ix_(free, range(n))] @ x, left))[:-1]
        if x.min() < -1e-12 or x.max() > cap + 1e-12:
            continue
        v = x @ V @ x
        if best is None or v < best[0]:
            best = (v, x)
    return best[1]


def threefold(lazy):
    out, was, keep = {}, None, None
    for k, d in enumerate(ENDS):
        s = {t: np.mean([chg(t, k, n) for n in (1, 3, 6, 12)]) for t in POOL + ("TIP", "BIL")}
        if any(np.isnan(v) for v in s.values()):
            continue
        if s["TIP"] > 0:
            six = sorted(sorted(POOL), key=s.get, reverse=True)[:6]
            R = np.array([[chg(t, j, 1) for t in six] for j in range(max(k - 35, 1), k + 1)])
            if len(R) == 36 and np.isfinite(R).all():
                V = np.cov(R.T); V = (V + np.diag(np.diag(V))) / 2
                w = dict(zip(six, smallest_variance(V)))
            else:
                w = {t: 1 / 6 for t in six}
            now = frozenset(six)
        else:
            now, w = ("IEF", {"IEF": 1.0}) if s["IEF"] > s["BIL"] else ("cash", {"IEF": 0.0})
        if not lazy or now != was:
            was, keep = now, w
        out[d] = keep
    return out


def oil_bond():
    uso = rk.bars("USO")["C"].reindex(C.index); a, b = C["TLT"], uso
    x, y = a - a.rolling(14).mean(), b - b.rolling(30).mean(); out, on = {}, None
    for d in C.index:
        if x[d] < 0 and y[d] < 0:
            on = 1.0
        elif x[d] > 0 and y[d] > 0:
            on = 0.0
        if on is not None and (out or on is not None):
            out[d] = {"TLT": on}
    return out


if __name__ == "__main__":
    HERE = os.path.dirname(os.path.abspath(__file__)); res, bad = {}, 0
    rk.FEE["USO"] = 5
    for k, w in {"r626-tfaa-threefold": threefold(False), "r626b-tfaa-low-turnover-rescue": threefold(True),
                 "r279-uso-tlt-longonly-rescue": oil_bond()}.items():
        z = rk.judge(w); main = json.load(open(os.path.join(HERE, "results_%s.json" % k), encoding="utf-8"))["tier"]
        z["主脚本 t"], z["差"] = main["t"], round(z["t"] - main["t"], 3); z["对上了"] = bool(abs(z["差"]) <= 0.1); bad += not z["对上了"]; res[k] = z
        print(k, "复核 t %.3f，主脚本 %.3f，差 %.3f，起 %s/%s，年化 %.2f%%/%.2f%%，%s" % (z["t"], main["t"], z["差"], z["起"], main["window"][0],
              100 * z["年化"], 100 * main["report_only"]["cagr"], "对上了" if z["对上了"] else "没对上"))
    json.dump(res, open(os.path.join(HERE, "recheck7.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(bool(bad))
