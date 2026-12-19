# PRE_REGISTER batch1（2026-12-19 冻结，动手回测之前）

gate v2026-12-09，evaluate(n_eff=450)，win t≥3.69，暂定 3.0≤t<3.69，候选 2≤t<3，t<2 killed；
留出段 alpha>0、t≥1.0、Sharpe>0；5bps 基准、10bps 硬门、20bps 降级标注；月频 70/30 int() 向下取整；
基准同期 SPY；Sharpe rf=0；现金腿 CASH=max(0,1-多头权重和)，做空回款 rebate=0，借券费下限 0.5%/年；
FF5+Mom 二次验证；交易数（腿次）<100 判 blocked 探索性。窗口最早 2006，月频≥15 年含熊市。

## r424 Momentum Based Balancing（Virag 2014 原版，非转述 top-4）
- 来源：NAAIM Wagner Award 2014 原论文 https://www.naaim.org/wp-content/uploads/2014/04/00H_Mark_Virag_Momentum-Based-Balancing.pdf
  catalog 旧标题「top-4」来自 PortfolioWiser 转述，与原版不符，本轮按原版测并在 notes 更正。
- Universe（原版 9 只）：SPY EFA IEF TIP EEM IWM XLB IYR TLT，另现金（CASH 吃 RF）。
- 信号：月末各资产过去 1 个月总收益（复权价月收益）。三个原版模型全部预注册、全部报告（trials=3）：
  - r424 主版 = Model #4「drop two weakest」：收益减第二弱者收益（含现金 0% 在内排序，10 个标的），
    负值截 0，pro-rata 归一化。作者称此版换手「subjectively right」，为其选定版。
  - r424b = Model #2「winners only」：只给正收益资产 pro-rata（不含现金）；全负月份沿用上月权重（原文规则）。
  - r424c = Model #3「drop one loser」：收益减最弱者收益（含现金），截 0 后 pro-rata。
- 执行：月末收盘决策，次月持有（日收益聚合到月）。Yahoo 复权价，2006-01 起（信号需 1 月，首月收益 2006-02 前后）。
- 亲戚：r358-mama-bear、r359-papa-bear、r7-gtaa-absolute-momentum（同为多资产动量轮动，差在 pro-rata 连续配权+1 月回望）。
- 先验风险：1 月回望换手高、成本拖累；2014 年发表，2006-2014 段样本内。

## r635 SetupAlpha SPY/GLD/TLT 三周期动量轮动 + SHY 盾
- 来源：https://setupalpha.com/blogs/learn/realtest-gold-spy-rotation-tlt-jnk-leveraged-etf-tqqq-code （RealTest 代码公开在页面）
- 规则：每月末 momBlend=(ROC63+ROC126+ROC252)/3（复权价）；SPY/GLD/TLT 中最高者若 momBlend>0 全仓，
  否则全仓 SHY。月末决策次月持有（原文 newMonth 首日 Select，近似为月末决策，差异在 notes 披露）。
- Universe：SPY GLD TLT SHY；GLD 2004、SHY 2002 上市，窗口 2006-01 起，信号需 252 日，首个持有月约 2007-01。
  月频窗口约 20 年。腿次预计 >100（每月最多 2 腿）。
- 亲戚：r364-defense-first、r18-daa、r350-composite-dual-momentum（差在 3 资产 top-1 + 三周期均值动量）。
- 先验风险：top-1 集中、2026-11 发表整窗样本内、来源自报 2010-2024 终值 $231k 远逊 QQQ MA200。

## 救援规则
每条 killed 后按死因抢救至多 1 次（新 id 后缀 b/c 续排，另写 PRE_REGISTER_rescue.md），
或写明放弃理由（无信号/幅度<成本/收敛已杀家族）。不调参救贴线。
