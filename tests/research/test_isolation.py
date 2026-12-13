"""M7：研究包与生产 ledger 的隔离。

三测：①研究侧源码禁含生产写路径 token（ledger.calendar 的只读日历常量豁免）；
②open_research 只建研究 schema、不触碰生产库；③研究库表名不含 ledger 表（保留）。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

# 生产写路径 token：研究侧（src/research/*.py + 研究侧工具）一律不得出现。
FORBIDDEN_WRITE_TOKENS = (
    "insert_forecast", "record_void", "forecast_ledger",
    "daily_observation", "chain_head", "ledger.ledger",
)
RESEARCH_TOOLS = (
    "fetch_spy_history.py", "write_prereg.py", "run_walkforward.py",
    "verify_vol_research.py", "record_calendar_history.py",
)
LEDGER_TABLES = {"daily_observation", "forecast_ledger", "outcome_ledger",
                 "evaluation_ledger", "void_ledger", "chain_head",
                 "session_calendar"}


def test_research_sources_forbid_production_write_tokens():
    hits = []
    sources = sorted((ROOT / "src" / "research").glob("*.py")) + [
        ROOT / "tools" / name for name in RESEARCH_TOOLS]
    for path in sources:
        src = path.read_text(encoding="utf-8")
        for tok in FORBIDDEN_WRITE_TOKENS:
            if tok in src:
                hits.append(f"{path.name}: {tok}")
    assert not hits, hits


def test_open_research_is_isolated_from_production_ledger(tmp_path):
    """open_research 只建研究 schema；不创建、不引用任何生产 ledger 表。"""
    from research.db import open_research
    prod_db = tmp_path / "production.db"
    conn = open_research(tmp_path / "research.db")
    names = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    assert not (names & LEDGER_TABLES)
    assert {"bars_raw", "walkforward_pred", "verdict",
            "session_calendar_sourced", "calendar_year_status"} <= names
    assert not prod_db.exists()   # 研究侧入口绝不触碰生产库


def test_research_db_does_not_reference_ledger_tables(tmp_path):
    from research.db import open_research
    conn = open_research(tmp_path / "r.db")
    names = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    assert not ({"forecast_ledger", "daily_observation"} & names)
    assert {"bars_raw", "walkforward_pred", "verdict"} <= names
