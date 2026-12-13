"""Task 3: 逐 KB 官方休市日表与年度状态（research.nyse_hist）。

取证纪律（spec §4.5）：HOLIDAY_TABLE 只收录实际抓取并逐行读过正文的年份；
无官方证据的年份不得预填、不得派生日历。

NOTE（controller 裁决，覆盖原 brief）：原 brief 的
`test_unevidenced_year_returns_none` 断言 sessions_for_year(2011) is None，
与 Task 4（将从 Wayback 快照为 2011–2013/2017–2023 补官方证据）冲突，
故不编码该断言。代替之：
- 研究窗口外年份（NEVER_SOURCED，如 2029）→ None + MISSING_OFFICIAL（保留负测试）；
- PENDING_SOURCING 年份只钉结构守卫 `y not in HOLIDAY_TABLE`
  （Task 3 不得预填），不断言其返回值。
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
    for y in sorted(PENDING_SOURCING):
        assert y not in HOLIDAY_TABLE, f"{y} 尚无官方证据，不得预填"


def test_pending_sourcing_constant_matches_task4_scope():
    # Task 4 将从 Wayback 快照为这些年份补 HOLIDAY_TABLE；Task 3 一律不预填。
    assert PENDING_SOURCING == frozenset(
        {2011, 2012, 2013, 2017, 2018, 2019, 2020, 2021, 2022, 2023})
    assert not (PENDING_SOURCING & HOLIDAY_TABLE.keys())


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
