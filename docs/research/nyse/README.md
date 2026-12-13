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
