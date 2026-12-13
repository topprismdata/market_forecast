"""研究轨（Task 3）：逐 KB 官方 NYSE 休市日表与年度状态。

取证纪律（spec §4.5）：HOLIDAY_TABLE 只收录**实际抓取并逐行读过正文**的年份；
无官方证据的年份一律不写入 key，sessions_for_year 对其返回 None，
绝不派生「工作日」日历充数——缺口按 MISSING_OFFICIAL 计入 INSUFFICIENT_EVIDENCE。

收录范围（2026-12-13）：
- 2014/2015/2016：本任务会话中抓取并逐行读过的两份 Wayback 快照
  （取证表见 docs/research/nyse/README.md「官方休市日取证地图」一节）：
  * web.archive.org/web/20141124052340/https://www.nyse.com/markets/hours-calendars
    页面声明 "for 2014 and 2015" → 可核实 2014、2015
  * web.archive.org/web/20150616150622/https://www.nyse.com/markets/hours-calendars
    页面声明 "for 2015 and 2016" → 可核实 2015、2016
  2014/2015 两列在两份快照里重叠且逐条一致。
  会毁掉取证的事实：20140822151224 抓取是空壳页（正文只剩页脚），不能当证据；
  CDX 显示该 URL 在 2014-08 之前没有任何 200 快照 → 2011 年当前无官方证据。
- 2024–2028：直接委托 ledger.calendar.NYSE_HOLIDAYS（只读引用，不改 src/ledger）。
- 2011–2013、2017–2023：PENDING_SOURCING，由 Task 4 从 Wayback 快照补齐；
  本模块不得预填。
"""
from __future__ import annotations

import datetime as dt

from ledger.calendar import NYSE_HOLIDAYS

# Task 4 将从 Wayback 快照为这些年份补官方证据并填入 HOLIDAY_TABLE；
# Task 3 不得预填、不得为其派生日历（结构守卫见 tests/research/test_nyse_hist.py）。
PENDING_SOURCING: frozenset[int] = frozenset(
    {2011, 2012, 2013, 2017, 2018, 2019, 2020, 2021, 2022, 2023})

HOLIDAY_TABLE: dict[int, frozenset[str]] = {
    # 2014 列：快照 20141124052340（"for 2014 and 2015"），页面 9 行逐条转录。
    2014: frozenset({
        "2014-01-01",  # New Year's Day (Wed)
        "2014-01-20",  # MLK Day (Mon)
        "2014-02-17",  # Washington's Birthday (Mon)
        "2014-04-18",  # Good Friday (Fri)
        "2014-05-26",  # Memorial Day (Mon)
        "2014-07-04",  # Independence Day (Fri)
        "2014-09-01",  # Labor Day (Mon)
        "2014-11-27",  # Thanksgiving (Thu)
        "2014-12-25",  # Christmas (Wed)
    }),
    # 2015 列：两份快照（20141124052340 / 20150616150622）重叠且逐条一致。
    2015: frozenset({
        "2015-01-01",  # New Year's Day (Thu)
        "2015-01-19",  # MLK Day (Mon)
        "2015-02-16",  # Washington's Birthday (Mon)
        "2015-04-03",  # Good Friday (Fri)
        "2015-05-25",  # Memorial Day (Mon)
        "2015-07-03",  # Independence Day (Fri, observed)
        "2015-09-07",  # Labor Day (Mon)
        "2015-11-26",  # Thanksgiving (Thu)
        "2015-12-25",  # Christmas (Fri)
    }),
    # 2016 列：快照 20150616150622（"for 2015 and 2016"），页面 9 行逐条转录。
    2016: frozenset({
        "2016-01-01",  # New Year's Day (Fri)
        "2016-01-18",  # MLK Day (Mon)
        "2016-02-15",  # Washington's Birthday (Mon)
        "2016-03-25",  # Good Friday (Fri)
        "2016-05-30",  # Memorial Day (Mon)
        "2016-07-04",  # Independence Day (Mon)
        "2016-09-05",  # Labor Day (Mon)
        "2016-11-24",  # Thanksgiving (Thu)
        "2016-12-26",  # Christmas (Mon, observed)
    }),
    # 2024–2028：委托生产账本的官方表（只读引用；ImportError 让它直接暴露）。
    **{y: NYSE_HOLIDAYS[y] for y in range(2024, 2029)},
}


def sessions_for_year(year: int) -> list[str] | None:
    """该年交易日：工作日 − 官方休市日，升序 ISO 日期字符串。

    仅当该年有官方假日表条目（HOLIDAY_TABLE）时返回列表；
    其余年份返回 None——不抛错、不派生「只有工作日」的日历充数。
    """
    holidays = HOLIDAY_TABLE.get(year)
    if holidays is None:
        return None
    d, out = dt.date(year, 1, 1), []
    while d.year == year:
        if d.weekday() < 5 and d.isoformat() not in holidays:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def year_status(year: int) -> str:
    """OFFICIAL = 该年有官方休市日条目；否则 MISSING_OFFICIAL（不得由派生值填平）。"""
    return "OFFICIAL" if year in HOLIDAY_TABLE else "MISSING_OFFICIAL"
