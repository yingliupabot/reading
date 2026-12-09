"""从各轮 returns_<id>.csv 拼 T×N 试验收益矩阵的汇总脚本。

输入约定（见 trading-ideas/backtests/README.md）：每轮回测在当轮目录写
returns_<id>.csv，列为 date,strategy,spy（日期 + 策略收益 + 对齐的 SPY 收益，
均为小数简单收益）。本脚本按 date 外连接拼成一个矩阵：行是日期，列是各试验 id，
缺失记空（NaN），供 common/trials.py 的 DSR/SPA/PBO 用。

用法：
    python build_trial_matrix.py [--root trading-ideas/backtests] [--out trial_matrix.csv]
    python build_trial_matrix.py --out /tmp/m.csv --min-obs 252
输出：CSV（date 列 + 每试验一列）与同名 .npy（可选，--npy 才写）。
历史轮次没有 returns_<id>.csv——矩阵只能从新门起攒，N 会被低估，报告里须明说。
"""
import argparse
import glob
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = os.path.join(HERE, "..")


def find_returns_files(root):
    """root 下所有 returns_<id>.csv（按路径排序）。返回 [(id, path)]。"""
    out = []
    for path in sorted(glob.glob(os.path.join(root, "**", "returns_*.csv"), recursive=True)):
        name = os.path.basename(path)
        if name == "returns_.csv":
            continue
        out.append((name[len("returns_"):-len(".csv")], path))
    return out


def _read_one(path):
    """读一份 returns csv。列名容忍：strategy|strat|strategy_returns，spy|spy_ret|spy_returns。
    返回 DataFrame[date, strategy, spy]（date 为 datetime，去重、升序）。"""
    df = pd.read_csv(path)
    cols = {c.lower(): c for c in df.columns}
    if "date" not in cols:
        raise ValueError("%s 缺 date 列（现有列：%s）" % (path, list(df.columns)))
    strat_col = next((cols[c] for c in ("strategy", "strat", "strategy_returns") if c in cols), None)
    spy_col = next((cols[c] for c in ("spy", "spy_ret", "spy_returns") if c in cols), None)
    if strat_col is None or spy_col is None:
        raise ValueError("%s 缺策略/SPY 收益列（现有列：%s）" % (path, list(df.columns)))
    out = pd.DataFrame({"date": pd.to_datetime(df[cols["date"]]),
                        "strategy": pd.to_numeric(df[strat_col], errors="coerce"),
                        "spy": pd.to_numeric(df[spy_col], errors="coerce")})
    out = out.dropna(subset=["date"]).drop_duplicates("date").sort_values("date")
    return out


def build_matrix(root=DEFAULT_ROOT, min_obs=0):
    """返回 (dates: DatetimeIndex, ids: list[str], matrix: (T, N) np.array)。
    ids 是 returns 文件的 <id>；matrix 列与 ids 一一对应；缺失为 NaN。
    min_obs>0 时丢掉观测数不足的试验列。"""
    files = find_returns_files(root)
    if not files:
        raise RuntimeError("在 %s 下没找到 returns_*.csv（矩阵只能从新门起攒）" % root)
    frames = {}
    for tid, path in files:
        try:
            frames[tid] = _read_one(path)
        except Exception as e:
            print("跳过 %s：%r" % (path, e), file=sys.stderr)
    if not frames:
        raise RuntimeError("所有 returns 文件都读失败")
    series = {}
    for tid, df in frames.items():
        series[tid] = df.set_index("date")["strategy"]
    merged = pd.concat(series, axis=1, join="outer").sort_index()
    if min_obs:
        keep = [c for c in merged.columns if int(merged[c].notna().sum()) >= min_obs]
        merged = merged[keep]
    return merged.index, list(merged.columns), merged.to_numpy(float)


def main(argv=None):
    ap = argparse.ArgumentParser(description="拼试验收益矩阵（T×N）")
    ap.add_argument("--root", default=DEFAULT_ROOT, help="backtests 根目录")
    ap.add_argument("--out", default=os.path.join(HERE, "trial_matrix.csv"),
                    help="输出 CSV 路径")
    ap.add_argument("--min-obs", type=int, default=0, help="丢掉观测数不足的试验列")
    ap.add_argument("--npy", action="store_true", help="同时写 .npy 矩阵")
    args = ap.parse_args(argv)
    dates, ids, mat = build_matrix(args.root, args.min_obs)
    out = pd.DataFrame(mat, index=dates, columns=ids)
    out.index.name = "date"
    out.to_csv(args.out)
    if args.npy:
        np.save(os.path.splitext(args.out)[0] + ".npy", mat)
    print("试验 %d 个，日期 %s -> %s，共 %d 行" % (len(ids), dates[0].date(), dates[-1].date(), len(dates)))
    print("列：%s" % ", ".join(ids))
    print("写出 %s（缺失 %.1f%%）" % (args.out, 100 * float(np.isnan(mat).mean())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
