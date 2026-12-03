# CBOE PCR 取数桥恢复（2026-12-03 轮）

## 结论

**桥恢复了，但换了一条路：不再是 JSON 端点，而是逐日抓新站 daily 页 HTML、解析内嵌 JSON。**
无登录、无付费、无 key；每天 1 次请求，与用户定的"摊平"节奏兼容。

## 新取数方法（已验证）

- URL：`https://www.cboe.com/markets/us/options/market-statistics/daily?dt=YYYY-MM-DD`
- curl（普通 UA 即可，200，约 456KB）→ HTML 内嵌 JSON 含当日全部 PCR 与成交量。
- 解析：正则 `PUT/CALL RATIO","value":"([\d.]+)"` 取 Total PCR；同理取 INDEX / ETP / EQUITY / VIX / SPX；
  成交量：`SUM OF ALL PRODUCTS":["VOLUME","call":N,"put":N,"total":N`。
- 旧路已死：`cdn.cboe.com/api/global/us/options/market_statistics/daily.json` 与
  `cdn-api.cboe.com` 同路径均 S3 AccessDenied；CDN API 域名另有 Cloudflare 硬墙
  （浏览器任务实测：reload/换路由/带 referer/等 30 秒均过不去，无可解的 challenge）。
- 新站 overview 页（`/markets/us/options/market-statistics`）忽略 `?dt=`，恒显最新交易日；
  只有 daily 页认 `?dt=`。daily 页无下载链接、无日期区间参数（一天一请求）。
- 另：legacy 市场份额 app（`/us/options/market_statistics/market/`）仍在，其两个 CSV
  下载（当日 / 近 30 交易日）只有分交易所成交量/名义金额，**没有 put/call 拆分**，
  不能用来续 PCR 序列。本轮已存档：`probes/cboe_market_volume_2026-12-02.csv`、
  `probes/cboe_mkt_share_2026-10-20_2026-12-01.csv`。

## 本轮验证（双路对上）

| 日 | Total PCR | Index | Equity | Call | Put | Total vol |
|---|---|---|---|---|---|---|
| 2026-12-01 | 0.88 | 1.10 | 0.56 | 7,342,947 | 6,450,390 | 13,793,337 |
| 2026-12-02 | 0.81 | 1.00 | 0.55 | 7,736,318 | 6,295,465 | 14,031,783 |

浏览器任务独立读页所得数字与本轮 curl 解析**逐数一致**（Total/Index/Equity/VIX/SPX
及成交量全对上）。原始 HTML 存档：`probes/cboe_daily_2026-12-01.html`、
`probes/cboe_daily_2026-12-02.html`。

注意：浏览器任务报告 Cboe 在 12-03 上午仍在修订 12-01/12-02 的 call/put 拆分与
OI（两次加载之间数字有变），上面是本轮抓取时点的值；若后续要用作回测输入，
以收盘后 settled 值为准再核一次。

## 序列续接

- `probes/pcr_stitched_2006_2026-12-02.csv`：在 12-01 版 stitch（5,050 行，止于 2026-11-30）
  后追加两行 → 5,052 行，止于 2026-12-02，无重复日期。
- r23 影响：**无**。两日 Total PCR 均 < 1.0，不触发"恐慌买入"信号；
  r23/r37 的已发布结论不受影响，只是序列不再断在 11-30。
- 下轮起：每天 1 次 curl 抓当日 daily 页追加即可；若某日抓不到，先记缺失、
  不硬补。批量回补历史（>30 天）需逐日请求，别连发。
