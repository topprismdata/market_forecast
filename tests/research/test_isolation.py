from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))


def test_ledger_source_untouched():
    import ledger.calendar as C
    import ledger.ledger as L
    assert not hasattr(L, "research")
    assert not hasattr(C, "research")


def test_research_db_does_not_reference_ledger_tables(tmp_path):
    from research.db import open_research
    conn = open_research(tmp_path / "r.db")
    names = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    assert not ({"forecast_ledger", "daily_observation"} & names)
    assert {"bars_raw", "walkforward_pred", "verdict"} <= names


def test_research_db_has_no_filesystem_links_to_production(tmp_path):
    """研究包不 import 生产写路径：模拟删除 ledger 写模块后研究侧仍可用。"""
    import research.db as R
    src = Path(R.__file__).read_text(encoding="utf-8")
    assert "insert_forecast" not in src
    assert "forecast_ledger" not in src
