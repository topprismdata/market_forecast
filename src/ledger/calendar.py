"""DERIVED 级 NYSE 交易日历：工作日减去 NYSE 休市日。

假日表逐条抄自 docs/research/nyse/README.md（官方快照：2026–2028 为 2026-12-13 直取，
2024/2025 为两份 Wayback 抓取的同页快照，sha256 见该 README）。覆盖 2024–2028。
刻意硬编码而不按「第 N 个周一」等规则生成：观察日移动规则（如元旦/独立日/圣诞的
observed 移位）用规则生成容易出错，且快照明令表外年份禁止外推。
表外年份一律抛 LedgerError("calendar out of range")。
"""
from __future__ import annotations

import datetime as dt

from ledger.ledger import LedgerError

# 逐条摘录自 docs/research/nyse/README.md 的休市日表（2024–2025 与 2026–2028 两节）。
# 2028 年元旦为「—」，不设休市日，故不在表内。
NYSE_HOLIDAYS: dict[int, frozenset[str]] = {
    # 2024/2025 逐条摘录自 README 的「2024–2025 休市日」表；两份 Wayback 官方快照
    # （2024-06-03 / 2025-03-05 抓取的 nyse.com/markets/hours-calendars）对全部行一致。
    2024: frozenset({
        "2024-01-01",  # New Year's Day (Mon)
        "2024-01-15",  # MLK Day (Mon)
        "2024-02-19",  # Washington's Birthday (Mon)
        "2024-03-29",  # Good Friday (Fri)
        "2024-05-27",  # Memorial Day (Mon)
        "2024-06-19",  # Juneteenth (Wed)
        "2024-07-04",  # Independence Day (Thu)
        "2024-09-02",  # Labor Day (Mon)
        "2024-11-28",  # Thanksgiving (Thu)
        "2024-12-25",  # Christmas (Wed)
    }),
    2025: frozenset({
        "2025-01-01",  # New Year's Day (Wed)
        # 全国哀悼日（Jimmy Carter）：滚动假日表不含这一次性休市，
        # 来源 docs/research/nyse/ice-pr-jan9-2025-closure.html（ICE 2024-12-30 新闻稿快照）。
        # 漏掉它会让 2025 多出一个不存在的交易日（库里 250 根 bar 反证）。
        "2025-01-09",
        "2025-01-20",  # MLK Day (Mon)
        "2025-02-17",  # Washington's Birthday (Mon)
        "2025-04-18",  # Good Friday (Fri)
        "2025-05-26",  # Memorial Day (Mon)
        "2025-06-19",  # Juneteenth (Thu)
        "2025-07-04",  # Independence Day (Fri)
        "2025-09-01",  # Labor Day (Mon)
        "2025-11-27",  # Thanksgiving (Thu)
        "2025-12-25",  # Christmas (Thu)
    }),
    2026: frozenset({
        "2026-01-01",  # New Year's Day (Thu)
        "2026-01-19",  # MLK Day (Mon)
        "2026-02-16",  # Washington's Birthday (Mon)
        "2026-04-03",  # Good Friday (Fri)
        "2026-05-25",  # Memorial Day (Mon)
        "2026-06-19",  # Juneteenth (Fri)
        "2026-07-03",  # Independence Day (Fri, observed)
        "2026-09-07",  # Labor Day (Mon)
        "2026-11-26",  # Thanksgiving (Thu)
        "2026-12-25",  # Christmas (Fri)
    }),
    2027: frozenset({
        "2027-01-01",  # New Year's Day (Fri)
        "2027-01-18",  # MLK Day (Mon)
        "2027-02-15",  # Washington's Birthday (Mon)
        "2027-03-26",  # Good Friday (Fri)
        "2027-05-31",  # Memorial Day (Mon)
        "2027-06-18",  # Juneteenth (Fri, observed)
        "2027-07-05",  # Independence Day (Mon, observed)
        "2027-09-06",  # Labor Day (Mon)
        "2027-11-25",  # Thanksgiving (Thu)
        "2027-12-24",  # Christmas (Fri, observed)
    }),
    2028: frozenset({
        # 注意：2028 元旦不休市（快照原文「—」）
        "2028-01-17",  # MLK Day (Mon)
        "2028-02-21",  # Washington's Birthday (Mon)
        "2028-04-14",  # Good Friday (Fri)
        "2028-05-29",  # Memorial Day (Mon)
        "2028-06-19",  # Juneteenth (Mon)
        "2028-07-04",  # Independence Day (Tue)
        "2028-09-04",  # Labor Day (Mon)
        "2028-11-23",  # Thanksgiving (Thu)
        "2028-12-25",  # Christmas (Mon)
    }),
}

TABLE_START = min(NYSE_HOLIDAYS)  # 2024
TABLE_END = max(NYSE_HOLIDAYS)    # 2028


def nyse_sessions(asset_id_unused: str, start: str, end: str) -> list[str]:
    """[start, end] 闭区间内的交易日：工作日减去 NYSE 休市日。

    asset_id_unused：仅为与其他日历函数保持接口对称；休市表是交易所级的。
    任一年份落在 2024–2028 之外即抛 LedgerError("calendar out of range")，禁止外推。
    """
    d = dt.date.fromisoformat(start)
    last = dt.date.fromisoformat(end)
    if d > last:
        return []
    out: list[str] = []
    while d <= last:
        holidays = NYSE_HOLIDAYS.get(d.year)
        if holidays is None:
            raise LedgerError("calendar out of range")
        if d.weekday() < 5 and d.isoformat() not in holidays:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out
