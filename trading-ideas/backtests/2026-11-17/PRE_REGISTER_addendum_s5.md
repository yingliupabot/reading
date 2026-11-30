# PRE_REGISTER addendum §5 (2026-11-17 ~12:10 PST) — EDGAR 解析器 frame 缺陷修复
#
# 发现（O'Shaughnessy 可比宇宙诊断中发现，非复核抽中）：
# r17–r19 解析器（parse_edgar_r19.py）用 SEC companyfacts 的 `frame` 字段定年
# （flow 用 CY####，instant 用 CY####Q#I）。但非 12 月财年公司的 10-K facts
# 大量 frame 为 None（SEC 只给日历年区间定 frame），导致这些公司的近年财年值
# 系统性丢失。实测：NetIncomeLoss 覆盖（frame 口径）2020 年 382 只 → 2021 年
# 275 只、2022 年 259 只；而按 end-date 年份口径同一批文件为 430–464 只/年。
# MSFT 实证：FY2022/FY2023 的 NI 与 EBIT 的 10-K 条目 frame 全为 None，
# 只有 FY2025  filing 的 FY2023 比较数带 CY2023 frame。
# 影响：r17–r19 已发布 EDGAR 条目的可比宇宙被系统性缩小且偏向 12 月财年公司
# （Acquirer's/Neff 本轮数字亦受此影响；magic-formula/value-hml 等已发布数字
# 同样基于该解析器——是否重算等用户定，见 §0 待定项③，本轮不动已发布条目）。
#
# 修复（只改取数键，不改策略规则）：flow 与 instant 一律按 end-date 的日历年
# 定年（10-K、fp=FY 的条目；每年取 filed 最晚者，instant 再按 end 最晚 tie-break）；
# 其余规则与 parse_edgar_r19.py 一致（每 tag ≥8 年值才入列、years 并集限 assets
# 年份、filed/end 口径、rev 合并 tag、dda 列沿用三 tag fallback）。
# 重建 annual_r21.pkl 后，§3h/§3i/§3j 三条 EDGAR 策略按原规则重跑，记录修正后数字；
# 若 verdict 翻转，以修正版为准并明说。O'Shaughnessy 的 blocked 判定以修正版重算为准。
