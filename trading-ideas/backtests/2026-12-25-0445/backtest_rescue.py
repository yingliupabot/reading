"""抢救 r948：r944 与 r945 权重各一半。规则见 PRE_REGISTER_rescue.md。"""
import numpy as np, pandas as pd
import futures_lib as fl, backtest_batch2 as b
W = {}; keep = fl.grade
fl.grade = lambda name, F, w, *a, **k: W.update({name: w})        # 只取两条的权重，不重写它们的结果文件
b.carver = lambda: None; b.main(); fl.grade = keep
F = fl.load(b.AG); w = sum(0.5 * W[k].reindex(columns=b.AG).fillna(0.0) for k in ("r944-boons-prado-basis-momentum", "r945-commodity-skewness"))
fl.grade("r948-commodity-basis-momentum-plus-skewness", F, w, "2026-12-25", "月频", ours=True)
