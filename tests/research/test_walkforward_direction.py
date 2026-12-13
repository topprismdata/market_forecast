from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests" / "research"))

from conftest import _seeded_db  # noqa: E402
from run_walkforward import run_direction  # noqa: E402
from write_prereg import build_prereg  # noqa: E402


@pytest.fixture()
def small(tmp_path):
    conn = _seeded_db(tmp_path)
    p = build_prereg(conn, "2026-12-13")
    p["windows"] = p["windows"][:2]
    return conn, p


def _reopen(tmp_path):
    from research.db import open_research
    return open_research(tmp_path / "research.db", create=False)


def test_future_prices_do_not_change_direction_predictions(tmp_path, small):
    conn, prereg = small
    run_direction(conn, prereg, "dA")
    conn.execute("UPDATE bars_raw SET c = c * 3.0 WHERE session_date >= '2026-01-01'")
    conn.commit()
    conn2 = _reopen(tmp_path)
    run_direction(conn2, prereg, "dB")

    def rows(r):
        return conn2.execute(
            "SELECT arm,target_date,p_up FROM walkforward_pred WHERE track='DIRECTION'"
            " AND run_id=? AND target_date<'2025-06-01' ORDER BY arm,target_date",
            (r,)).fetchall()

    a = rows("dA")
    assert len(a) > 0
    assert a == rows("dB")


def test_base_predicts_rolling_up_rate_not_half(tmp_path):
    conn = _seeded_db(tmp_path, drift=0.0010, vol=0.004)
    p = build_prereg(conn, "2026-12-13")
    p["windows"] = p["windows"][:1]
    run_direction(conn, p, "dC")
    ps = [r[0] for r in conn.execute(
        "SELECT p_up FROM walkforward_pred WHERE track='DIRECTION' AND arm='BASE'"
        " AND run_id='dC'")]
    assert len(ps) > 0
    assert min(ps) > 0.5          # 强上涨序列下滚动上涨比例显著高于 0.5
    assert len(set(ps)) > 1       # 不是常数


def test_only_two_arms_written(tmp_path, small):
    conn, prereg = small
    run_direction(conn, prereg, "dD")
    arms = {r[0] for r in conn.execute(
        "SELECT DISTINCT arm FROM walkforward_pred WHERE track='DIRECTION'")}
    assert arms == {"BASE", "LR8"}
    # 尺度轨的列在方向轨必须为 NULL
    assert conn.execute(
        "SELECT COUNT(*) FROM walkforward_pred WHERE track='DIRECTION'"
        " AND (sigma IS NOT NULL OR qlike IS NOT NULL OR brier IS NULL)").fetchone()[0] == 0


def test_direction_fit_recorded_per_window(tmp_path, small):
    conn, prereg = small
    run_direction(conn, prereg, "dE")
    fits = conn.execute("SELECT track, arm, window_id FROM walkforward_fit"
                        " WHERE run_id='dE'").fetchall()
    assert len(fits) == len(prereg["windows"])
    assert {(t, a) for t, a, _ in fits} == {("DIRECTION", "LR8")}
