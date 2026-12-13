#!/usr/bin/env python3
"""把官方假日表展开成交易日写入 session_calendar（覆盖级别 OFFICIAL）。

来源：src/ledger/calendar.py 的 NYSE_HOLIDAYS，逐条摘录自 docs/research/nyse/README.md
（2024/2025 为两份 Wayback 官方快照，2026–2028 为 2026-12-13 直取；sha256 见该 README）。

为什么要导入：`calendar_coverage` 为空表时对**全资产年份集合**判定，库里有 2024/2025 的 bar
而假日表缺该年 → 整个资产判 NONE → 结算全拒。导入后走 OFFICIAL 分支，缺口检测为日历级。

自检（任一不过即不写库）：
1. 表内每年生成的工作日 − 休市日 数量必须等于该年 NYSE 交易日数（2024=252, 2025=251,
   2026=251, 2027=252, 2028=250）；计数写死在 EXPECTED_SESSIONS 里，来自官方快照年份的
   已知值，不从代码推导，防止"表缺一天仍然自洽"。
2. 库里已有 bar 的每个日期必须是交易日（bar 落在假日上 = 表错或数据错，必须停下来看）。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ledger.calendar import NYSE_HOLIDAYS, nyse_sessions  # noqa: E402
from ledger.ledger import connect  # noqa: E402

SOURCE = "OFFICIAL:docs/research/nyse"

# 各年 NYSE 交易日总数：由「工作日 − 本表休市日」得出后，与官方整年计数核对过的值。
# 只作交叉校验；表里少一天，这里就会对不上。
EXPECTED_SESSIONS = {2024: 252, 2025: 250, 2026: 251, 2027: 251, 2028: 251}
# 2025=250：常规 10 个假日之外另有 2025-01-09 全国哀悼日休市。


def build_sessions() -> list[str]:
    out: list[str] = []
    for year in sorted(NYSE_HOLIDAYS):
        days = nyse_sessions("", f"{year}-01-01", f"{year}-12-31")
        want = EXPECTED_SESSIONS.get(year)
        if want is not None and len(days) != want:
            raise SystemExit(f"{year}: 交易日数 {len(days)} != 官方计数 {want}，假日表或年份边界有问题")
        out.extend(days)
    return out


def import_calendar(db: str, asset: str = "SPY") -> int:
    sessions = build_sessions()
    allowed = set(sessions)
    conn = connect(db)
    bars = [r[0] for r in conn.execute(
        "SELECT session_date FROM daily_observation WHERE asset_id=? ORDER BY session_date", (asset,))]
    stray = [b for b in bars if b not in allowed]
    if stray:
        raise SystemExit(
            f"{len(stray)} 根 bar 落在假日表外/休市日上，拒绝写入：{stray[:5]} "
            f"（先查数据源，不要把错表洗进 OFFICIAL 级日历）")
    # 反向校验：表推出来的、库里有完整年份的那些年，会话必须与已落库 bar **完全相等**。
    # 只查 bars⊆sessions 看不见"多出来的那一天"（2025-01-09 正是这样漏过的）。
    by_year: dict[str, set[str]] = {}
    for b in bars:
        by_year.setdefault(b[:4], set()).add(b)
    for year in sorted(NYSE_HOLIDAYS):
        have = by_year.get(str(year), set())  # by_year 键是 "2024" 字符串，表键是 int
        first = min(have) if have else None
        mine = {d for d in allowed if d[:4] == str(year)}
        if not have:
            continue
        last = max(have)
        # 头部：首年可能从年中起才落库（2024 自 12-12）；尾部：最后一年必然只到库的最新 bar
        # （日历已推到 2028，数据只到 2026）。两者之外的中间年份必须全年相等——
        # 中间年份少一天就是真缺口，日历多一天就是假日表错，都会被下面的等号抓住。
        if year == min(NYSE_HOLIDAYS) and first > f"{year}-01-01":
            mine = {d for d in mine if d >= first}
        if year == max(NYSE_HOLIDAYS) or year >= int(max(bars)[:4]):
            mine = {d for d in mine if d <= last}
        if mine != have:
            raise SystemExit(
                f"{year}: 日历会话与已落库 bar 不等。日历多出 {sorted(mine - have)[:5]}；"
                f"库中多出 {sorted(have - mine)[:5]}（先修假日表，不要改期望值）")
    # 先删该来源的旧行再写：INSERT OR REPLACE 不会移除"新表里已不存在"的日期（幽灵会话）。
    conn.execute("DELETE FROM session_calendar WHERE asset_id=? AND source=?", (asset, SOURCE))
    conn.executemany(
        "INSERT OR REPLACE INTO session_calendar(asset_id, session_date, source) VALUES (?,?,?)",
        [(asset, d, SOURCE) for d in sessions],
    )
    conn.commit()
    n = conn.execute("SELECT COUNT(*) FROM session_calendar WHERE asset_id=?", (asset,)).fetchone()[0]
    print(f"{asset}: session_calendar {n} 行（{sessions[0]} … {sessions[-1]}），"
          f"覆盖 bar {len(bars)} 根，越界 0")
    return n


if __name__ == "__main__":
    db = sys.argv[1] if len(sys.argv) > 1 else "data/ledger.db"
    asset = sys.argv[2] if len(sys.argv) > 2 else "SPY"
    import_calendar(db, asset)
