# NYSE 官方交易日历快照

## 来源

`https://www.nyse.com/markets/hours-calendars`，抓取于 2026-12-13。

- 文件：`hours-calendars-2026-12-13.html`（184,913 B）
- sha256：`a1ddf88ee8e9f3ad864d563cb805292bce105088aa8f1e58d1094b4b9aec35dc`

## 页面覆盖范围

原文：`All NYSE markets observe U.S. holidays as listed below for 2026, 2027, and 2028.`
**只有 2026–2028。** 更早年份需另行取证，不得由本表外推。

## 2026–2028 休市日（从原文逐行摘录）

| 假日 | 2026 | 2027 | 2028 |
|---|---|---|---|
| New Year's Day | Thu Jan 1 | Fri Jan 1 | — |
| MLK Day | Mon Jan 19 | Mon Jan 18 | Mon Jan 17 |
| Washington's Birthday | Mon Feb 16 | Mon Feb 15 | Mon Feb 21 |
| Good Friday | Fri Apr 3 | Fri Mar 26 (脚注3) | Fri Apr 14 (脚注3) |
| Memorial Day | Mon May 25 | Mon May 31 | Mon May 29 |
| Juneteenth | Fri Jun 19 | Fri Jun 18 (脚注4) | Mon Jun 19 |
| Independence Day | Fri Jul 3 (observed) | Mon Jul 5 (observed) | Tue Jul 4 |
| Labor Day | Mon Sep 7 | Mon Sep 6 | Mon Sep 4 |
| Thanksgiving | Thu Nov 26 (脚注6) | Thu Nov 25 (脚注6) | Thu Nov 23 (脚注6) |
| Christmas | Fri Dec 25 | Fri Dec 24 (observed) | Mon Dec 25 |

注：2028 年元旦为「—」，**不设休市日**。脚注 3/4/6 为页面原文的特别说明，采用时须回读快照确认。

## 用途

`src/ledger` 的 DERIVED 级日历只能覆盖本表年份；表外年份必须抛 `calendar out of range`，禁止外推。
测试锚点：2026-01-01、2026-07-03、2027-07-05、2027-12-24 必须为休市。

---

# 2024–2025 休市日（2026-12-13 补充取证的官方快照）

## 为何需要

`session_calendar` 为空时，`calendar_coverage` 会对**全资产年份集合**判定：库里有 2024/2025 的 bar
而假日表只有 2026–2028 → 整个资产判 `NONE` → 结算全部拒。补 2024/2025 的官方快照是唯一不削弱
缺口检测保证的路径（用户 2026-12-13 裁决：按方案 1 补官方快照）。

## 来源（两条独立官方快照，交叉一致）

| 文件 | 来源 | sha256 | 页面声明年份 |
|---|---|---|---|
| `hours-calendars-wayback-20240603.html` | web.archive.org 于 2024-06-03 14:17 抓取的 `nyse.com/markets/hours-calendars` | `4554d8a2…a18f` | "for 2024, 2025, and 2026" |
| `hours-calendars-wayback-20250305.html` | web.archive.org 于 2025-03-05 02:56 抓取的同一页面 | `a2281121…44c5` | "for 2024, 2025, and 2026" |
| `ICE_NYSE_2024_Yearly_Trading_Calendar.pdf` | `nyse.com/publicdocs/ICE_NYSE_2024_Yearly_Trading_Calendar.pdf` | `02282e73…d145` | 2024 交易日历（视觉标记休市日，不参与摘录） |
| `ICE_NYSE_2025_Yearly_Trading_Calendar.pdf` | `nyse.com/publicdocs/ICE_NYSE_2025_Yearly_Trading_Calendar.pdf` | `3e8b540a…226e` | 2025 交易日历（同上） |

两 PDF 为整年日历图，休市日靠颜色区分，机器不可靠抽取；**日期以两份 HTML 快照的文本表为准**，
两份对 2024/2025 的所有行逐条一致（下表即其原文摘录）。

## 2024–2025 休市日（逐行摘录，两份快照一致）

| 假日 | 2024 | 2025 |
|---|---|---|
| New Year's Day | Mon Jan 1 | Wed Jan 1 |
| MLK Day | Mon Jan 15 | Mon Jan 20 |
| Washington's Birthday | Mon Feb 19 | Mon Feb 17 |
| Good Friday | Fri Mar 29 | Fri Apr 18 |
| Memorial Day | Mon May 27 | Mon May 26 |
| Juneteenth | Wed Jun 19 | Thu Jun 19 |
| Independence Day | Thu Jul 4 | Fri Jul 4 |
| Labor Day | Mon Sep 2 | Mon Sep 1 |
| Thanksgiving | Thu Nov 28 | Thu Nov 27 |
| Christmas | Wed Dec 25 | Thu Dec 25 |

全部为同一年内的日期，无需跨年 observed 移位。

## 2025-01-09 全国哀悼日（滚动表未列，单向检查曾漏过）

上述两份 Wayback 快照的 2025 列**只有 10 个假日**，但 2025 年 NYSE 实际只交易 250 天：
2024-12-30 ICE 新闻稿宣布 **2025-01-09（周四）休市**，悼念前总统 Jimmy Carter。

- 来源：`ice-pr-jan9-2025-closure.html`，web.archive.org 于 2024-12-30 20:19 抓取的
  `ir.theice.com/.../The-New-York-Stock-Exchange-Will-Close-Markets-on-January-9-...`
  （sha256 `e1ac2f04…11ea`）。原文："it will close all NYSE Group equity and options markets
  on Thursday, January 9, 2025, in observance of the National Day of Mourning…"
- 库内反证：`daily_observation` 的 2025 年恰有 250 根 bar，且 2025-01-09 不在其中。

**教训**：只做 `bars ⊆ sessions` 的检查发现不了"日历多出的那一天"，会静默造出幽灵交易日，
把跨它的结算误判成 `DATA_GAP`。`tools/import_calendar.py` 现在做双向等号校验
（完整年份的日历会话集必须等于已落库 bar 集），并据此在改表前沿用了错误期望值 251——
正确值为 250。

## 未覆盖年份的处理

该滚动页面只给 3 年。库里若出现 2022/2023 的 bar，其年份不在任何已取证表内 →
`calendar_coverage` 仍判 `NONE`。届时须另行取证，**不得由本表外推**。
例：Juneteenth 2021 年才成为 NYSE 休市日，2022-06-19 恰为周日、observed 移到 2022-06-20——
这类"规则 + observed 移位"正是本仓明令禁止的推导方式。

## 导入方式

`python3 tools/import_calendar.py data/ledger.db SPY` 把本文件三张表（2024/2025/2026–2028）
展开成交易日写入 `session_calendar`（`source='OFFICIAL:docs/research/nyse'`）。
该脚本对表内每年做自检：休闲日不计入，且与库里已有 bar 交叉比对（有 bar 的日期必须是交易日）。

---

# Research 轨：SPY 15y payload 拉取（Task 2，2026-12-13）

`tools/fetch_spy_history.py --save-only` 的一次真实拉取结果（研究轨，raw close，ET 会话日期）：

```
SPY 15y bars=3772 sha256=6759ecf3b5ca7f9196df1eb2b6d9559bf69d0de8fd1b62c17718e448107abdab span=2011-12-12..2026-12-11 fetched_at=2026-12-13T13:55:19.313852+00:00
```

payload 快照：`data/SPY_15y_20261213.json`（417,046 B）。
Task 4 已将 bars 导入 `data/research.db`，双向等号校验由
`tools/record_calendar_history.py` 的 `cross_check_year` 完成（`check_calendar_gate`
属生产轨，不用于本库）：完整年 2012–2025 日历会话集与 bar 集 EQUAL；不完整年
2011/2026 仅按 bars 覆盖窗口截断后比较。详见 `history-2011-2023.md`。


---

# Research 轨：官方休市日取证地图（Task 3，2026-12-13）

`src/research/nyse_hist.py` 的 `HOLIDAY_TABLE` 取证总表：只收录实际抓取并逐行读过
正文的年份；无证据年份不预填、不派生（`sessions_for_year` 返回 None，计入
`MISSING_OFFICIAL` 缺口）。

## Wayback 快照清单（12 条，全部经 Wayback CDX 核实存在；Task 4 逐年抓取转录）

| 年 | 源 URL | Wayback 时间戳 | 状态（2026-12-13） |
|---|---|---|---|
| 2011 | `nyse.com/about/newsevents/1176373643795.html`（列 2011/2012/2013） | `20110628080544` | 已抓取转录（Task 4）：`newsevents-holidays-2011-2013-wayback-20110628080544.html` |
| 2012–2014 | `nyx.com/en/holidays-and-hours/nyse` | `20120407071631`（另 `20130112011015` 交叉） | 未采用：Task 4 以 newsevents 三列表转录 2011–2013，2014 用独立快照 `20141124052340` |
| 2014 | `nyse.com/markets/hours-calendars`（列 2014/2015） | `20141124052340` | Task 3 已读正文预填；Task 4 复核落档 |
| 2015 | 同上（列 2015/2016） | `20150412073024` | Task 4 抓取转录，与 `20141124052340` 重叠列一致；与 Task 3 所读 `20150616150622` 逐条相同 |
| 2016 | 同上（列 2016/2017） | `20160605000702` | Task 4 抓取转录，与 `20150412073024` 重叠列一致；与 Task 3 预填逐条相同 |
| 2017 | 同上（列 2017/2018/2019） | `20170802021510` | 已抓取转录（Task 4） |
| 2018 | 同上（列 2018/2019/2020） | `20181003172548` | 已抓取转录（Task 4）；2018-12-05 Bush 休市 Tier A、归档 PENDING |
| 2019 | 同上（列 2019/2020/2021） | `20190721110639` | 已抓取转录（Task 4） |
| 2020 | 同上（列 2020/2021/2022） | `20200307132409` | 已抓取转录（Task 4） |
| 2021 | 同上（列 2021/2022/2023） | `20211206135816` | 已抓取转录（Task 4）；无 Juneteenth（页面「—」照录） |
| 2022 | 同上（列 2022/2023/2024） | `20220303220146` | 已抓取转录（Task 4）；Juneteenth 首停 2022-06-20（observed） |
| 2023 | 同上（列 2023/2024/2025） | `20230305220824` | 已抓取转录（Task 4） |

注：`hours-calendars` 的 **2014-08-22（`20140822151224`）与 2014-10-07 抓取没有正文表格**
（内容由 JS 注入，空壳页只剩页脚），不能当证据；2014 必须用 `20141124052340`。
CDX 显示该 URL 在 2014-08 之前没有任何 200 快照 → **2011–2013 必须走 newsevents 源**
（2011-06-28 快照含 2011|2012|2013 三列表，Task 4 已抓取转录，见 `history-2011-2023.md`）。

## Task 3 实际读过的两份快照（2014–2016 预填的唯一依据）

| 快照 | 页面声明 | 该快照可核实的年份 |
|---|---|---|
| `web.archive.org/web/20141124052340/https://www.nyse.com/markets/hours-calendars` | "for 2014 and 2015" | 2014, 2015 |
| `web.archive.org/web/20150616150622/https://www.nyse.com/markets/hours-calendars` | "for 2015 and 2016" | 2015, 2016 |

2014/2015 两列在两份快照里重叠且逐条一致。Task 3 预填 2014、2015、2016；Task 4 已补齐
2011–2013（newsevents 三列表）与 2017–2023（hours-calendars 快照），并复核 2015/2016 ——
`HOLIDAY_TABLE` 现覆盖 2011–2023 逐行，`PENDING_SOURCING` 为空集；2024–2028 委托
`ledger.calendar.NYSE_HOLIDAYS`（本文上方两节即其取证来源）。

## Task 2 拉取结果（研究轨 bars，供日历闸双向等号校验的对照物）

```
SPY 15y bars=3772 sha256=6759ecf3b5ca7f9196df1eb2b6d9559bf69d0de8fd1b62c17718e448107abdab span=2011-12-12..2026-12-11 fetched_at=2026-12-13T13:55:19.313852+00:00
```

payload 快照：`data/SPY_15y_20261213.json`（417,046 B）。Task 4 已完成导入与双向
等号校验（见下方「Task 4」节与 `history-2011-2023.md`）：完整年 2012–2025 全部
EQUAL，不完整年 2011/2026 仅按 bars 覆盖窗口比较。

---

# Research 轨：2011–2023 官方休市日取证（Task 4，2026-12-13/14）

`HOLIDAY_TABLE` 现覆盖 2011–2023 逐行（`PENDING_SOURCING` 为空集，负测试守卫）。
取证链：

- 完整取证记录（来源表 + sha256、逐年休市日逐行转录、一次性休市归档状态、双向等号
  交叉校验表）：**`docs/research/nyse/history-2011-2023.md`**。
- 一次性休市：2012-10-29/30 Sandy（Tier B）与 2018-12-05 Bush 国葬（Tier A）按用户
  裁决入表，但其官方新闻稿 Wayback 归档在本会话内 PENDING（精确 CDX 错误已记录于
  history-2011-2023.md）；bars 交叉校验独立锁定这两天。
- Juneteenth：2021 页面行「—」照录（2021-06-18 为交易日）；首个休市日 2022-06-20
  （observed）。
- 记录方式：`python3 tools/record_calendar_history.py data/research.db SPY`
  （写 `session_calendar_sourced` + `calendar_year_status`，status 一律 OFFICIAL，
  note 按来源表；逐年 `cross_check_year`，任何一年不等即停）。
- 研究库 `data/research.db` 不入库（`.gitignore` 的 `data/*.db`）；快照 HTML 随
  Task 4 入库。
