# 独立复核：r53-congress-committee-aligned-buys（2026-12-03 轮）

## 对象

- r53（Claude 2026-12-02，`trading-ideas/backtests/2026-12-02-2217/`）：
  委员会对口买入（议员买自己委员会管辖行业的股票，两院），
  `results_r53-congress-committee-aligned-buys.json`；
  同批对照 r53-control（非对口买入），`results_r53-control-nonaligned-buys.json`。
- PRE_REGISTER：同目录 `PRE_REGISTER.md`（r53 一节 + 22:44 UTC 追加的 r53/r54 结果后记）。

## 方法（独立重写，未 import 对方代码）

- 新脚本 `recheck_r53.py` + `recheck_build.py`，只按 PRE_REGISTER 从头实现：
  价格宽表（Johnbrick123/sp500-data `prices.parquet`，adj_close pivot）、
  委员会月末快照（unitedstates/congress-legislators git 历史，143 个月末、
  取 ≤ 月末+1 天的最新版本）、议员身份匹配、GICS 行业历史
  （datasets/s-and-p-500-companies `constituents.csv` 203 个版本，最新版为准）、
  S&P 500 时点成员（membership_intervals.parquet + renames.csv）、
  持仓簿（申报日后首个交易日进场、持 21 个交易日、等权、去重开仓）、
  成本单边 5bps、Sharpe rf=0 日收益 √252、80/20 分段、熊市段
  （SPY 收盘较 2006-01-03 起前高回撤 ≥20% 的交易日，合并计算）。
- 同源公开数据，不同代码。环境注：本机系统 pandas 较老（`date_range(freq="ME")`
  不认，改用等价的 `freq="M"`；仅此一处）；pyarrow 17.0.0 经
  `PYTHONPATH=~/.local/lib/python3.12/site-packages`（沿用 12-02 轮的办法）。

## 构建产物（与对方逐数对上）

- 委员会月末快照：183,499 行、142 个月、89 个 commit；议员 1,138 人；
  行业历史：203 个版本、835 个 ticker 有行业。
- meta 全对上：all_buys 25,915、in_window 24,099、in_window_sp500 14,625、
  dropped_no_sector 10、with_sector 14,615、filers 198、filers_matched 195、
  events_matched_pct 99.7、events_with_mapped_committee_pct 81.1、
  aligned_events 2,548、nonaligned_events 12,067、aligned_by_sector
  （Industrials 760、Health Care 435、Information Technology 418、
  Financials 357、Consumer Staples 160、Energy 127、Materials 125、
  Communication Services 86、Utilities 32、Real Estate 27、
  Consumer Discretionary 21）。

## 结果：78/78 对上（tol 1e-9；gross Sharpe/cum 按对方 3–4 位小数取整比对）

| 项 | 我方重算 | 对方原数 |
|---|---|---|
| r53 筛选段 Sharpe（门） | 0.496（门 1.332） | 0.4960732185793193（门 1.3322307964759066） |
| r53 留出段 Sharpe（门） | 0.969（门 1.312） | 0.9687505092560339（门 1.3116243156784393） |
| r53 熊市段 56 天 | −0.927 对 SPY −1.077（过） | −0.9270719514840772 对 −1.0770327196930691 |
| r53 全窗口 | 0.587 对 SPY 0.828，累计 +198.12% 对 +318.31%，最大回撤 −40.47% 对 −33.70% | 同左（小数点后 16 位内一致） |
| r53 对照（非对口）全窗口 Sharpe | 0.678 | 0.6782688741331858 |
| legs / n_native | 2,107 / 2,741 | 同左 |

唯一量级差异是浮点末位噪声（约 1e-16，如留出段 0.9687505092560338 对
0.9687505092560339），在 tol 内计为对上。**Verdict 不变：仍 killed**
（筛选段差 0.836、留出段差 0.343；对口组合还不如非对口对照 0.678，
委员会对口与否没有区分力，与 PRE_REGISTER 追加后记的判断一致）。
