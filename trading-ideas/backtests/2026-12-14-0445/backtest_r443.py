"""2026-12-14（claude，0445 PT）第四批：r443 过去 120 个月收益 + 提升树（Li, Rossi, Yan & Zheng 2025 JFE 的 PR120），
S&P 500 时点成分，每年 6 月末十分位多空、持有 12 个月。规则见 PRE_REGISTER_r443.md。用法：python3 backtest_r443.py r443。"""
import sys
import numpy as np, pandas as pd
import lightgbm as lgb
import lib, xs_engine as xe, common_run as cr

NAMES = {"r443": "r443-sp500-past-return-boosted-trees"}
PARAMS = dict(num_leaves=31, learning_rate=0.05, n_estimators=300, min_child_samples=200, subsample=0.8,
              subsample_freq=1, colsample_bytree=0.8, random_state=0, verbose=-1)

# 月度复权收盘（1968 起，全部标的）
p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "adj_close"])
p = p[p.ticker != "SPY"]
p["m"] = p.date.dt.to_period("M")
ME = p.sort_values("date").groupby(["m", "ticker"]).adj_close.last().unstack()
del p
RM = ME.pct_change(fill_method=None)            # 月收益（缺失=无价格）
mem = pd.read_parquet(xe.os.path.join(lib.WORK, "data", "sp", "membership_intervals.parquet"))
months = ME.index


def members(per):
    d = per.to_timestamp(how="end")
    m = mem[(mem.start <= d) & (mem.end.isna() | (mem.end > d))].ticker
    return [t for t in m if t in ME.columns and pd.notna(ME.at[per, t])]


def features(per, names):
    k = months.get_loc(per)
    block = RM.iloc[k - 119:k + 1][names]       # 120 个月，最后一行=当月
    ok = block.iloc[-12:].notna().all().values
    X = block.rank(axis=1, pct=True) * 2 - 1    # 每个月截面按秩缩放到 (−1, 1]
    X = X.fillna(0.0).values.T[:, ::-1]         # 列 0 = 最近一个月
    return X, ok


def target(per, names):
    k = months.get_loc(per)
    fut = RM.iloc[k + 1:k + 13][names]
    cum = (1 + fut.fillna(0.0)).prod() - 1
    return (cum - cum.mean()).values


def dataset(year):
    per = pd.Period("%d-06" % year, "M")
    names = members(per)
    X, ok = features(per, names)
    return per, [n for n, o in zip(names, ok) if o], X[ok]


if __name__ == "__main__":
    cache = {}
    for y in range(1978, 2027):
        cache[y] = dataset(y)
    picks = {}
    for y in range(2006, 2027):
        Xs, ys = [], []
        for yy in range(1978, y):
            per, names, X = cache[yy]
            Xs.append(X); ys.append(target(per, names))
        model = lgb.LGBMRegressor(**PARAMS).fit(np.vstack(Xs), np.concatenate(ys))
        per, names, X = cache[y]
        pred = pd.Series(model.predict(X), index=names).rank(method="first")
        n = len(pred); k = int(n / 10)
        picks[y] = (list(pred[pred > n - k].index), list(pred[pred <= k].index))
        print(y, "train rows", sum(len(a) for a in ys), "universe", n, "legs", k, flush=True)
    C, _ = xe.load_panel()
    idx = C.index
    pos = [np.where((idx.year == y) & (idx.month == 6))[0][-1] for y in range(2006, 2027)]
    pos.append(np.where(idx <= pd.Timestamp(cr.END))[0][-1])
    pos = np.array(pos)
    yr_of = {pp: 2006 + i for i, pp in enumerate(pos[:-1])}

    def pick(d):
        L, S = picks[yr_of[d]]
        return [t for t in L if t in C.columns], [t for t in S if t in C.columns]

    v = "r443"
    P = xe.run_portfolio(C, pos, pick, long_only=False)
    out = cr.finish(C, P, NAMES[v], v, False,
                    "过去 120 个月收益按月截面秩缩放为特征，LightGBM 逐年递归训练（1978 起），6 月末预测下一年收益十分位多空，持有 12 个月",
                    extra={"model_params": PARAMS, "rebalances_june": len(pos) - 1})
    f, h = out["full"], out["holdout"]
    print(v, out["tier"], "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"] * 100, 2), "beta", round(f["beta"], 2),
          "| hold", round(h["alpha_annual"] * 100, 2), round(h["t_gate"], 2), "| entries", out["stock_entries"])
