"""官方日历导入的门必须非空转：幽灵会话、年份计数、期望值漂移各钉一条。"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import import_calendar  # noqa: E402
from ledger.calendar import NYSE_HOLIDAYS, nyse_sessions  # noqa: E402
from ledger.ledger import LedgerError, expected_sessions  # noqa: E402


def test_2025_jan9_mourning_closure_is_a_holiday():
    """2025-01-09 全国哀悼日休市：滚动假日表不含它，漏掉就多出一个幽灵交易日。"""
    assert "2025-01-09" in NYSE_HOLIDAYS[2025]
    assert "2025-01-09" not in set(nyse_sessions("", "2025-01-01", "2025-12-31"))


def test_year_counts_match_official_totals():
    for year, want in import_calendar.EXPECTED_SESSIONS.items():
        got = len(nyse_sessions("", f"{year}-01-01", f"{year}-12-31"))
        assert got == want, f"{year}: {got} != {want}"


def test_import_rejects_calendar_session_without_bar(tmp_path):
    """日历多出一天（幽灵会话）时导入必须失败——单向的 bars⊆sessions 看不见这种错。"""
    db = tmp_path / "l.db"
    conn = sqlite3.connect(db)
    conn.executescript((ROOT / "src/ledger/schema.sql").read_text())
    # 造 2025 年的 bar：取真实 2025 交易日，但故意漏掉 2025-06-02 并多造一个幽灵日
    days = nyse_sessions("", "2025-01-01", "2025-12-31")
    bars = [d for d in days if d != "2025-06-02"]
    conn.executemany(
        "INSERT INTO daily_observation VALUES ('SPY',?,1,1,1,1,'h',?)",
        [(d, f"{d}T16:05:00-05:00") for d in bars],
    )
    conn.commit()
    conn.close()
    with pytest.raises(SystemExit, match="日历会话与已落库 bar 不等"):
        import_calendar.import_calendar(str(db), "SPY")


def test_import_replaces_stale_rows(tmp_path):
    """重导入必须清掉上一版写进去、新表里已不存在的日期。"""
    db = tmp_path / "l.db"
    conn = sqlite3.connect(db)
    conn.executescript((ROOT / "src/ledger/schema.sql").read_text())
    conn.execute(
        "INSERT INTO session_calendar(asset_id, session_date, source) VALUES "
        "('SPY','2025-01-09',?)", (import_calendar.SOURCE,))
    conn.commit()
    conn.close()
    import_calendar.import_calendar(str(db), "SPY")
    conn = sqlite3.connect(db)
    assert conn.execute(
        "SELECT 1 FROM session_calendar WHERE session_date='2025-01-09'").fetchone() is None
    conn.close()


def test_official_calendar_outranks_derived():
    """session_calendar 有整段覆盖时，expected_sessions 直接读官方表。"""
    conn = sqlite3.connect(":memory:")
    conn.executescript((ROOT / "src/ledger/schema.sql").read_text())
    days = nyse_sessions("", "2026-01-01", "2026-12-31")
    conn.executemany(
        "INSERT INTO session_calendar(asset_id, session_date, source) VALUES ('SPY',?,'t')",
        [(d,) for d in days])
    assert expected_sessions(conn, "SPY", "2026-06-01", 5) == [
        d for d in days if d > "2026-06-01"][:5]
    assert expected_sessions(conn, "SPY", "2026-06-10", -5) == [
        d for d in days if d < "2026-06-10"][-5:]


def test_out_of_range_years_still_raise():
    with pytest.raises(LedgerError, match="calendar out of range"):
        nyse_sessions("", "2023-12-29", "2024-01-02")
