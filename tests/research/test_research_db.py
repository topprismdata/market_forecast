"""Task 1: 研究库 schema 与打开方式（spec §3.2）。

研究库与生产账本分离：本测试只碰 research.db，绝不导入/写 src/ledger。
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from research.db import SCHEMA_VERSION, open_research  # noqa: E402


def test_schema_tables_and_triggers(tmp_path):
    conn = open_research(tmp_path / "r.db")
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"bars_raw", "session_calendar_sourced", "calendar_year_status",
            "walkforward_pred", "walkforward_fit", "verdict"} <= names
    for t in ("walkforward_pred", "walkforward_fit", "verdict"):
        cols = {r[1] for r in conn.execute(f"PRAGMA table_info({t})")}
        assert "track" in cols, t
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION


def test_verdict_is_single_write(tmp_path):
    conn = open_research(tmp_path / "r.db")
    conn.execute("INSERT INTO verdict VALUES ('SCALE','run1','h','NO_GAIN','M2',0.01,0.0,0.02,'{}','2026-12-13T00:00:00Z')")
    with pytest.raises(sqlite3.IntegrityError, match="single-write"):
        conn.execute("UPDATE verdict SET verdict='GAIN' WHERE run_id='run1'")
    with pytest.raises(sqlite3.IntegrityError, match="single-write"):
        conn.execute("DELETE FROM verdict WHERE run_id='run1'")
    # 两轨可以各写一条同 run_id 的判决
    conn.execute("INSERT INTO verdict VALUES ('DIRECTION','run1','h2','NO_GAIN','BASE',0.0003,-0.001,0.002,'{}','2026-12-13T00:00:00Z')")


def test_pred_is_append_only(tmp_path):
    conn = open_research(tmp_path / "r.db")
    conn.execute("INSERT INTO walkforward_pred VALUES ('SCALE','run1','M0','2020-01-02','2020-01-02',0.01,0.5,NULL,NULL,0.01,1)")
    conn.execute("INSERT INTO walkforward_pred VALUES ('DIRECTION','run1','LR8','2020-01-02','2020-01-02',NULL,NULL,0.53,0.2209,0.01,1)")
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        conn.execute("UPDATE walkforward_pred SET sigma=1.0")


def test_insert_or_replace_cannot_bypass_triggers(tmp_path):
    """C1 回归：open_research 必须开 recursive_triggers=ON。

    默认 recursive_triggers=OFF 时，INSERT OR REPLACE 的冲突行删除不经过
    用户触发器，append-only/single-write 约束被静默绕过。
    """
    conn = open_research(tmp_path / "r.db")
    conn.execute("INSERT INTO walkforward_pred VALUES "
                 "('SCALE','run1','M0','2020-01-02','2020-01-02',0.01,0.5,NULL,NULL,0.01,1)")
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        conn.execute("INSERT OR REPLACE INTO walkforward_pred VALUES "
                     "('SCALE','run1','M0','2020-01-02','2020-01-02',0.9,0.5,NULL,NULL,0.01,1)")
    conn.execute("INSERT INTO verdict VALUES "
                 "('SCALE','run1','h','NO_GAIN','M2',0.01,0.0,0.02,'{}','2026-12-13T00:00:00Z')")
    with pytest.raises(sqlite3.IntegrityError, match="single-write"):
        conn.execute("INSERT OR REPLACE INTO verdict VALUES "
                     "('SCALE','run1','h','GAIN','M2',0.01,0.0,0.02,'{}','2026-12-13T00:00:00Z')")
