#!/usr/bin/env python3
"""Task 4: 把已取证的官方 NYSE 日历逐年写入研究库并做双向交叉校验。

取证纪律（spec §4.5）：只录**实际抓取并逐行读过正文**的年份；
sessions 一律来自 research.nyse_hist.sessions_for_year（HOLIDAY_TABLE 驱动），
本脚本不派生、不补假日。source_sha256 在运行时从落盘快照文件重算，
保证库内摘要与 docs/research/nyse/ 的字节一致。

用法：
  python3 tools/record_calendar_history.py [db路径] [asset]
      默认 db=data/research.db、asset=SPY。逐年 record_calendar + cross_check_year；
      任何一年双向等号失败 → SystemExit，不写后续年份。
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from research.db import open_research  # noqa: E402
from research.nyse_hist import sessions_for_year  # noqa: E402

NYSE_DIR = ROOT / "docs" / "research" / "nyse"

# 部分年窗口（含两端）：2011 payload 自 2011-12-12 起、2026 payload 止于 2026-12-11。
# 只有这两个年加窗口——完整年若 bars 未覆盖全年属于数据缺口，等号校验应如实报出。
WINDOWS: dict[int, tuple[str, str]] = {
    2011: ("2011-12-12", "2011-12-31"),
    2026: ("2026-01-01", "2026-12-11"),
}

# 逐年取证来源（与 docs/research/nyse/history-2011-2023.md 的来源表一一对应）。
# file = 落盘快照（sha256 运行时重算）；note 写进 calendar_year_status.note。
# 2011–2013 共用 newsevents 快照（2011|2012|2013 三列表格，一次抓取三年取证）。
# 2012 的 note=SANDY_TIER_B：滚动假日表之外另有一次性休市 2012-10-29/30，
# 来源 Euronext PR（Wayback 20220816134905，Tier B，用户裁决 D7；归档待补）。
# 2018 的 note=BUSH_DEC5_TIER_A：一次性休市 2018-12-05，ICE PR PDF
# （Wayback 20251024231739，Tier A；归档待补）。
# 2024–2026 的会话来自 ledger.calendar.NYSE_HOLIDAYS（委托），source 指向其
# 取证快照本体：2024/2025 为 Wayback 快照（ts 经 CDX 核实），2026 为 2026-12-13
# 实时抓取（ts 记抓取日，非 Wayback 14 位戳）。2025 note=JAN9_MOURNING_TIER_A：
# 滚动表外另有 2025-01-09 全国哀悼日休市（ICE PR，ice-pr-jan9-2025-closure.html）。
PROVENANCE: dict[int, dict] = {
    2011: {"url": "http://www.nyse.com/about/newsevents/1176373643795.html",
           "ts": "20110628080544",
           "file": "newsevents-holidays-2011-2013-wayback-20110628080544.html",
           "note": ""},
    2012: {"url": "http://www.nyse.com/about/newsevents/1176373643795.html",
           "ts": "20110628080544",
           "file": "newsevents-holidays-2011-2013-wayback-20110628080544.html",
           "note": "SANDY_TIER_B"},
    2013: {"url": "http://www.nyse.com/about/newsevents/1176373643795.html",
           "ts": "20110628080544",
           "file": "newsevents-holidays-2011-2013-wayback-20110628080544.html",
           "note": ""},
    2014: {"url": "https://www.nyse.com/markets/hours-calendars",
           "ts": "20141124052340",
           "file": "hours-calendars-wayback-20141124052340.html",
           "note": ""},
    2015: {"url": "https://www.nyse.com/markets/hours-calendars",
           "ts": "20150412073024",
           "file": "hours-calendars-wayback-20150412073024.html",
           "note": ""},
    2016: {"url": "https://www.nyse.com/markets/hours-calendars",
           "ts": "20160605000702",
           "file": "hours-calendars-wayback-20160605000702.html",
           "note": ""},
    2017: {"url": "https://www.nyse.com/markets/hours-calendars",
           "ts": "20170802021510",
           "file": "hours-calendars-wayback-20170802021510.html",
           "note": ""},
    2018: {"url": "https://www.nyse.com/markets/hours-calendars",
           "ts": "20181003172548",
           "file": "hours-calendars-wayback-20181003172548.html",
           "note": "BUSH_DEC5_TIER_A"},
    2019: {"url": "https://www.nyse.com/markets/hours-calendars",
           "ts": "20190721110639",
           "file": "hours-calendars-wayback-20190721110639.html",
           "note": ""},
    2020: {"url": "https://www.nyse.com/markets/hours-calendars",
           "ts": "20200307132409",
           "file": "hours-calendars-wayback-20200307132409.html",
           "note": ""},
    2021: {"url": "https://www.nyse.com/markets/hours-calendars",
           "ts": "20211206135816",
           "file": "hours-calendars-wayback-20211206135816.html",
           "note": ""},
    2022: {"url": "https://www.nyse.com/markets/hours-calendars",
           "ts": "20220303220146",
           "file": "hours-calendars-wayback-20220303220146.html",
           "note": ""},
    2023: {"url": "https://www.nyse.com/markets/hours-calendars",
           "ts": "20230305220824",
           "file": "hours-calendars-wayback-20230305220824.html",
           "note": ""},
    2024: {"url": "https://www.nyse.com/markets/hours-calendars",
           "ts": "20240603141738",
           "file": "hours-calendars-wayback-20240603.html",
           "note": ""},
    2025: {"url": "https://www.nyse.com/markets/hours-calendars",
           "ts": "20250305025600",
           "file": "hours-calendars-wayback-20250305.html",
           "note": "JAN9_MOURNING_TIER_A"},
    2026: {"url": "https://www.nyse.com/markets/hours-calendars",
           "ts": "20261213",
           "file": "hours-calendars-2026-12-13.html",
           "note": "PARTIAL_YEAR"},
}


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record_calendar(conn, year: int, sessions: list[str], source_url: str,
                    capture_ts: str, sha256: str, *, asset: str = "SPY",
                    note: str = "") -> int:
    """写官方日历：session_calendar_sourced 逐会话一行 + calendar_year_status 一行。

    幂等：会话行按 (asset_id, session_date, source_url) INSERT OR REPLACE；
    年度状态按 year 主键替换。返回**新增**会话行数。
    """
    existing = {r[0] for r in conn.execute(
        "SELECT session_date FROM session_calendar_sourced "
        "WHERE asset_id=? AND year=? AND source_url=?", (asset, year, source_url))}
    new = [s for s in sessions if s not in existing]
    conn.executemany(
        "INSERT OR REPLACE INTO session_calendar_sourced "
        "(asset_id, session_date, year, source_url, source_capture_ts, source_sha256) "
        "VALUES (?,?,?,?,?,?)",
        [(asset, s, year, source_url, capture_ts, sha256) for s in new])
    conn.execute(
        "INSERT OR REPLACE INTO calendar_year_status "
        "(year, status, source_url, source_sha256, note) VALUES (?,?,?,?,?)",
        (year, "OFFICIAL", source_url, sha256, note))
    conn.commit()
    return len(new)


def cross_check_year(conn, year: int, *, asset: str = "SPY",
                     window: tuple[str, str] | None = None) -> None:
    """该年 bars_raw 会话集与 session_calendar_sourced 会话集**双向等号**校验。

    window=(lo, hi)（含两端）把日历侧限制到窗口内日期，仅供部分年
    （2011 前导、2026 尾随）使用；bars 侧天然落在该年内。完整年不得加窗口。
    不等 → 打印两侧差集并 SystemExit（消息含「不等」与 mismatch）。
    """
    cal = {r[0] for r in conn.execute(
        "SELECT DISTINCT session_date FROM session_calendar_sourced "
        "WHERE asset_id=? AND year=?", (asset, year))}
    if window is not None:
        lo, hi = window
        cal = {d for d in cal if lo <= d <= hi}
    bars = {r[0] for r in conn.execute(
        "SELECT session_date FROM bars_raw "
        "WHERE asset_id=? AND session_date LIKE ?", (asset, f"{year}-%"))}
    extra = bars - cal        # 幽灵交易日：库里有、日历没有
    missing = cal - bars      # 日历多出的日子（或库内真缺口）
    if extra or missing:
        raise SystemExit(
            f"cross_check_year {year} {asset}: sessions 与 bars 不等 (mismatch): "
            f"extra_in_bars={sorted(extra)} missing_from_bars={sorted(missing)}")


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    db = argv[0] if len(argv) > 0 else str(ROOT / "data" / "research.db")
    asset = argv[1] if len(argv) > 1 else "SPY"
    conn = open_research(db)
    for year in sorted(PROVENANCE):
        src = PROVENANCE[year]
        html = NYSE_DIR / src["file"]
        if not html.exists():
            raise SystemExit(f"{year}: 快照文件缺失 {html}（先抓取落盘再录）")
        sessions = sessions_for_year(year)
        if sessions is None:
            raise SystemExit(f"{year}: HOLIDAY_TABLE 无官方条目，拒绝录入")
        n = record_calendar(conn, year, sessions, src["url"], src["ts"],
                            _sha256_file(html), asset=asset, note=src["note"])
        win = WINDOWS.get(year)
        cross_check_year(conn, year, asset=asset, window=win)
        scope = f", window={win[0]}..{win[1]}" if win else ""
        print(f"{year}: recorded {len(sessions)} sessions ({n} new), "
              f"cross-check OK [{src['ts']}]{scope}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
