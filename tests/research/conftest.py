"""研究测试共享 fixture（Task 1 建立，Task 3 后改用官方日历会话）。

会话来源：`research.nyse_hist.sessions_for_year`（官方快照转录，2011–2026 全部
OFFICIAL），截取 payload 的真实跨度 2011-12-12..2026-12-11（3,772 个会话）。
价格是固定种子的随机游走——只有日期是官方的，收益不是市场数据。
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from research.db import open_research  # noqa: E402
from research.nyse_hist import sessions_for_year  # noqa: E402

SPAN_START, SPAN_END = "2011-12-12", "2026-12-11"
N_FULL = 3772


def official_sessions() -> list[str]:
    out: list[str] = []
    for y in range(2011, 2027):
        out.extend(sessions_for_year(y) or ())
    return [d for d in out if SPAN_START <= d <= SPAN_END]


def _seeded_db(tmp_path, n: int = N_FULL, *, drift: float = 3e-4, vol: float = 0.01):
    """合成研究库：官方会话（取前 n 个）+ 固定种子随机游走价格。

    同时播种日历证据链：session_calendar_sourced 全量 2011–2026（不截 SPAN）
    + calendar_year_status 全 OFFICIAL，使日历闸与年份推导在测试里有完整证据。
    """
    conn = open_research(tmp_path / "research.db")
    sessions = official_sessions()[:n]
    assert len(sessions) == n, (len(sessions), n)
    rng = np.random.default_rng(20261213)
    close = 124.21 * np.exp(np.cumsum(rng.normal(drift, vol, n)))
    # available_at 固定 -05:00：只有日期参与逻辑，偏移不影响测试。
    rows = [("SPY", s, float(c * 0.9995), float(c * 1.003), float(c * 0.997),
             float(c), 1.0e9, "0" * 64, "2026-12-13T00:00:00Z",
             f"{s}T16:05:00-05:00") for s, c in zip(sessions, close)]
    conn.executemany("INSERT INTO bars_raw VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
    src = "tests/research/conftest.py"
    cal_rows = [("SPY", s, y, src, "20261213000000", "0" * 64)
                for y in range(2011, 2027) for s in sessions_for_year(y) or ()]
    conn.executemany("INSERT INTO session_calendar_sourced VALUES (?,?,?,?,?,?)",
                     cal_rows)
    conn.executemany("INSERT INTO calendar_year_status VALUES (?,?,?,?,?)",
                     [(y, "OFFICIAL", src, "0" * 64, "synthetic fixture")
                      for y in range(2011, 2027)])
    conn.commit()
    return conn
