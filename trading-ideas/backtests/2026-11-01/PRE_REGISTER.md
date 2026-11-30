# 2026-11-01 filing-tone Dow-cohort 预注册（动手算结果前定死）

Universe：Dow 30 as of 2011-01-01（Wikipedia 历史变更表：2009-06-08 名单，至 2012-09-24 前无变动），
剔除 3 个公司行为映射复杂者（事前理由，与语气/收益无关）：KFT（2012 拆分为两家上市公司）、
DD（2017 合并 + 2019 三拆）、UTX（2020 合并为 RTX + 分拆）。剩余 27 个：
MMM AA AXP T BAC BA CAT CVX CSCO KO XOM GE HPQ HD IBM INTC JNJ JPM MCD MRK MSFT PFE PG TRV VZ WMT DIS
Baseline：等权同 27 家（另算 SPY buy-hold 供硬门）。
信号：每年 6 月 30 日前最近一份 10-K（只用 10-K，不用 10-Q——与 catalog 原 claim“每财报季”有偏差，
本轮是年度窄化版，通过也不算全 claim 合规，需全市场季度版确认才算 win）。
语气：LM 负面词占比 = 负面词数 / MD&A 总词数；MD&A 取最长 Item 7 段（>1000 字符，原型规则）。
组合：每年 7 月首个交易日调仓，等权做多负面最少五分位、做空负面最多五分位（27 家→每腿 5-6 家，
按排序切分：long = 占比最小 5 家，short = 占比最大 5 家，中间 17 家不持；用 5/5 对称腿避免腿大小不均）。
收益：日度 spread = long 腿均值收益 - short 腿均值收益；成本单边 5bps，调仓日按换手扣（见 backtest.py 公式）。
Sharpe：rf=0，日收益 x sqrt(252)。
窗口：2011-07-01→2026-10-30（约 15.3 年，满足 monthly/annual 下限 ≥15 年，含 2020/2022 熊市）。
分割：按交易日数前 80% 筛选段 / 后 20% 留出段（分割日由交易日历算出，不事后挑）。
熊市段：窗口内 SPY 从高点回撤 ≥20% 的交易日，合并计算。
过关：两段 Sharpe 均 ≥ max(0.6, 同期 SPY Sharpe+0.5)，且熊市段 Sharpe ≥ 同期 SPY 熊市段 Sharpe。
判决：过关 = 窄化版通过，status 仍 in_progress（需全市场季度版确认，不算 win）；不过关 = 窄化版失败，
本轮不直接杀全 claim（大盘股年度版≠全市场季度版），status 仍 in_progress，面板与数字记入 catalog notes，
下一轮决定扩 universe 还是杀。交易数 <100 则判 blocked（不硬判 fail）。

分割点（由价格交易日历算出，语气结果算出前锁定）：筛选段 2011-07-01→2023-10-03（3084 日），
留出段 2023-10-04→2026-10-30（772 日）。

CIK 修正（2026-11-01，动手算语气前）：XOM 在 company_tickers.json 中指向 CIK 2115436（ExxonMobil Holdings Corp，
无 10-K），改用申报主体 CIK 34088（EXXON MOBIL CORP，submissions 名验证）。AA（2017 起）与 DIS（2020 起）
为拆分/合并后新 CIK，前身 CIK 涉及实体混合（4281 现为 Howmet、1001039 现为 TWDC Enterprises 18 Corp），
不混用前身申报：AA 2011-2016、DIS 2011-2019 两档当年无语气、当年排除，不硬补。

修正（2026-11-01，批量抽取中、回测算出前）：CVX 16/16 份 10-K 均 no_mda——Chevron 的 MD&A 以 FS 补充件形式
呈现，正文不用标准 Item 7 标题（标题只出现在目录/索引，正文以 Key Financial Results 等小节起），
用通用抽取器会把财务报表正文也卷入、系统性稀释负面占比，故 CVX 全程排除（非按结果挑 ticker：CVX 无任何语气值，
排除决定与回测结果无关）。其余 ticker 的个别年份 no_mda 按预注册当年排除；若某 ticker 多数年份结构性失败，
同样在回测前按此原则处理并记录。

抽取器 v2（2026-11-01，v1 批量中途叫停后、回测前）：v1 longest 规则在 HD 2025 挑错段
（Risk Factors 交叉引用段 41,645 字符 > 真 MD&A 31,306 字符，语气 0.21% 失真）；v2 改为标题感知
的章节结尾（7A 须接 QUANTITATIVE、8 须接 FINANCIAL 等）+ 按结尾类型优先（7A > 8 > 9/10）+
组内取最晚起点（子集安全：最差丢 MD&A 引言，不吞无关章节）。验证：MSFT 2024 仍精确复现
7280 词 / 65 负面 / 0.893%；HD 2025 改为真 MD&A 段（4275 词 / 15 负面 / 0.351%）。v1 面板作废，
以 v2 全量重跑为准。

抽取器 v3（2026-11-01，v2 面板质检后、回测前）：v2 组内最晚起点在 MCD/PG/KO 个别年份挑中了
MD&A 尾段交叉引用（仅 183-445 词、负面 0-1 个，语气纯属粒度噪声），而组内最长又会复活 HD 式
Part I 交叉引用超集。故 v3 加标题后 300 字符的引用从句过滤（in this report / of our Form 10-K /
Reference is made / should be read / in conjunction with / beginning on page / presented on page /
for a discussion of / for further information / See Item / refer to），过滤后按结尾类型优先
（7A > 8 > 9/10）组内取最长；且语气有效门：段词数 <1000 视为 short_mda（排除，不计语气）。
验证标准：MSFT 2024 仍精确复现；HD 2025 应回到真 MD&A 段（~5000 词级）；MCD/PG/KO 短段消失。

抽取器 v3 试验后否决（2026-11-01，回测前）：v3 引用从句过滤 + 组内最长在 HD 2025 挑中 Business 超集段
（22,538 词 / 594 负面 / 2.64%，含 Risk Factors 内容，比 v2 更差）；MCD/PG/KO 短段未解决。
结论：回退 v2（标题感知结尾 + 结尾类型优先 + 组内最晚起点，误差方向为子集安全）+ 1000 词有效门
（<1000 词的段不计语气，状态记 short_mda）。XOM/CVX 的 standalone 标题补救不做（第三种方法破
坏跨 ticker 可比性，且面板每年已有 13-21 个语气名）；能源代表不足记为局限。v2 面板已算出，无需重跑。
