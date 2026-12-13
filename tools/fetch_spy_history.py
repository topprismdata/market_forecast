#!/usr/bin/env python3
"""SPY 15 年日线 payload 拉取与规范化导入（research 轨，spec §3.2）。

冻结口径：
- 价格基准只用 Yahoo quote.close（raw close），**绝不**用 adjclose。
- 会话日期按 America/New_York 本地日期（UTC 时间戳转 ET 后取 date）。
- OHLC 任一为 None 的 bar 跳过并计数，不填充。
- available_at = 当日 ET 16:05，带当日真实 DST 偏移（zoneinfo，无 pytz）。
- import_bars 幂等：同 payload_sha256 已存在 → 0 行新增；
  不同 sha → RuntimeError（15 年历史被新快照重写会破坏可复算，宁可拒绝）。

用法：
  python3 tools/fetch_spy_history.py --save-only
      只落盘 payload 到 data/ 并打印 bars/sha/跨度；不建库、不导入。
      （导入是 Task 4/6 之后的显式步骤；本脚本默认模式才会写 data/research.db。）
  python3 tools/fetch_spy_history.py --from-file data/SPY_15y_YYYYMMDD.json
      离线导入：使用已落盘 payload（fetched_at 取 meta.regularMarketTime，
      缺失回退文件 mtime）；不重新联网、不再落盘。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.request
from datetime import UTC, date, datetime, time as dtime, timedelta
from pathlib import Path
from typing import Callable, NamedTuple
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

ET = ZoneInfo("America/New_York")
YAHOO = ("https://query1.finance.yahoo.com/v8/finance/chart/SPY"
         "?range={range_}&interval=1d&events=div%2Csplit")


class Bar(NamedTuple):
    session_date: str   # ISO 日期（ET 本地日）
    o: float
    h: float
    l: float
    c: float
    volume: float | None


def _http_get(url: str, headers: dict) -> dict:
    """默认传输层：urlopen。测试通过 fetch(transport=...) 注入替身，永不联网。"""
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as f:
        return json.load(f)


def fetch(range_: str = "15y", transport: Callable[[str, dict], dict] | None = None) -> dict:
    """拉原始 payload。失败重试 3 次、退避 2s；chart.error 非 null 立即 RuntimeError。"""
    transport = transport or _http_get
    url = YAHOO.format(range_=range_)
    headers = {"User-Agent": "Mozilla/5.0"}
    last: Exception | None = None
    for attempt in range(3):
        try:
            payload = transport(url, headers)
        except Exception as e:  # 网络/解析类失败 → 退避重试
            last = e
            if attempt < 2:
                time.sleep(2)
                continue
            raise RuntimeError(f"fetch failed after 3 attempts: {last}") from last
        err = (payload.get("chart") or {}).get("error")
        if err is not None:
            raise RuntimeError(f"yahoo chart error: {err}")
        return payload
    raise RuntimeError("unreachable")  # 循环内必 return/raise


def payload_sha256(payload: dict) -> str:
    """整个 payload 的规范化 JSON sha256（sort_keys + 紧凑分隔符）。"""
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(canon).hexdigest()


def normalize(payload: dict) -> list[Bar]:
    """payload → Bar 列表：只取 quote（raw）OHLC，ET 本地日期；缺任一 OHLC 跳过并计数。"""
    result = payload["chart"]["result"][0]
    timestamps = result["timestamp"]
    quote = result["indicators"]["quote"][0]
    bars: list[Bar] = []
    skipped = 0
    for i, ts in enumerate(timestamps):
        o, h, l, c = quote["open"][i], quote["high"][i], quote["low"][i], quote["close"][i]
        if None in (o, h, l, c):
            skipped += 1
            continue
        day = datetime.fromtimestamp(ts, UTC).astimezone(ET).date().isoformat()
        vol = quote["volume"][i]
        bars.append(Bar(day, float(o), float(h), float(l), float(c),
                        None if vol is None else float(vol)))
    if skipped:
        print(f"normalize: skipped {skipped} bars with incomplete OHLC")
    return bars


def save_payload(payload: dict, outdir: Path) -> Path:
    """落盘原始 payload：SPY_15y_YYYYMMDD.json（当日日期），返回路径。"""
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    path = outdir / f"SPY_15y_{date.today().strftime('%Y%m%d')}.json"
    path.write_text(json.dumps(payload, sort_keys=True, separators=(",", ":")),
                    encoding="utf-8")
    return path


def _et_offset(day: str) -> str:
    """当日 ET 16:05 的真实 UTC 偏移，格式 ±HH:MM（DST 由 zoneinfo 逐日决定）。"""
    off = datetime.combine(date.fromisoformat(day), dtime(16, 5), tzinfo=ET).utcoffset()
    total = int(off.total_seconds())
    sign = "+" if total >= 0 else "-"
    total = abs(total)
    return f"{sign}{total // 3600:02d}:{(total % 3600) // 60:02d}"


def import_bars(conn, bars: list[Bar], payload_sha: str, fetched_at: str,
                asset: str = "SPY") -> int:
    """写入 bars_raw。幂等：同 sha 已存在 → 0；不同 sha → RuntimeError。"""
    existing = {r[0] for r in conn.execute("SELECT DISTINCT payload_sha256 FROM bars_raw")}
    if existing:
        if existing == {payload_sha}:
            return 0
        raise RuntimeError("payload changed: use a new research DB")
    rows = []
    for b in bars:
        avail = f"{b.session_date}T16:05:00{_et_offset(b.session_date)}"
        rows.append((asset, b.session_date, b.o, b.h, b.l, b.c, b.volume,
                     payload_sha, fetched_at, avail))
    conn.executemany("INSERT INTO bars_raw VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
    conn.commit()
    return len(rows)


def _weekday_sessions(year: int, holidays: set[str]) -> set[str]:
    d, out = date(year, 1, 1), set()
    while d.year == year:
        if d.weekday() < 5 and d.isoformat() not in holidays:
            out.add(d.isoformat())
        d += timedelta(days=1)
    return out


def check_calendar_gate(conn) -> list[str]:
    """导入后的日历闸（防 Task 3 的"已知项"被误当"全集"）。

    HOLIDAY_TABLE 来自 src/research/nyse_hist.py（Task 3 交付）：
    - 模块缺失（Task 3 未落地）→ 打印 SKIPPED，返回 []，不阻断提交。
    - 存在 → 对 bars_raw 中出现的每个年份做校验：
      年份在 WINDOWS 内（部分年，如 2011/2026）：只在 payload 实际覆盖
        窗口（含两端）内做**双向等号**；
      其余年份：全年**双向等号**（工作日 − 假日 == bars 会话集）。
      不等 → 打印差集并 SystemExit。
    """
    try:
        from research.nyse_hist import HOLIDAY_TABLE
    except ImportError:
        print("calendar gate: SKIPPED (nyse_hist not available; enforced in Task 3)")
        return []
    if str(ROOT / "tools") not in sys.path:
        sys.path.insert(0, str(ROOT / "tools"))
    from record_calendar_history import WINDOWS
    bar_years = {int(r[0][:4]) for r in
                 conn.execute("SELECT DISTINCT session_date FROM bars_raw")}
    problems: list[str] = []
    for year in sorted(HOLIDAY_TABLE):
        if year not in bar_years:
            continue  # 该年无 bar（如未来年份），无从校验
        holidays = {h.isoformat() if hasattr(h, "isoformat") else str(h)
                    for h in HOLIDAY_TABLE[year]}
        sessions = _weekday_sessions(year, holidays)
        bars = {r[0] for r in conn.execute(
            "SELECT session_date FROM bars_raw WHERE session_date LIKE ?",
            (f"{year}-%",))}
        if year in WINDOWS:
            # 部分年：只在 payload 实际覆盖窗口（含两端）内做双向等号
            lo, hi = WINDOWS[year]
            sessions = {d for d in sessions if lo <= d <= hi}
            bars = {d for d in bars if lo <= d <= hi}
        extra = bars - sessions          # 幽灵交易日（假日表缺项）
        missing = sessions - bars        # 缺 bar（真缺口或假日表多项）
        if extra or missing:
            problems.append(
                f"{year}: extra={sorted(extra)} missing={sorted(missing)}")
    if problems:
        for p in problems:
            print(f"calendar gate MISMATCH: {p}")
        raise SystemExit("calendar gate: bars_raw disagrees with HOLIDAY_TABLE")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--range", dest="range_", default="15y")
    ap.add_argument("--outdir", default=str(ROOT / "data"),
                    help="payload 落盘目录（默认 data/）")
    ap.add_argument("--db", default=str(ROOT / "data" / "research.db"),
                    help="研究库路径（仅非 --save-only 模式使用）")
    ap.add_argument("--save-only", action="store_true",
                    help="只落盘 payload，不建库、不导入")
    ap.add_argument("--from-file", metavar="PATH", default=None,
                    help="使用已落盘 payload JSON（离线；不重新联网、不再落盘）")
    args = ap.parse_args(argv)

    if args.from_file:
        src = Path(args.from_file)
        payload = json.loads(src.read_text(encoding="utf-8"))
        err = (payload.get("chart") or {}).get("error")
        if err is not None:
            raise RuntimeError(f"yahoo chart error: {err}")
        bars = normalize(payload)
        sha = payload_sha256(payload)
        meta = ((payload.get("chart") or {}).get("result") or [{}])[0].get("meta") or {}
        rmt = meta.get("regularMarketTime")
        if rmt is not None:
            fetched_at = datetime.fromtimestamp(int(rmt), UTC).isoformat()
        else:
            fetched_at = datetime.fromtimestamp(src.stat().st_mtime, UTC).isoformat()
        saved = "(--from-file: 不落盘)"
    else:
        payload = fetch(args.range_)
        bars = normalize(payload)
        sha = payload_sha256(payload)
        fetched_at = datetime.now(UTC).isoformat()
        saved = str(save_payload(payload, Path(args.outdir)))
    span = f"{bars[0].session_date}..{bars[-1].session_date}" if bars else "empty"
    print(f"SPY {args.range_} bars={len(bars)} sha256={sha} span={span} "
          f"fetched_at={fetched_at} saved={saved}")

    if args.save_only:
        return 0  # 不建库、不导入（Task 4/6 的显式步骤）

    from research.db import open_research
    conn = open_research(args.db)
    n = import_bars(conn, bars, sha, fetched_at)
    print(f"imported {n} new bars into {args.db}")
    check_calendar_gate(conn)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())