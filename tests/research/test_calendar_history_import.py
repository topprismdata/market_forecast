"""Task 4: 官方日历落库与双向交叉校验（tools/record_calendar_history）。

record_calendar 写 session_calendar_sourced（逐会话一行）+ calendar_year_status
（每年一行，status='OFFICIAL'，note 由调用方给出）；
cross_check_year 对该年 bars_raw 与已记录会话做**双向等号**校验，不等即 SystemExit。

NOTE（controller 裁决，覆盖原 brief）：原 brief 的
`test_cross_check_rejects_ghost_session` 把 record_calendar 放进
pytest.raises(SystemExit)——错误：record_calendar 必须成功，只有之后
带着幽灵 bar 再跑 cross_check_year 才应抛。本文件按裁决后的序列编码。
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from record_calendar_history import (  # noqa: E402
    cross_check_year,
    record_calendar,
)
from research.db import open_research  # noqa: E402


def _seed_bars(conn, dates, asset: str = "SPY"):
    conn.executemany(
        "INSERT INTO bars_raw VALUES (?,?,?,?,?,?,?,?,?,?)",
        [(asset, d, 1.0, 1.0, 1.0, 1.0, 100.0, "p", "t", f"{d}T16:05:00-05:00")
         for d in dates])
    conn.commit()


# 2012 合成会话：工作日 − 2012 官方假日 − Sandy 休市（2012-10-29/30）。
# 假日集与真实 2012 一致（取证见 docs/research/nyse/history-2011-2023.md），
# 此处只用于合成测试数据，不构成取证来源。
_HOLIDAYS_2012 = frozenset({
    "2012-01-02",  # New Year's Day (observed)
    "2012-01-16",  # MLK Day
    "2012-02-20",  # Washington's Birthday
    "2012-04-06",  # Good Friday
    "2012-05-28",  # Memorial Day
    "2012-07-04",  # Independence Day
    "2012-09-03",  # Labor Day
    "2012-10-29",  # Sandy（临时休市）
    "2012-10-30",  # Sandy（临时休市）
    "2012-11-22",  # Thanksgiving
    "2012-12-25",  # Christmas
})


def _sessions_2012() -> list[str]:
    d, out = dt.date(2012, 1, 1), []
    while d.year == 2012:
        if d.weekday() < 5 and d.isoformat() not in _HOLIDAYS_2012:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def test_record_calendar_writes_sessions_and_year_status(tmp_path):
    conn = open_research(tmp_path / "r.db")
    sessions = ["2019-06-03", "2019-06-04"]
    n = record_calendar(conn, 2019, sessions,
                        "https://example.test/cal", "20190721110639", "sha256x")
    assert n == 2
    rows = conn.execute(
        "SELECT asset_id, session_date, year, source_url, source_capture_ts, source_sha256 "
        "FROM session_calendar_sourced ORDER BY session_date").fetchall()
    assert rows == [
        ("SPY", "2019-06-03", 2019, "https://example.test/cal", "20190721110639", "sha256x"),
        ("SPY", "2019-06-04", 2019, "https://example.test/cal", "20190721110639", "sha256x"),
    ]
    status = conn.execute(
        "SELECT status, source_url, source_sha256, note "
        "FROM calendar_year_status WHERE year=2019").fetchone()
    assert status == ("OFFICIAL", "https://example.test/cal", "sha256x", "")


def test_sandy_marked_tier_b_not_missing(tmp_path):
    conn = open_research(tmp_path / "r.db")
    _seed_bars(conn, _sessions_2012())          # 250 根合成 2012 会话（含 Sandy 缺口的真实形状）
    sessions = _sessions_2012()                 # 已扣除 Sandy 两天 → 与 bars 等号
    n = record_calendar(conn, 2012, sessions, "u", "20220816134905", "sha",
                        note="SANDY_TIER_B")
    assert n == len(sessions)
    row = conn.execute(
        "SELECT status, note FROM calendar_year_status WHERE year=2012").fetchone()
    assert row == ("OFFICIAL", "SANDY_TIER_B")
    cross_check_year(conn, 2012)                # 会话集 == bars → 通过


def test_cross_check_rejects_ghost_session(tmp_path):
    # controller 裁决序列：record_calendar 正常成功 → cross_check 通过 →
    # 插入日历之外的幽灵 bar → cross_check 必须 SystemExit。
    conn = open_research(tmp_path / "r.db")
    record_calendar(conn, 2019, ["2019-06-03"], "u", "ts", "sha")
    _seed_bars(conn, ["2019-06-03"])
    cross_check_year(conn, 2019)                # 日历少一天但库也少一天 → 通过
    _seed_bars(conn, ["2019-06-04"])            # 幽灵 bar：日期不在日历里
    with pytest.raises(SystemExit, match="不等|mismatch"):
        cross_check_year(conn, 2019)


def test_cross_check_rejects_extra_calendar_day(tmp_path):
    # 反方向：日历比 bars 多一天（如一次性休市漏录）也必须 SystemExit。
    conn = open_research(tmp_path / "r.db")
    record_calendar(conn, 2019, ["2019-06-03", "2019-06-04"], "u", "ts", "sha")
    _seed_bars(conn, ["2019-06-03"])
    with pytest.raises(SystemExit, match="不等|mismatch"):
        cross_check_year(conn, 2019)


def test_record_calendar_rerecord_replaces_status_and_adds_sessions(tmp_path):
    # 同年重录：calendar_year_status 按 year 主键替换；会话行按
    # (asset_id, session_date, source_url) 增量补齐，不产生重复。
    conn = open_research(tmp_path / "r.db")
    record_calendar(conn, 2019, ["2019-06-03"], "u1", "ts1", "sha1")
    n = record_calendar(conn, 2019, ["2019-06-03", "2019-06-04"], "u1", "ts1", "sha1",
                        note="CORRECTED")
    assert n == 1                               # 只有新增的 06-04 一行
    rows = conn.execute(
        "SELECT session_date FROM session_calendar_sourced WHERE year=2019 "
        "ORDER BY session_date").fetchall()
    assert rows == [("2019-06-03",), ("2019-06-04",)]
    note = conn.execute(
        "SELECT note FROM calendar_year_status WHERE year=2019").fetchone()[0]
    assert note == "CORRECTED"
