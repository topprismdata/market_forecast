"""研究测试共享 fixture（Task 1 建立，Task 6/7/8 复用）。

NOTE：src/research/nyse_hist.py（sessions_for_year）要到 Task 3 才存在；
在那之前，这里的合成会话用「工作日 − 少量固定美国假日」生成，
不导入 nyse_hist。假日集只用于合成数据，不是官方日历。
"""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from research.db import open_research  # noqa: E402

# 合成会话用的小型固定假日集（仅覆盖样例年份，非官方取证）。
_HOLIDAYS = frozenset({
    date(2012, 1, 2), date(2012, 7, 4), date(2012, 11, 29), date(2012, 12, 25),
    date(2013, 1, 1), date(2013, 7, 4), date(2013, 11, 28), date(2013, 12, 25),
})


def _seeded_db(tmp_path, n: int = 3772):
    """合成研究库：自 2011-12-13 起 n 个交易日（工作日−固定假日），
    价格为固定种子随机游走。供 Task 6/7/8 复用，避免每个测试自建。"""
    conn = open_research(tmp_path / "research.db")
    sessions, d = [], date(2011, 12, 13)
    while len(sessions) < n:
        if d.weekday() < 5 and d not in _HOLIDAYS:
            sessions.append(d.isoformat())
        d += timedelta(days=1)
    rng = np.random.default_rng(20261213)
    close = 124.21 * np.exp(np.cumsum(rng.normal(3e-4, 0.01, n)))
    # 合成 fixture：available_at 固定用 -05:00（真实逐日 ET 偏移由导入器负责）。
    rows = [("SPY", s, float(c * 0.9995), float(c * 1.003), float(c * 0.997),
             float(c), 1.0e9, "0" * 64, "2026-12-13T00:00:00Z",
             f"{s}T16:05:00-05:00") for s, c in zip(sessions, close)]
    conn.executemany("INSERT INTO bars_raw VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
    conn.commit()
    return conn
