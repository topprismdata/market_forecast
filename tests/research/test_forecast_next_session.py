"""tools/forecast_next_session.py：下一交易日 σ/区间估算的边界测试。

市场逻辑要钉住的四条：
1. 星期/假日滚动：12-11(五)→12-14(一)；12-24(四)→12-28(一，跳过圣诞节)。
2. 同日期 --close = 覆盖（不得产生零收益污染 EWMA：与默认输出逐位相同）。
3. 新交易日 --close/--date = 追加（次日推进、序列增长 1）。
4. 非交易日/更早日期/无官方日历年份 → SystemExit（不派生工作日）。
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests" / "research"))

from conftest import _seeded_db  # noqa: E402
from forecast_next_session import next_session  # noqa: E402
import forecast_next_session as fns  # noqa: E402


def test_next_session_rolls_over_weekend_and_holiday():
    assert next_session("2026-12-11") == "2026-12-14"   # 周五 → 周一
    assert next_session("2026-12-24") == "2026-12-28"   # 周四 → 跳过圣诞节


def test_year_without_official_calendar_refuses():
    with pytest.raises(SystemExit):
        next_session("2030-06-03")


def test_same_date_close_overrides_without_zero_return(tmp_path, capsys):
    conn = _seeded_db(tmp_path)
    conn.close()
    db = str(tmp_path / "research.db")
    last_close = _last_close(db)
    argv = ["--db", db]

    assert fns.main(argv) == 0
    default = capsys.readouterr().out
    assert fns.main(argv + ["--close", repr(last_close)]) == 0
    override = capsys.readouterr().out
    assert default == override  # 覆盖不得改变任何 σ/区间
    assert default.splitlines()[0].endswith("(series n=3772)")


def test_new_session_appends_and_advances(tmp_path, capsys):
    conn = _seeded_db(tmp_path, n=400)   # 400 根 → 最后 bar 下方日期可显式给出
    conn.close()
    db = str(tmp_path / "research.db")
    dates, _ = _dates(db)
    new_day = next_session(dates[-1])
    assert fns.main(["--db", db, "--close", "101.0", "--date", new_day]) == 0
    out = capsys.readouterr().out
    assert f"(series n={len(dates) + 1})" in out
    assert f"next  : {next_session(new_day)}" in out


def test_date_skipping_a_session_is_rejected(tmp_path):
    """库末 12-11 时给 --date 12-15 会造出一根跨两日的假 bar（实测 σ 被推到 44%）。
    必须拒绝：只接受末 bar 的紧邻下一交易日。"""
    conn = _seeded_db(tmp_path)
    conn.close()
    db = str(tmp_path / "research.db")
    dates, _ = _dates(db)
    skipped = next_session(next_session(dates[-1]))
    assert skipped != next_session(dates[-1])
    with pytest.raises(SystemExit) as e:
        fns.main(["--db", db, "--close", "999.0", "--date", skipped])
    assert "not the session immediately after" in str(e.value)


def test_non_session_or_earlier_date_rejected(tmp_path):
    conn = _seeded_db(tmp_path)
    conn.close()
    db = str(tmp_path / "research.db")
    with pytest.raises(SystemExit):
        fns.main(["--db", db, "--close", "700", "--date", "2026-12-13"])  # 周日
    with pytest.raises(SystemExit):
        fns.main(["--db", db, "--close", "700", "--date", "2026-12-10"])  # 早于末 bar


def _dates(db):
    import sqlite3
    conn = sqlite3.connect(db)
    rows = conn.execute("SELECT session_date FROM bars_raw ORDER BY session_date").fetchall()
    conn.close()
    return [r[0] for r in rows], None


def _last_close(db):
    import sqlite3
    conn = sqlite3.connect(db)
    v = conn.execute("SELECT c FROM bars_raw ORDER BY session_date DESC LIMIT 1").fetchone()[0]
    conn.close()
    return v
