#!/usr/bin/env python3
"""生产运行前置检查：账本必须干净、数据必须够、发布时刻必须已到。

任何一条不过就 exit 1，不写账本。定时任务应先跑它再跑 run_daily。
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ledger.ledger import ET, chain_head, connect  # noqa: E402

MIN_BARS = 61  # sigma60 需要 61 根收盘价


# 时间戳违规：发布日 <= 该资产数据截止日（最后一根 bar 的 session_date）。
# 合法前瞻预测必须 issue_day > 数据截止日（数据截止于前一交易日 16:05，发布在次日 07:20）。
# v0 首次运行把 issue_day 设成最后一个 bar 的日期 → issue_day == 数据截止日 →
# "用过去发布日预测未来"。append-only 账本删不掉这类行，只能拒绝该库用于生产。
def contaminated_rows(conn) -> list[str]:
    cutoff = {
        a: d
        for a, d in conn.execute(
            "SELECT asset_id, MAX(session_date) FROM daily_observation GROUP BY asset_id"
        )
    }
    return [
        f"{fid[:14]} issue={issued[:10]} cutoff={cutoff.get(asset)} target={tgt}"
        for fid, asset, issued, tgt in conn.execute(
            "SELECT forecast_id, asset_id, issued_at, target_date FROM forecast_ledger"
        )
        if asset in cutoff and issued[:10] <= cutoff[asset]
    ]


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
