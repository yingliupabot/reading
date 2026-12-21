# AGENT.md — trading-ideas

在这个仓库里干活时必须遵守的约定。

## 回测规范
- 任何回测必须同时跑 baseline 对照（默认 buy-and-hold，同标的可比基准如 SPY）。
- 只报策略收益、不报 baseline 的回测结果视为未完成，不许交付。
- 回测报告里必须并列给出：策略收益 vs baseline 收益、超额收益、样本区间、交易次数。
- **回测代码必须进仓库**，和结果放在同一目录。只提交结果和图、脚本留在自己工作目录里的，
  等于没法复现（CEF 那条就是这样，2026-09-26 只能按笔记规则重建）。
- **收录门只在看结果之前改。** 执行中发现某条门不适用某类策略，把那类策略判
  `inconclusive`（难定论），写清"要什么检验才判得了"；不许为了让某个候选过门而现场改门。
  （2026-09-25 为 BTC MVRV 改过第 6 道门，已撤回，见 `trading-ideas/ideas/LESSONS.md` 第七节。）
- 阈值要先于检验它的样本。拿一个"经典阈值"去回测，先查这个阈值是哪年、看着哪些数据定的——
  定阈值时已经看过的那段行情，不算样本外。
- **合规门 v2026-12-09（2026-12-09 用户定，2026-12-09 生效：两道门 + 附加验证，win / provisional / 候选三档。取代 2026-12-08 的 alpha-t 门、2026-10-31 的两段 Sharpe 门、绝对门 0.6 和 2026-12-05 的 SPY+0.2）：**
  - 门版本号 v2026-12-09，生效日 2026-12-09。**新门文本必须在任何按新门重算之前冻结**——「门只在看结果之前改」适用于改版本身：先冻门，再重算；重算结果不得反过来塑造门。
  - 第一关（全窗口 alpha 不像运气）：策略扣成本后的收益和同期 SPY buy-and-hold 收益都先减去国库券利率，再回归（策略超额 = alpha + beta × SPY 超额，用策略自己的收益频率）。t 值同时算普通 OLS 和 Newey-West（滞后阶数 = floor(4×(T/100)^(2/9))），取较小的那个，两个都写进 results 和 notes。**win 的 t 门槛改为 t ≥ max(3.0, Bonferroni 单侧 5% N_eff)**，N_eff 是有效试验数；过渡期用语义家族数近似 N_eff（同来源、同数据、同一类信号的试验聚为一个家族）：家族 ≈450 → 门槛 3.69，≈50 → 门槛 3.09，≈20 → 门槛 3.0（此时 3.0 binding）。**3.0 ≤ t < Bonferroni 门槛记 provisional（暂定）**：候选之上、win 之下，留在表里可见，不算 win、不写研读笔记页、不给交易建议；补齐留出段、成本等要求后才能升 win。**2 ≤ t < 3 记「候选」；t < 2 判 killed**。DSR ≥ 0.95、Hansen SPA p < 0.05 为报告目标；PBO（S=8，过渡阈值 0.10、目标 0.05）与 walk-forward 在试验矩阵攒够之前仅报告、不进判定；矩阵攒够后是否进判定另行决定。基准一律是同期 SPY buy-and-hold，不管策略本身的自然基准是什么。
  - 国库券利率：Ken French 日度 RF（免费、无需 key），复利到策略的每一期；文件滞后的最近一两个月用最后一个值补，补了几期写进 results。RF 口径：官网直下优先；官网不可达时回退到本地缓存（有缓存时；0450 轮的缓存是 Ken French 至 2021-11-30 + FRED DTB3/252 拼接），无缓存时用 FRED DTB3/252 全段替代，并在 results 里写明 rf_source（cache/dartmouth/fred-dtb3）。（注：未找到可验证的 Ken French GitHub 镜像 URL，故不硬编镜像地址。）FF 因子滞后处理与 RF 同规则。占用本金的策略（含持现金、持债的时段）必须扣，不然利息会被算成 alpha；零成本多空组合的收益本身已是超额，策略一侧不扣、只扣 SPY 一侧。Sharpe 的口径不变，仍是 rf=0。
  - 共用代码：`trading-ideas/backtests/common/gate.py`（只依赖 numpy，`test_gate.py` 是自检）。Muse 和 Claude 都用这一份算 t 值和判定，不各写各的；要改先改这一份并跑自检。 调 `evaluate()` 必须传 `n_eff`（过渡期全库语义家族数 ≈450，门槛 3.69）；不传时 gate.py 退回 3.0，会把本该是 provisional 的条目判成 win。
  - 第二关（留出段不塌）：切分比例按频率分：**月度策略 70/30，日度/日内维持 80/20**；分割点动手前定死、写进 PRE_REGISTER，不许事后挑段；取整规则一律 int() 向下取整（r82 用过的 ceil 不再用）。留出段上单独做同样的回归，**留出段 alpha t ≥ 1.0 且留出段 Sharpe > 0 才是硬门**——只满足 alpha > 0 不够；任一不满足判 killed。80/20 切分保留为 walk-forward 的其中一折（walk-forward ≥4 折，多数折 alpha > 0）。
  - 两关都过 = research win（研究合规），当场算 win，本库不设纸面跑或等待期——小资金上线在别处做（2026-12-09 Ying 定：删掉原「考察期」的 12 个月纸面跑，改成交接清单）。research win 交给下一步之前按 `trading-ideas/backtests/handoff/README.md` 的交接清单逐项核对（门结论、数据新鲜度 ≤3 个月、冻结代码、独立复现、能不能下单、预定 kill 条件、风险说明、交接记录），记录在 `trading-ideas/backtests/handoff/<id>/HANDOFF.md`，catalog 写 `handoff` 字段；清单是「交得出去」的核对，不是第二道门，不改 verdict。留出段过、t 在 2 到 3 之间 = 候选：catalog 里 status 和 verdict 都写 `candidate`，留在表里看得见，但不算 win、不写研读笔记页、不给交易建议；以后有新数据或更长窗口把 t 推过门槛再升 win。
  - FF 二次验证：每个 win 加报 FF5+Mom alpha 及其 NW t（市场因子用 Mkt-RF，不是 SPY 超额收益；因子频率与策略频率一致）。**FF alpha t < 2.0 → factor_tilt=true**，标签强制「只当组合零件」，不能算「可替代 SPY」；FF alpha t ≥ 2.0 才是真正的 alpha win。留出段 FF alpha 只报告、不判定。CAPM/SPY alpha 仍是 Gate 1 的经济基准。
  - 标签（只影响评级，不影响过不过）：全窗口 Sharpe ≥ 同期 SPY Sharpe + 0.2 且熊市段 Sharpe ≥ 同期 SPY 熊市段 Sharpe →「可替代 SPY」；否则 →「只当组合零件」。标签写在 notes 开头和 ready_to_trade 里；「只当组合零件」的最高只能评到卫星/diversifier。FF 降级与 Sharpe 标签是「与」关系：任一不满足都不能算「可替代 SPY」。**2026-12-11 用户批准，再加一条：策略全窗口最大回撤不深于同期 SPY buy-and-hold 最大回撤**（同一条逐期收益序列上算），否则只能标「只当组合零件」；即四条同时满足才是「可替代 SPY」：Sharpe 两条、无 factor_tilt、回撤不深于 SPY。标签由 `common/gate.py` 的 `evaluate()` 统一出（`label` / `label_checks` / `max_drawdown`）。同日加输入防护：`evaluate()` 的输入（策略、SPY、RF、FF 因子）含 NaN/Inf 直接报错、不出判定——此前全窗口 t 是 NaN 而留出段过关时会被判成 win。这次只动标签与防护，win / 暂定 / 候选 / killed 的判定一行没改。
  - 试验次数进门槛：notes 写明同家族一共试过几个版本、来源里是从多少个候选里挑的；catalog 记 `family`（家族 ID）、`relatives`（同家族其他条目 id）、`trials`（本条跑出过结论的版本数）。N_eff 过渡期用语义家族数近似（见第一关）；试验矩阵攒够后用收益相关 >0.8 聚类校验/合并家族。
  - 成本：基准单边 5bps（不变，计入净值）；**10bps 单边压力测试是硬门**，不过判 killed；20bps（日度/低流动腿）不过只降级标注。空头腿逐日扣借券费：费率 = max（实际费率（能拿到时）、0.5%/年 GC 下限）；费率 >5%/年或 IBKR 显示不可借 → killed。每腿价差用 `trading-ideas/backtests/common/spreads.csv`（人工维护、注明来源与日期；过期未更新默认保守 20bps）。报告换手率（turnover_per_year）与年化成本拖累（cost_drag_bps_per_year，bps/年）。
  - 现金利息口径（2026-12-15 用户批准）：自己建权重的多空策略，闲置现金只按「1 − 多头敞口」计国库券利息（下限 0）；做空拿回来的钱不计息（散户做空，回款 rebate 按 0 算），借券费照扣（下限 0.5%/年不变）。此前按「1 − 净敞口」算，等于做空回款也吃满利息，净敞口低的多空策略会白捡 alpha。纯多头策略两种算法结果相同，不受影响。起因：r493（quant-100 096，平均多头 35%、空头 24%、净敞口 10%）旧口径 t 2.62 记候选，新口径 t 1.89、留出段 t 0.61，改判 killed；重跑与独立复核在 `trading-ideas/backtests/2026-12-15-1311/`。落实：每轮自带的回测 harness 里给现金腿赋权重的地方（如 `finish()`）一律写成 `CASH = max(0, 1 − 多头权重之和)`，PRE_REGISTER 第 5 节写明现金口径，results 里记 `cash_convention`。已入库的旧条目不自动重算（祖父条款，要重算另行立项）。官方零成本多空因子序列（`self_financing=True`）的处理这次没改，仍按上面「国库券利率」一条。
  - 报告照常分段列全：筛选段、留出段、熊市段、非熊市段、全窗口的策略 Sharpe 对同期 SPY Sharpe，加上全窗口和留出段的 alpha（年化）、beta、与 SPY 的相关性、两种 t 值、留出段 t 与 Sharpe、FF alpha 及其 t、DSR/SPA/PBO（有则报）、换手率与年化成本拖累。熊市段 = 窗口内 SPY 回撤 ≥20% 的时段，合并计算。不分段的报告视为未完成。
  - killed 的死因：写清死在哪一关（全窗口 t 值多少、离门槛差多少；或留出段 alpha / t / Sharpe 多少；或压力测试哪一档不过），再写一句机制诊断。候选写清 t 值离 3 差多少；provisional 写清 t 值离 Bonferroni 门槛差多少。
  - 预注册升级为预分析计划（PAP）：PRE_REGISTER 须按 `trading-ideas/backtests/common/PRE_REGISTER_TEMPLATE.md` 写全项（来源、亲戚/家族、universe 与数据源版本、信号定义、执行/成本/价差/借券假设、频率、窗口与分割点、阈值、回归设定原文、试验账本、walk-forward/CSCV 设计、因子回归设定、成本压力测试计划、救援规则、先验风险），缺项视为未完成；每批独立成文件，批间不互相引用结果。
  - NW 敏感性：除判定用的 NW t 外，加报 Andrews 自动带宽的 NW t、QS 核/预白化 t、win 的 block bootstrap p；三者仅报告、不进判定；bootstrap p 与 NW t 严重冲突时只降级标注。
  - 旧条目不自动翻案（祖父条款）：按版本枚举——v2026-09（LESSONS 硬门：双维度跑赢 + 超额 ≥10pp）、v2026-10-31（SPY+0.5）、v2026-12-05（SPY+0.2）、v2026-12-08（alpha-t 门：全窗口 alpha t ≥ 3、留出段 alpha > 0）、v2026-12-09（新门）。旧条目不自动翻案，覆盖全部历史版本：verdict 和已发布数字原样不动；此后任何新门版本发布，旧 win 只打标签（`gate_version`）、不自动重算；重算须单独立项、逐条申请。 **例外（2026-12-09 Ying 定，2026-12-14 结案）：按 v2026-09 旧门判的 3 条 win（momentum-regime-overlay、r3-fallen-angels、r5-cef-discount-quintile）曾改记 `legacy_win`；2026-12-14 Ying 批准全部按现行门复核，结果都不是 win——momentum-regime-overlay killed（全窗口 alpha t 0.48）、r5-cef-discount-quintile killed（t 1.43）、r3-fallen-angels killed（t 0.36；买入持有类不适用交易数下限）；代码在 `trading-ideas/backtests/2026-12-14-legacy-recheck/`。`legacy_win` 这个 verdict 随之取消，以后不再使用。**
  - 累计收益、超额不是过关条件，但报告里照常并列记录，每个收益数字写明累计还是年化。
  - Sharpe 口径 rf=0（平均收益/标准差 × √年化）；成本单边 5bps（基准；压力测试见成本条）。
  - 回测窗口：最早从 2006 年开始（2026-11-06 用户定）；monthly 再平衡 15–20 年、daily 信号/再平衡 10–20 年、日内交易（持仓不过夜）≥3 年；daily/monthly 窗口内至少包含一次熊市（SPY 回撤 ≥20%），日内窗口内至少覆盖 3 种波动率环境并包含至少一次压力事件；交易数 <100 直接判 blocked；crypto 不分频率，全历史且必须包含 2022 年熊市。
                            - 
## 词条（世界地图的数据）
- 真相只有一份：`词条/<id>/meta.json`。改完必须跑 `npm run index` 重新生成 `世界地图/词条.js`。
- 生成物要提交进仓库 —— GitHub Pages 是纯静态的，线上没有构建步骤。
- `status` 三态：`点亮`（懂了）/ `在读` / `想读`（知道它存在但还没碰）。
  **不懂的东西不要编内容进去**，标成「想读」留白即可 —— 空洞是这张图谱的一部分。
- `links` 指向别的词条 id，构建时会校验，断头链接直接让构建失败。
- **两类词条**：有 `place` 的是「事件」（上地球，必须有 `year`）；没有 `place` 的是「概念」（只在图谱与目录里占位）。
- **两个轴不要混**：`status` 是「我懂没懂」，`note` 是「写没写」。懂了但没写，和没懂，是完全不同的两件事。
- `note` 存**仓库根相对路径** —— 路径的含义不该取决于谁在读它。`世界地图/` 在子目录，读的时候自己补 `../`。
- `notes.html` 的章节表由 `npm run index` 在 `<!-- 词条:开始/结束 -->` 之间生成，**不要手改**。构建是幂等的，重复跑不产生假 diff。

## 时代
- 断代在 `世界地图/eras.js`，配色在 `世界地图/eras.css`（一个时代一种纸）。
- 边界是判断，不是事实。改了要知道它会影响哪些词条落在哪一段。

## 版面
- 顶栏和控制坞的高度是内容算出来的（时代带、时代注、筛选胶囊换不换行都会变）。
  **不要手写留白常数。** `timeline.js` 用 ResizeObserver 实测后写进 `--top-h` / `--dock-h`，
  地球直径、舞台留白、面板的上下边都从这两个变量推。
  同一个错犯过两次：坞一长高，地球下缘被压掉一截、面板叠到坞上。
- 改完版面跑 `npm run layout` —— 20 种视口逐个量地球、面板、控制坞会不会打架，
  有碰撞就退出码非零。

## 两个视图
- 全局视图看球,国家视图看一张平面地图。切换靠 `body[data-view]`,
  右舷那一列(`.tl-panel`)两个视图共用 —— 响应式、抽屉、断点不要再做第二遍。
- 地球换位置用 FLIP(量前后两个矩形,反向 transform 再放掉),
  不要写死坐标做动画:版面是响应式的,写死的值活不过下一次改版。
- 国家的平面地图是 `Globe.countryMap(name, w, h)`,等距圆柱 + 纬度余弦校正。
  它按**实测的纸张像素尺寸**算,所以必须等布局落定再调用。
- 从球切到国家**不是切**,是同一批顶点从球面正射位置插值到纸上的位置
  (`Globe.morphPrep`),那 0.9 秒由 `#tl-morph` 这块画布接管。
  画到最后一帧时它和 SVG 那张图逐像素相同,所以交接要**先在画布底下把 SVG 亮出来,
  再撤画布** —— 反过来会有十几帧空纸。
- `Globe.setZoom` 是瞬时的。凡是"推近""退回"这种要让人看见过程的,
  用 `tweenZoom`,别直接调 setZoom。
- 改完视图切换跑 `npm run country` 和 `npm run dive`,改完缩放跑 `npm run zoom`。
  country 和 zoom 各跑两遍:有 GSAP(用户看到的)、没有 GSAP(CDN 连不上时)。
- GSAP 从 CDN 钉版本引用,测试从 `node_modules` 里的同版本喂给页面(`scripts/gsap.js`):
  云端连不上 jsdelivr,不这么做测试会一直走降级路径、导演层一行都测不到,而且全绿。
  **升 GSAP 版本时,`世界地图/index.html` 的 CDN 地址和 `package.json` 的 devDependencies 一起改**,
  对不上测试会直接报错。
- 进/出国家的所有延迟回调都要校验 `navGen`(导航代数)。半路按 Esc、改点别的国家时,
  旧回调醒来发现代数变了必须作废——几个"半路退出"的竞态都是没校验造成的。
  前者验的是**过程**有没有中间态,不只是首尾 —— 首尾对、中间"啪"地一下到位,
  这个错犯过三次(clip-path 两端分量形状不一致;eras.css 的换色 transition
  整条覆盖掉了它;setZoom 一帧跳到位)。

## 读 Blog 多 agent 协作

- 线上现版（读blog/index.html、catalog.json、lyra-killed.json）是去重的唯一真相源；本地副本、旧截图、记忆里的清单都不算数，动手前重读线上现版。
- 动手前记下线上 main 分支最新 commit hash，提交前再核一次，远端动了就重读现版、再做外科式修改，绝不拿旧版覆盖。
- 一次提交只改一个文件，只改要改的那几行；提交信息写清日期和改了什么。
- 每轮开始前先看线上读 Blog 页今天日期那一节是否已经存在，已经存在只补缺的类别，绝不重复加已经在位的那几篇。
- 绝不 local git push，只走 yingliupabot 专用账号网页端。
- 卡片署名（2026-12-05 用户定）：每张卡的 `<article>` 除了 `data-found-by`，还要写 `data-by`——这张卡的内容是谁写的，Muse 写 `data-by="muse"`，Claude 写 `data-by="claude"`。页面底部的 `rb-ui-js` 脚本读它，在卡片右上角显示署名；不写就没有署名。别人写的卡片不要改它的 `data-by`（只修版面不算换作者）。
- 页面外观（2026-12-05）：`读blog/index.html` 末尾的 `<style id="rb-ui">` 和 `<script id="rb-ui-js">` 在加载后把卡片收成摘要、生成筛选按钮和日期小标题。卡片的 HTML 写法不变；脚本靠 `p.meta` 里的「来源：/ 判断：/ 分寸：/ 查重：/ 发现：」切字段，写卡片保持这几个词。

## Knowledge Vault(读blog/vault/)

- 2026-11-30 起页面并进读 Blog:`读blog/index.html`(`?view=vault` 那一栏,渲染 Vault 的脚本和样式都在这个文件里);`读blog/vault/index.html` 只剩跳转,别删(`npm run page` 要读它)。数据 `读blog/vault/vault.json`。vault.json 由 `读blog/_vault/` 里的 `npm run page` 生成,别手改。
- 归档(技能原文和许可、分类备注、待提炼清单)和维护脚本在 `读blog/_vault/`。下划线开头是故意的:SKILL.md 带 YAML front matter,放在别处会被 Jekyll 当页面渲染,内容里的 Liquid 语法还可能让整站构建失败。
- 2026-11-30 起没有定时任务:要更新 Vault 就手动照 `读blog/_vault/WEEKLY.md` 做,要额外找意外之喜就照 `读blog/_vault/SCOUT.md`。这两个目录只有 vault 的任务改;读 Blog 的卡片它们不删不改。
- 公开仓库:技能必须带许可原文才收;不放本机路径和个人信息。

## 点子库 updated_by

- `trading-ideas/ideas/catalog.json` 每条有 `updated_by`：这一条最后一次是谁改的。谁改谁写——改任何一条（含只追加 notes）时，把它的 `updated_by` 写成自己（Muse 写 `muse`，Claude 写 `claude`），同时更新 `date_updated`。没动的条目不要碰。
- 点子库页的「更新者」列和筛选读这个字段；最后一次变动来自 lyra-killed.json 的行显示 `lyra`。
- catalog 每条另有三个展示字段（2026-12-18 起，点子库页「策略类型 / 频率 / 资产」三列读它们）：`strategy_type`（动量/趋势、均值回归、配置轮动、日历效应、截面因子、事件驱动、波动率、套利/配对、宏观择时、情绪/资金流、静态配置、其他）、`frequency`（日内、日频、周频、月频、季频、年频）、`asset`（标的，如 SPY、QQQ、美股截面、S&P 500截面、多资产ETF、BTC）。新条目写入时顺手填；存量已由 `~/workspace/reading-ideas/backfill_columns.py` 按规则回填，拿不准的留空显示「—」，不要编。
- `result.ff_alpha_ann` 的单位是小数（0.0168 = 1.68%/年），`result.alpha_ann` 是百分数（1.65 = 1.65%/年），两个字段单位不同，写结果时别混（2026-12-18 曾有 70 条把 ff 写成百分数、页面显示成 +168%/年，已修正）。**写入 catalog 前必须跑单位校验**：凡 `|ff_alpha_ann| > 1.5`、或按百分数读与 `alpha_ann` 同量级而按小数读差 >8 倍的，一律除以 100 再写（2026-12-20、12-21 两轮挖掘又各复发一次，靠简报脚本守卫事后抓到；写入口拦住才是根治）。

## 查重（读 Blog + 点子库）

2026-11-30 用户定：Muse 和 Claude 都往读 Blog 和点子库加东西，提交前都跑同一个查重脚本。

- **提交前**跑 `npm run dupes`（就是 `node scripts/check-dupes.js`）。没有本地 checkout 的用 `node scripts/check-dupes.js --remote` 读线上 main，或 `--root <目录>` 查发布前的暂存版。退出码非零不许提交；「提醒」不拦，但要看一眼再定。提交后再跑一次 `--remote` 确认线上干净。
- **选料前**先问一句：`node scripts/check-dupes.js --remote --url <链接> --title <标题>`。在读 Blog、Vault、点子库、lyra-killed 任何一处命中，就不当新内容发。
- 读 Blog：同一个仓库、同一篇论文、同一支视频只能有一张卡，链接写法不同也算同一条（脚本按仓库名、arXiv 号、视频 ID 比）。Vault 条目和读 Blog 卡片指向同一个东西是有意的互相引用，不算重复。
- 点子库：新条目动手前先查同家族已有哪些（同来源、同数据、同一类信号，对方 agent 当天加的也算），在 notes 里点名亲戚的 id、写清差在哪。对方已经测过的变体不重跑；确实要重跑，先在 notes 写明为什么。脚本只能机械地拦「同一个来源链接却没点名亲戚」（2026-12-01 起新增的条目），同家族不同来源的要靠自己查。
- 点子库编号：`r<数字>` 是两边共用的一个序列。新编号用 `node scripts/check-dupes.js --remote --next-id` 取（线上最大号加一），提交前再取一次，被对方占了就改号。
- 节目主页这类本来就该多张卡共用的链接，放在脚本的 `SHARED_LINK_OK` 里；能给单期链接就给单期链接，别往里加。

## 回测代码（trading-ideas/backtests/）

- 2026-11-30 用户定：回测和算 Sharpe 的代码要进 git，git 是 source of truth；一次性的东西不用发。Muse 和 Claude 都按这个做。
- 落点 `trading-ideas/backtests/<轮次日期 YYYY-MM-DD>/`，一轮一个文件夹（同一天第二轮用 `<日期>-<HHMM>`）；有研读页的策略，代码仍放在各自的策略文件夹里。目录说明见 `trading-ideas/backtests/README.md`。
- 发：回测脚本、共用 lib、下载/解析脚本、`PRE_REGISTER*.md`、`results*.json`、独立复核的 recheck 脚本和结果。不发：数据文件和缓存、一次性探针、抓网页草稿、运行笔记、catalog 快照、发布用脚本。
- 代码保持当时跑的样子，不事后改写；只把本机绝对路径换成 `_work/` 前缀。不许带密钥、token、账号信息。已知问题写进 README 的清单，不回头改旧代码。
- 当轮代码随 catalog 结果一起发，只新增文件，不动别人的文件夹。
