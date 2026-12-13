#!/usr/bin/env python3
"""从 Yahoo chart API 拉 SPY 日线，写入 ledger 的 daily_observation。

冻结口径：
- 时间戳按交易所时区（America/New_York）转本地日期，不是 UTC 日期。
- available_at 取该日收盘后 16:05 ET（数据在该时点起真实可得）。
- 只写 OHLC 齐全的 bar；缺失 bar 不填充。
- 数据来源与抓取时刻写入 source_snapshot_hash（内容哈希）。
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ledger.ledger import connect, calendar_coverage  # noqa: E402

ET = ZoneInfo("America/New_York")
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range={rng}&interval=1d"


def fetch(sym: str, rng: str = "2y") -> dict:
    req = urllib.request.Request(YAHOO.format(sym=sym, rng=rng), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as f:
        return json.load(f)


def bars(payload: dict) -> list[tuple[str, float, float, float, float]]:
    r = payload["chart"]["result"][0]
    out = []
    for i, ts in enumerate(r["timestamp"]):
        q = r["indicators"]["quote"][0]
        o, h, l, c = q["open"][i], q["high"][i], q["low"][i], q["close"][i]
        if None in (o, h, l, c):
            continue
        day = dt.datetime.fromtimestamp(ts, dt.UTC).astimezone(ET).date().isoformat()
        out.append((day, o, h, l, c))
    return out


def seed(db: str, sym: str = "SPY", rng: str = "2y") -> int:
    payload = fetch(sym, rng)
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]
    conn = connect(db)
    n = 0
    for day, o, h, l, c in bars(payload):
        avail = f"{day}T16:05:00-05:00"
        conn.execute(
            "INSERT OR REPLACE INTO daily_observation VALUES (?,?,?,?,?,?,?,?)",
            (sym, day, o, h, l, c, digest, avail),
        )
        n += 1
    conn.commit()
    print(f"{sym}: {n} bars, snapshot={digest}, coverage={calendar_coverage(conn, sym)}")
    return n


if __name__ == "__main__":
    seed(sys.argv[1] if len(sys.argv) > 1 else "ledger.db",
         sys.argv[2] if len(sys.argv) > 2 else "SPY",
         sys.argv[3] if len(sys.argv) > 3 else "2y")
