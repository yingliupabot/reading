"""2026-12-14（claude，0445 PT）r443 的预注册救援 r443b：同一 PR120 + LightGBM（每年 6 月重训），
改成 12 个错开批次（每个日历月一个批次，每批每年在自己的月份末调仓、持 12 个月），组合 = 12 批等权平均。
批次从 2005-12 起建，到 2006-11 全部建满，评估从 2006-12 起。规则见 PRE_REGISTER_r443.md 第 14 节。"""
import numpy as np, pandas as pd
import lightgbm as lgb
import lib, xs_engine as xe, common_run as cr
import backtest_r443 as b

NAME = "r443b-sp500-past-return-boosted-trees-staggered"


def dataset_at(per):
    names = b.members(per)
    X, ok = b.features(per, names)
    return [n for n, o in zip(names, ok) if o], X[ok]


if __name__ == "__main__":
    june = {y: b.dataset(y) for y in range(1978, 2027)}
    models = {}
    for y in range(2005, 2027):
        Xs = [june[yy][2] for yy in range(1978, y)]
        ys = [b.target(june[yy][0], june[yy][1]) for yy in range(1978, y)]
        models[y] = lgb.LGBMRegressor(**b.PARAMS).fit(np.vstack(Xs), np.concatenate(ys))
        print("model", y, flush=True)
    picks = {}
    for per in pd.period_range("2005-12", "2026-10", freq="M"):
        y = per.year if per.month >= 6 else per.year - 1      # 最近一次 6 月重训的模型
        names, X = dataset_at(per)
        pred = pd.Series(models[y].predict(X), index=names).rank(method="first")
        n = len(pred); k = int(n / 10)
        picks[per] = (list(pred[pred > n - k].index), list(pred[pred <= k].index))
    C, _ = xe.load_panel()
    idx = C.index
    per_idx = idx.to_period("M")
    end_pos = np.where(idx <= pd.Timestamp(cr.END))[0][-1]
    acc = None; entries = 0; sizes = []
    for m0 in range(12):
        starts = [p for p in picks if p.month % 12 == m0]
        starts = sorted(starts)
        pos = [np.where(per_idx == p)[0][-1] for p in starts]
        pmap = dict(zip(pos, starts))
        pos.append(end_pos)
        pos = np.array(sorted(set(pos)))

        def pick(d, pmap=pmap):
            L, S = picks[pmap[d]]
            return [t for t in L if t in C.columns], [t for t in S if t in C.columns]

        P = xe.run_portfolio(C, pos, pick, long_only=False)
        if acc is None:
            acc = {k: P[k] / 12.0 for k in ("gross", "turn", "short_on")}
        else:
            for k in ("gross", "turn", "short_on"):
                acc[k] = acc[k] + P[k] / 12.0
        entries += P["entries"]; sizes += P["sizes"]
        print("tranche", m0, "rebalances", len(P["sizes"]), flush=True)
    acc["entries"] = entries; acc["sizes"] = sizes
    out = cr.finish(C, acc, NAME, "r443b", False,
                    "同 r443 模型；12 个错开批次（每个日历月末一个批次、各持 12 个月）等权平均，模型每年 6 月重训",
                    extra={"model_params": b.PARAMS, "tranches": 12})
    f, h = out["full"], out["holdout"]
    print("r443b", out["tier"], "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"] * 100, 2), "beta", round(f["beta"], 2),
          "| hold", round(h["alpha_annual"] * 100, 2), round(h["t_gate"], 2), "| entries", out["stock_entries"])
