"""Task 3: 逐 KB 官方休市日表与年度状态（research.nyse_hist）。

取证纪律（spec §4.5）：HOLIDAY_TABLE 只收录实际抓取并逐行读过正文的年份；
无官方证据的年份不得预填、不得派生日历。

NOTE（controller 裁决，覆盖原 brief）：原 brief 的
`test_unevidenced_year_returns_none` 断言 sessions_for_year(2011) is None，
与 Task 4（将从 Wayback 快照为 2011–2013/2017–2023 补官方证据）冲突，
故不编码该断言。代替之：
- 研究窗口外年份（NEVER_SOURCED，如 2029）→ None + MISSING_OFFICIAL（保留负测试）；
- Task 4 裁决 3（2026-12-13）：2011–2013/2017–2023 已取证入表，原
  `y not in HOLIDAY_TABLE` 守卫改为逐条钉住官方快照发布的日期全集
  （见 test_task4_years_transcribed_with_exact_published_dates）；
  PENDING_SOURCING 现为空集。
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from research.nyse_hist import (  # noqa: E402
    HOLIDAY_TABLE,
    PENDING_SOURCING,
    sessions_for_year,
    year_status,
)


def test_prefilled_years_contain_published_holidays():
    # 两份快照都只核实到年份，没核实「整年休市日全集」：
    # 2014–2016 的「工作日 − 表内休市日」必须与 Yahoo 会话数逐日等号后才可信，
    # 等号由 Task 4 的 cross_check_year 完成。本任务只钉住已知的必含项与必不含项。
    for d in ("2014-01-01", "2014-04-18", "2014-11-27"):
        assert d in HOLIDAY_TABLE[2014]
    for d in ("2015-07-03", "2015-12-25"):          # observed 日期写在页面上
        assert d in HOLIDAY_TABLE[2015]
    for d in ("2016-12-26", "2016-03-25"):          # 2016 圣诞 observed 12/26；Good Friday
        assert d in HOLIDAY_TABLE[2016]
    # 页面给的是「Holiday × 年份」两列，行数固定：新年/MLK/华盛顿/耶稣受难/阵亡/独立/劳工/感恩/圣诞
    assert len(HOLIDAY_TABLE[2014]) >= 9
    assert HOLIDAY_TABLE[2015] == frozenset({"2015-01-01", "2015-01-19", "2015-02-16",
        "2015-04-03", "2015-05-25", "2015-07-03", "2015-09-07", "2015-11-26", "2015-12-25"})
    assert HOLIDAY_TABLE[2016] == frozenset({"2016-01-01", "2016-01-18", "2016-02-15",
        "2016-03-25", "2016-05-30", "2016-07-04", "2016-09-05", "2016-11-24", "2016-12-26"})


def test_task4_years_transcribed_with_exact_published_dates():
    # Task 4 裁决 3：2011–2013/2017–2023 已从官方快照取证入表，
    # 逐条钉住快照发布的日期全集（来源表与 sha256 见
    # docs/research/nyse/history-2011-2023.md，每个日期注明其快照）。
    assert HOLIDAY_TABLE[2011] == frozenset({
        "2011-01-17", "2011-02-21", "2011-04-22", "2011-05-30",
        "2011-07-04", "2011-09-05", "2011-11-24", "2011-12-26"})
    assert HOLIDAY_TABLE[2012] == frozenset({
        "2012-01-02", "2012-01-16", "2012-02-20", "2012-04-06", "2012-05-28",
        "2012-07-04", "2012-09-03", "2012-10-29", "2012-10-30",  # 含 Sandy
        "2012-11-22", "2012-12-25"})
    assert HOLIDAY_TABLE[2013] == frozenset({
        "2013-01-01", "2013-01-21", "2013-02-18", "2013-03-29", "2013-05-27",
        "2013-07-04", "2013-09-02", "2013-11-28", "2013-12-25"})
    assert HOLIDAY_TABLE[2017] == frozenset({
        "2017-01-02", "2017-01-16", "2017-02-20", "2017-04-14", "2017-05-29",
        "2017-07-04", "2017-09-04", "2017-11-23", "2017-12-25"})
    assert HOLIDAY_TABLE[2018] == frozenset({
        "2018-01-01", "2018-01-15", "2018-02-19", "2018-03-30", "2018-05-28",
        "2018-07-04", "2018-09-03", "2018-11-22", "2018-12-05",  # 含 Bush 国葬
        "2018-12-25"})
    assert HOLIDAY_TABLE[2019] == frozenset({
        "2019-01-01", "2019-01-21", "2019-02-18", "2019-04-19", "2019-05-27",
        "2019-07-04", "2019-09-02", "2019-11-28", "2019-12-25"})
    assert HOLIDAY_TABLE[2020] == frozenset({
        "2020-01-01", "2020-01-20", "2020-02-17", "2020-04-10", "2020-05-25",
        "2020-07-03", "2020-09-07", "2020-11-26", "2020-12-25"})
    assert HOLIDAY_TABLE[2021] == frozenset({
        "2021-01-01", "2021-01-18", "2021-02-15", "2021-04-02", "2021-05-31",
        "2021-07-05", "2021-09-06", "2021-11-25", "2021-12-24"})  # 无 Juneteenth
    assert HOLIDAY_TABLE[2022] == frozenset({
        "2022-01-17", "2022-02-21", "2022-04-15", "2022-05-30", "2022-06-20",
        "2022-07-04", "2022-09-05", "2022-11-24", "2022-12-26"})  # 元旦「—」
    assert HOLIDAY_TABLE[2023] == frozenset({
        "2023-01-02", "2023-01-16", "2023-02-20", "2023-04-07", "2023-05-29",
        "2023-06-19", "2023-07-04", "2023-09-04", "2023-11-23", "2023-12-25"})


def test_pending_sourcing_empty_after_task4():
    # Task 4 裁决 3：PENDING_SOURCING 已清空；研究窗口 2011–2028 全部入表。
    assert PENDING_SOURCING == frozenset()
    for y in range(2011, 2029):
        assert y in HOLIDAY_TABLE, f"{y} 应有官方条目"


def test_year_outside_research_window_is_never_sourced():
    # 2029 在研究窗口外：永远无官方来源 → None + MISSING_OFFICIAL，不抛错、不派生。
    assert sessions_for_year(2029) is None
    assert year_status(2029) == "MISSING_OFFICIAL"
    assert year_status(2014) == "OFFICIAL"
    assert year_status(2024) == "OFFICIAL"


def test_sessions_for_evidenced_year():
    # 有官方假日表的年份：交易日 = 工作日 − 官方休市日，升序 ISO 字符串。
    s = sessions_for_year(2015)
    assert s is not None
    assert s == sorted(s)
    assert all(x.startswith("2015-") for x in s)
    assert "2015-01-02" in s                # 2015-01-01 休市，首个交易日是 1/2
    assert "2015-01-01" not in s
    assert "2015-07-03" not in s            # observed 独立日休市
    assert s[-1] == "2015-12-31"            # 周四，非休市
    # 会话数 = 该年工作日数 − 官方休市日数（独立于实现的计数）
    d, weekdays = dt.date(2015, 1, 1), 0
    while d.year == 2015:
        weekdays += d.weekday() < 5
        d += dt.timedelta(days=1)
    assert len(s) == weekdays - len(HOLIDAY_TABLE[2015])


def test_2024_2028_delegates_to_ledger_table():
    from ledger.calendar import NYSE_HOLIDAYS
    for y in (2024, 2025, 2026, 2027, 2028):
        assert HOLIDAY_TABLE[y] == NYSE_HOLIDAYS[y]
