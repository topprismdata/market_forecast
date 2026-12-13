#!/usr/bin/env python3
"""生产运行前置检查：账本必须干净、数据必须够、发布时刻必须已到。

任何一条不过就 exit 1，不写账本。定时任务应先跑它再跑 run_daily。
"""
from __future__ import annotations

import sys
from datetime import datetime
import datetime as _dt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ledger.calendar import nyse_sessions  # noqa: E402
from ledger.ledger import ET, chain_head, connect  # noqa: E402

MIN_BARS = 61  # sigma60 需要 61 根收盘价


def _shift(day: str, n: int) -> str:
    """自然日平移，不吃交易日历（日历只认 2026–2028，往前找 40 天要越过它）。"""
    return (_dt.date.fromisoformat(day) + _dt.timedelta(days=n)).isoformat()


def contaminated_rows(conn) -> list[str]:
    """逐行判定：该预测是否消费了发布时还拿不到的收盘。

    合法前瞻预测只消费 issue_day 前最后一个交易日的收盘（该日 16:05 ET 可得）；发布在 07:20 ET。
    违规三种：
      1. 库里有 session_date ∈ (input_day, issue_day] 且 available_at <= issued_at 的 bar（偷看）；
      2. input_day 那根 bar 缺失；
      3. input_day 那根 available_at > issued_at（发布时还没闭市）。
    只看 (input_day, issue_day] 这段窗口——不取全局 MAX(session_date)，
    否则数据一推进，前两天合法的行全变假阳性（append-only 删不掉，等于判死整库）。
    """
    bad: list[str] = []
    ledger = conn.execute(
        "SELECT forecast_id, asset_id, issued_at FROM forecast_ledger"
    ).fetchall()
    for fid, asset, issued in ledger:
        issued_at = datetime.fromisoformat(issued)
        issue_day = issued_at.astimezone(ET).date().isoformat()
        try:
            prior = nyse_sessions(asset, _shift(issue_day, -40), issue_day)[:-1]
        except Exception as exc:  # 日历表外：不猜，报出来
            bad.append(f"{fid[:14]} issue={issued[:10]}: 日历无法判定 input day ({exc})")
            continue
        if not prior:
            bad.append(f"{fid[:14]} issue={issued[:10]}: issue_day 前无交易日")
            continue
        input_day = prior[-1]
        window = conn.execute(
            "SELECT session_date, available_at FROM daily_observation"
            " WHERE asset_id=? AND session_date >= ? AND session_date <= ?"
            " ORDER BY session_date",
            (asset, input_day, issue_day),
        ).fetchall()
        input_avail = None
        leaked = None
        for day, avail in window:
            if day == input_day:
                input_avail = avail
            elif datetime.fromisoformat(avail) <= issued_at:
                leaked = day
        if leaked is not None:
            bad.append(f"{fid[:14]} issue={issued[:10]}: 消费了 input_day={input_day} 之后的 "
                       f"{leaked} 收盘（available_at 早于发布）")
        elif input_avail is None:
            bad.append(f"{fid[:14]} issue={issued[:10]}: 缺少输入日 {input_day} 的 bar")
        elif datetime.fromisoformat(input_avail) > issued_at:
            bad.append(f"{fid[:14]} issue={issued[:10]}: 输入日 {input_day} 的 bar "
                       f"available_at={input_avail} 晚于发布")
    return bad


def check(db: str, asset: str) -> int:
    conn = connect(db)
    fails = []
    head, seq = chain_head(conn)
    rows = conn.execute("SELECT COUNT(*) FROM forecast_ledger").fetchone()[0]
    if seq != rows:
        fails.append(f"链头 seq={seq} 与行数 {rows} 不一致")
    if conn.execute(
        "SELECT 1 FROM chain_head WHERE name='forecast_ledger' AND head<>'GENESIS'"
    ).fetchone() and seq == 0:
        fails.append("链头非 GENESIS 但无行")
    bad = contaminated_rows(conn)
    if bad:
        fails.append(f"账本含 {len(bad)} 条时间戳违规行（不可删除，必须换新库）: {bad[:3]}")
    bars = conn.execute("SELECT COUNT(*) FROM daily_observation WHERE asset_id=?", (asset,)).fetchone()[0]
    if bars < MIN_BARS:
        fails.append(f"{asset} 只有 {bars} 根 bar，需要 ≥{MIN_BARS}")
    last = conn.execute(
        "SELECT MAX(session_date) FROM daily_observation WHERE asset_id=?", (asset,)
    ).fetchone()[0]
    if last is None:
        fails.append(f"{asset} 无数据")
    if fails:
        for f in fails:
            print(f"FAIL: {f}")
        return 1
    print(f"OK: {db} rows={rows} seq={seq} head={head[:12]} {asset} bars={bars} last={last}")
    return 0


if __name__ == "__main__":
    db = sys.argv[1] if len(sys.argv) > 1 else "data/ledger.db"
    asset = sys.argv[2] if len(sys.argv) > 2 else "SPY"
    sys.exit(check(db, asset))
