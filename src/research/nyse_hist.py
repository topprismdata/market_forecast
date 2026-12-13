"""研究轨（Task 3）：逐 KB 官方 NYSE 休市日表与年度状态。

取证纪律（spec §4.5）：HOLIDAY_TABLE 只收录**实际抓取并逐行读过正文**的年份；
无官方证据的年份一律不写入 key，sessions_for_year 对其返回 None，
绝不派生「工作日」日历充数——缺口按 MISSING_OFFICIAL 计入 INSUFFICIENT_EVIDENCE。

收录范围（2026-12-13，Task 4 取证完成）：
- 2011/2012/2013：newsevents-holidays-2011-2013-wayback-20110628080544.html
  （nyse.com/about/newsevents/1176373643795.html，2011|2012|2013 三列表格逐行转录，
  含 2011 元旦周六 / 2010-12-31 会计期末开市的页面脚注）。2012 表另含 Sandy
  一次性休市 2012-10-29/30（用户裁决 D7，Tier B；官方 PR 归档待补，见
  docs/research/nyse/history-2011-2023.md）。
- 2014–2023：nyse.com/markets/hours-calendars 的 Wayback 快照逐年抓取并逐行读过
  （各条目的快照声明年份见注释；来源表与 sha256 见 history-2011-2023.md）。
  2018 表另含 Bush 国葬休市 2018-12-05（ICE PR，Tier A，归档待补）。
  2022 元旦页面为「—」（NYSE Rule 7.2 不设休市），照录不推导。
  相邻快照的重叠年份列逐条一致（2014/2015、2015/2016、2016/2017、2017–2019、
  2018–2020、2019–2021、2020–2022、2021–2023、2022–2024）。
- 2024–2028：直接委托 ledger.calendar.NYSE_HOLIDAYS（只读引用，不改 src/ledger）；
  2025 表含 2025-01-09 全国哀悼日休市（ICE PR，见 README）。
- 全部年份与 data/SPY_15y_20261213.json 的 bars 做过双向等号校验
  （tools/record_calendar_history.py 的 cross_check_year）；2011/2026 为部分年，
  校验时按 bars 覆盖窗口限制（窗口语义见 history-2011-2023.md）。
"""
from __future__ import annotations

import datetime as dt

from ledger.calendar import NYSE_HOLIDAYS

# Task 4（2026-12-13）已为 2011–2013、2017–2023 补齐官方证据并填入 HOLIDAY_TABLE，
# 本集合现为空。保留作结构守卫：任何新年份必须先取证、逐行读过正文才能入表；
# 无证据年份一律不写 key（负测试见 tests/research/test_nyse_hist.py）。
PENDING_SOURCING: frozenset[int] = frozenset()

HOLIDAY_TABLE: dict[int, frozenset[str]] = {
    # 2011–2013 列：newsevents 快照 20110628080544（三列表格 2011|2012|2013），
    # 逐行转录。2011 元旦周六不设休市（页面脚注：2010-12-31 为会计期末，开市，
    # 且 2011-01-03 周一照常开市）；2012 含 Sandy 一次性休市 10/29、10/30
    # （用户裁决 D7，Tier B；PR 归档待补）。
    2011: frozenset({
        "2011-01-17",  # MLK Day (Mon)
        "2011-02-21",  # Washington's Birthday (Mon)
        "2011-04-22",  # Good Friday (Fri)
        "2011-05-30",  # Memorial Day (Mon)
        "2011-07-04",  # Independence Day (Mon)
        "2011-09-05",  # Labor Day (Mon)
        "2011-11-24",  # Thanksgiving Day (Thu)
        "2011-12-26",  # Christmas (Mon, observed)
    }),
    2012: frozenset({
        "2012-01-02",  # New Year's Day (Mon, observed)
        "2012-01-16",  # MLK Day (Mon)
        "2012-02-20",  # Washington's Birthday (Mon)
        "2012-04-06",  # Good Friday (Fri)
        "2012-05-28",  # Memorial Day (Mon)
        "2012-07-04",  # Independence Day (Wed)
        "2012-09-03",  # Labor Day (Mon)
        "2012-10-29",  # Sandy（一次性休市，Tier B，用户裁决 D7）
        "2012-10-30",  # Sandy（一次性休市，Tier B，用户裁决 D7）
        "2012-11-22",  # Thanksgiving Day (Thu)
        "2012-12-25",  # Christmas (Tue)
    }),
    2013: frozenset({
        "2013-01-01",  # New Year's Day (Tue)
        "2013-01-21",  # MLK Day (Mon)
        "2013-02-18",  # Washington's Birthday (Mon)
        "2013-03-29",  # Good Friday (Fri)
        "2013-05-27",  # Memorial Day (Mon)
        "2013-07-04",  # Independence Day (Thu)
        "2013-09-02",  # Labor Day (Mon)
        "2013-11-28",  # Thanksgiving Day (Thu)
        "2013-12-25",  # Christmas (Wed)
    }),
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
    # 2015 列：两份快照（20141124052340 "for 2014 and 2015" /
    # 20150412073024 "for 2015 and 2016"）重叠且逐条一致。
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
    # 2016 列：快照 20150412073024（"for 2015 and 2016"）与 20160605000702
    # （"for 2016 and 2017"）重叠一致；Task 4 复核与 Task 3 预填逐条相同。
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
    # 2017–2023 列：hours-calendars 快照逐年抓取逐行转录（声明年份见各注释）；
    # 相邻快照重叠列逐条一致。2018 含 Bush 国葬一次性休市 12/05（ICE PR，Tier A，
    # 归档待补）；2022 元旦页面为「—」（Rule 7.2 不设休市），照录。
    2017: frozenset({
        "2017-01-02",  # New Year's Day (Mon, observed; 快照 20160605000702+20170802021510)
        "2017-01-16",  # MLK Day (Mon)
        "2017-02-20",  # Washington's Birthday (Mon)
        "2017-04-14",  # Good Friday (Fri)
        "2017-05-29",  # Memorial Day (Mon)
        "2017-07-04",  # Independence Day (Tue)
        "2017-09-04",  # Labor Day (Mon)
        "2017-11-23",  # Thanksgiving Day (Thu)
        "2017-12-25",  # Christmas (Mon)
    }),
    2018: frozenset({
        "2018-01-01",  # New Year's Day (Mon; 快照 20170802021510+20181003172548)
        "2018-01-15",  # MLK Day (Mon)
        "2018-02-19",  # Washington's Birthday (Mon)
        "2018-03-30",  # Good Friday (Fri)
        "2018-05-28",  # Memorial Day (Mon)
        "2018-07-04",  # Independence Day (Wed)
        "2018-09-03",  # Labor Day (Mon)
        "2018-11-22",  # Thanksgiving Day (Thu)
        "2018-12-05",  # Bush 国葬（一次性休市，ICE PR，Tier A，归档待补）
        "2018-12-25",  # Christmas (Tue)
    }),
    2019: frozenset({
        "2019-01-01",  # New Year's Day (Tue; 快照 20170802021510+20181003172548+20190721110639)
        "2019-01-21",  # MLK Day (Mon)
        "2019-02-18",  # Washington's Birthday (Mon)
        "2019-04-19",  # Good Friday (Fri)
        "2019-05-27",  # Memorial Day (Mon)
        "2019-07-04",  # Independence Day (Thu)
        "2019-09-02",  # Labor Day (Mon)
        "2019-11-28",  # Thanksgiving Day (Thu)
        "2019-12-25",  # Christmas (Wed)
    }),
    2020: frozenset({
        "2020-01-01",  # New Year's Day (Wed; 快照 20181003172548+20190721110639+20200307132409)
        "2020-01-20",  # MLK Day (Mon)
        "2020-02-17",  # Washington's Birthday (Mon)
        "2020-04-10",  # Good Friday (Fri)
        "2020-05-25",  # Memorial Day (Mon)
        "2020-07-03",  # Independence Day (Fri, observed)
        "2020-09-07",  # Labor Day (Mon)
        "2020-11-26",  # Thanksgiving Day (Thu)
        "2020-12-25",  # Christmas (Fri)
    }),
    2021: frozenset({
        "2021-01-01",  # New Year's Day (Fri; 快照 20190721110639+20200307132409+20211206135816)
        "2021-01-18",  # MLK Day (Mon)
        "2021-02-15",  # Washington's Birthday (Mon)
        "2021-04-02",  # Good Friday (Fri)
        "2021-05-31",  # Memorial Day (Mon)
        "2021-07-05",  # Independence Day (Mon, observed)
        "2021-09-06",  # Labor Day (Mon)
        "2021-11-25",  # Thanksgiving Day (Thu)
        "2021-12-24",  # Christmas (Fri, observed)
        # 2021 无 Juneteenth（页面该行为「—」，照录）。
    }),
    2022: frozenset({
        # 元旦「—」：NYSE Rule 7.2 不设休市（快照 20211206135816+20220303220146），照录。
        "2022-01-17",  # MLK Day (Mon)
        "2022-02-21",  # Washington's Birthday (Mon)
        "2022-04-15",  # Good Friday (Fri)
        "2022-05-30",  # Memorial Day (Mon)
        "2022-06-20",  # Juneteenth (Mon, observed)
        "2022-07-04",  # Independence Day (Mon)
        "2022-09-05",  # Labor Day (Mon)
        "2022-11-24",  # Thanksgiving Day (Thu)
        "2022-12-26",  # Christmas (Mon, observed)
    }),
    2023: frozenset({
        "2023-01-02",  # New Year's Day (Mon, observed; 快照 20211206135816+20220303220146+20230305220824)
        "2023-01-16",  # MLK Day (Mon)
        "2023-02-20",  # Washington's Birthday (Mon)
        "2023-04-07",  # Good Friday (Fri)
        "2023-05-29",  # Memorial Day (Mon)
        "2023-06-19",  # Juneteenth National Independence Day (Mon)
        "2023-07-04",  # Independence Day (Tue)
        "2023-09-04",  # Labor Day (Mon)
        "2023-11-23",  # Thanksgiving Day (Thu)
        "2023-12-25",  # Christmas (Mon)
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
