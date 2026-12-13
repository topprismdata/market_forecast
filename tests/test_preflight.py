"""preflight 污染判据的回归测试。

核心回归：合法行在**数据推进之后**不得被判违规（否则第二天就把 append-only 链判死）。
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from preflight import contaminated_rows  # noqa: E402

REAL_BARS = ["2026-12-11", "2026-12-10", "2026-12-09"]


def fresh() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE daily_observation (asset_id TEXT, session_date TEXT,"
                 " available_at TEXT)")
    conn.execute("CREATE TABLE forecast_ledger (forecast_id TEXT, asset_id TEXT,"
                 " issued_at TEXT, target_date TEXT)")
    return conn


def add_bar(conn, day: str, avail_hhmm: str = "16:05") -> None:
    conn.execute("INSERT INTO daily_observation VALUES ('SPY',?,?)",
                 (day, f"{day}T{avail_hhmm}:00-05:00"))


def add_fc(conn, fid: str, issued: str) -> None:
    conn.execute("INSERT INTO forecast_ledger VALUES (?, 'SPY', ?, '2099-01-01')",
                 (fid, issued))


def seed_input_day(conn) -> None:
    for d in REAL_BARS:
        add_bar(conn, d)


def test_legit_row_passes_and_survives_data_advancing():
    conn = fresh()
    seed_input_day(conn)
    add_fc(conn, "fc_legit", "2026-12-14T07:20:00-05:00")
    assert contaminated_rows(conn) == []
    # 12-14 收盘后数据推进：同一行仍然合法（回归：按全局 MAX 判会在这里假阳性）
    add_bar(conn, "2026-12-14")
    assert contaminated_rows(conn) == []
    add_bar(conn, "2026-12-15")
    assert contaminated_rows(conn) == []


def test_row_issued_before_its_input_bar_closed_is_flagged():
    conn = fresh()
    seed_input_day(conn)
    # 12-11 早盘 07:00 就有"收盘"入库（数据错误），07:20 发布的预测消费了它 → 违规
    add_bar(conn, "2026-12-11", avail_hhmm="07:00")
    add_fc(conn, "fc_bad", "2026-12-11T07:20:00-05:00")
    bad = contaminated_rows(conn)
    assert len(bad) == 1 and bad[0].startswith("fc_bad")


def test_offset_forms_compare_as_instants():
    conn = fresh()
    seed_input_day(conn)  # available_at = 21:05Z
    # 12:20Z == 07:20-05:00，晚于 21:05Z 前一天 → 合法
    add_fc(conn, "fc_utc", "2026-12-14T12:20:00+00:00")  # == 07:20-05:00
    assert contaminated_rows(conn) == []


def test_missing_bars_all_flagged():
    conn = fresh()
    add_fc(conn, "fc_orphan", "2026-12-14T07:20:00-05:00")
    bad = contaminated_rows(conn)
    assert len(bad) == 1 and "缺少输入日" in bad[0]


def test_row_after_last_bar_is_legit():
    conn = fresh()
    seed_input_day(conn)
    add_fc(conn, "fc_next", "2026-12-14T07:20:00-05:00")
    assert contaminated_rows(conn) == []


def test_leak_flagged_regardless_of_extra_older_bars():
    """12-11 当日 bar 可得（available_at 早于发布）时，必有泄漏——与库里还有多少更早的 bar 无关。"""
    for extra in ([], ["2026-12-09"], ["2026-12-09", "2026-12-08"]):
        conn = fresh()
        seed_input_day(conn)
        for d in extra:
            add_bar(conn, d)
        add_bar(conn, "2026-12-11", avail_hhmm="07:00")
        add_fc(conn, "fc_peek", "2026-12-11T07:20:00-05:00")
        assert contaminated_rows(conn), f"extra={extra}"
