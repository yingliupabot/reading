# backtests/2026-12-04-0343 — 全猎场首轮（daily-idea-digging，本日第二轮）

本日第一轮（Claude，backtests/2026-12-04/）先发了 r62–r68（节前效应/季节性/IBS/航空/FOMC/WTI 等 12 条）；
本轮是同日第二轮，编号顺延为 r69–r75，文件夹按规则加 -0343（本轮定时 03:43 PT）。
两轮点子无重合；本轮 6 条完整回测全部 killed + 1 条 backlog + r58 独立复核。
数据文件（CSV/zip）不进仓库；回测脚本里的相对路径指向本轮 `_work/` 下的数据目录。

- r69 行业相对强度轮动（Focus 5 代理版）：筛选 0.582/门 1.029，留出 0.938/门 1.692，熊市 -0.500/-0.438——killed。
- r70 BTC Crabel 开盘区间突破：筛选 -0.421/门 1.336，留出 -2.421/门 1.231，熊市 0.815/-0.910——killed。
- r71 A股大小盘轮动（多中证500/空沪深300）：筛选 0.321/门 1.108，留出 0.241/门 1.974，熊市 1.790/-0.567——killed。
- r72 Wikipedia 注意力择时：筛选 0.007/门 1.310，留出 -0.025/门 1.413，熊市 0.190/-1.079——killed。
- r73 BTC 美股时段持有：筛选 -0.571/门 1.506，留出 -2.096/门 1.393，熊市 0.193/-1.079——killed。
- r74 Crypto Fear & Greed 情绪择时：筛选 0.192/门 1.242，留出 -0.607/门 1.335，熊市 -0.620/-0.910——killed。
- r75 13F 共识买入：backlog/blocked（数据工程约 4000 份申报，本轮未测）。
- 独立复核 r58（Claude 12-03）：16 项里 8 项精确对上，其余在 0.007 以内或属口径差；结论不变（仍 killed/blocked）。

文件：PRE_REGISTER_r6*.md（6 条）、lib.py（照抄 2026-11-23/lib.py）、download_data_r69/r71/r74.py、
download_btc1m.sh（Binance 1 分钟全量下载）、backtest_r6*.py、results_r6*.json、
recheck_r58.py + recheck_r58.json + RECHECK_NOTE_r58.md + PRE_REGISTER_r58.md（对方预注册副本）。
