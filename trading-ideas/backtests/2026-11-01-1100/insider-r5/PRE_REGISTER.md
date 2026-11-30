# r5-insider-buying-cluster — 预注册（2026-11-01，动手算结果前定死）

## 条目与 claim
- catalog 条目：r5-insider-buying-cluster。claim：14 天窗口内 ≥2 名独立内幕人公开市场买入的公司，买入后持有 60–120 日；累计收益和 Sharpe 跑赢等权小盘股。
- 已杀 r3-insider-cluster（30 天窗口 ≥3 人、持有 6 个月、SPY baseline）的死因（必须绕开）：
  集群机制被证伪——超额主要由同一 accession 联合申报驱动（占 10% cohorts，一次经济决策多人挂名），
  剔除后超额 +219pp → +21pp；近 10 年检验失败。
  本测试的绕开关键：独立性要求 ≥2 个不同 accession，联合申报（同一 accession 多人挂名）不算独立共识。

## 数据（复用 r3，不重新下载全部 Form 4）
- Form 4 买入：~/workspace/trading-ideas/sweeps/marathon/r3-insider-cluster/data/purchases.csv.gz
  （SEC Form 345 bulk，TRANS_CODE=P 且 A，披露日 FILING_DATE 为信号日；Form 4  only，排除 4/A 与 Form 5）。
- 价格：同目录 data/prices_adjclose.csv.gz（Adj Close；r3 的 yfinance 存量价格，含存活偏差 caveat，原样继承并在 RESULT.md 中声明）。
- SPY baseline：sweeps/marathon/putwrite/SPY_full.csv（Close；r3 同款）。

## 主规格（定死）
- 扫描日：每月末（与 r3 一致的可比口径），2006-01-31 → 2025-12-31。
- 窗口：扫描日前 14 个日历日（(scan-14d, scan]）内披露的 Form 4 公开市场买入。
- 独立性（主规格）：窗口内去重报告人 ≥2 **且** 去重 accession ≥2。
- 对照规格 naive：只要求去重报告人 ≥2，不要求不同 accession（看联合申报是否仍在驱动结果）。
- 入场：扫描日后次一交易日收盘买入；持有 84 个交易日（60–120 日中点）后收盘卖出；另做 60 / 120 交易日敏感性（主规格 only）。
- 组合：等权（重叠 cohort 各为独立仓位）；单边成本 5bps；现金收益 0；无价格 cohort 丢弃（计入可交易率）。
- 样本：尽可能拉长——全段 2006-02（首次入场）→ 约 2026-05（末次出场），≥10 年且含熊市（2008、2020、2022）。

## Baseline
- 判决用 baseline（新规硬门）：同期 SPY buy-and-hold（与策略同一窗口，5bps 建仓成本）。
- 原 claim baseline：等权小盘股 IWM buy-hold——本地无 IWM 价格文件；尝试单只 IWM 下载，拿到就并列报告，拿不到就明说缺 IWM 价格、判决只用 SPY 门。

## 合规门（新规，缺一不可）
- 有效门 = max(0.6, 同期 SPY Sharpe + 0.5)，Sharpe 口径 rf=0（平均日收益/标准差 × √252）。
- 分段（事前定死，不许事后挑段）：按策略净值序列的交易日数，前 80% = 筛选段，后 20% = 留出段。
  按 SPY 日历估算：全窗口约 2006-02-01 → 2026-05-05，约 5096 个交易日，80% 分割点约在 2022-04-08（筛选段末日）/
  2022-04-11（留出段首日）。代码按实际价格日历以 int(0.8×N) 机械切分并报告实际分割日；该日期是规则算出的，
  不是事后挑选（价格日历与 SPY 日历差 1–2 天属机械差异）。
- 必须同时满足才算合规：(a) 筛选段策略 Sharpe ≥ 筛选段有效门；(b) 留出段策略 Sharpe ≥ 留出段有效门；
  (c) 熊市段策略 Sharpe ≥ 同期 SPY 熊市段 Sharpe；(d) 全样本交易数 ≥100，否则 blocked。
- 熊市段定义：窗口内 SPY 相对其窗口内滚动最高价回撤 ≥20% 的交易日，全部合并计算（策略与 SPY 各取这些交易日的
  日收益算 Sharpe，rf=0）。
- 累计收益、超额照常记录，但不作为过关依据。全窗口数字照常报告，但不作为过关依据。
- 只报全样本、不分段的报告视为未完成。

## 判决规则
- 两段 + 熊市段全过 → 合规（仍需在 RESULT.md 中写明 r3 死因是否被绕开：主规格 vs naive 规格对比）。
- 任一段不过 → killed（写清哪一段、差多少）；数据/价格缺失无法测 → blocked（写清缺什么，不硬测）。
- 不发布、不改线上 catalog；产出只写本工作目录。
