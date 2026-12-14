#!/usr/bin/env python3
"""收盘后核对信念层记录里 check="manual" 的位点（P4 板块 RS / P5 个股阈值 / P6 事件方向）。

只读：不写 research.db、不改记录。判据文本取自记录的 predicates（收盘前已冻结），
本脚本只负责取数、按冻结规则给判定；P6 的「财报内容」含义仍须人工判断。

用法：
    python3 tools/score_manual_predicates.py --record <belief-record.json>
    python3 tools/score_manual_predicates.py --record <...> --only P5
"""
from __future__ import annotations

import argparse
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
ET = ZoneInfo("America/New_York")
CLOSE_CUTOFF = (16, 5)   # 收盘后 5 分钟，与 bars_raw 的 available_at 同口径
YAHOO = ("https://query1.finance.yahoo.com/v8/finance/chart/{t}"
         "?range=10d&interval=1d")

# P4 判据所指的「11 个 GICS 一级板块」SPDR。
SECTOR_ETFS = {
    "XLB": "Materials",
    "XLC": "Communication Services",
    "XLE": "Energy",
    "XLF": "Financials",
    "XLI": "Industrials",
    "XLK": "Technology",
    "XLP": "Consumer Staples",
    "XLY": "Consumer Discretionary",
    "XLV": "Health Care",
    "XLU": "Utilities",
    "XLRE": "Real Estate",
}

# 规则文本里的非 ticker 噪声词（避免把 PASS/GICS/ETF 当成标的）。
_STOP = {"PASS", "FAIL", "GICS", "ETF", "RS", "ET", "MACD", "RPO", "EPS"}


def _get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def closes(ticker: str) -> dict[str, float]:
    """ticker -> {ISO 日: 收盘价}。日线 timestamp 按 UTC 日归集（与 SPY 轨同口径）。"""
    d = _get(YAHOO.format(t=ticker))
    res = (d.get("chart") or {}).get("result")
    if not res:
        raise SystemExit(f"{ticker}: yahoo 无 result")
    r = res[0]
    ts = r.get("timestamp") or []
    quote = (r.get("indicators") or {}).get("quote") or [{}]
    cl = quote[0].get("close") or []
    out: dict[str, float] = {}
    for t, c in zip(ts, cl):
        if c is None:
            continue
        day = datetime.fromtimestamp(int(t), tz=timezone.utc).date().isoformat()
        out[day] = float(c)
    return out


def _session_closed(target_date: str, now: datetime | None = None) -> bool:
    """目标会话是否已收盘（>= 16:05 ET）。

    Yahoo 的日线在盘中会返回**当日未完成 bar**；若不拦，盘中跑就会拿非最终价
    去判 P4/P5，正是 §9.0 记的「盘中 bar 当收盘」陷阱。
    """
    hh, mm = CLOSE_CUTOFF
    cutoff = datetime.fromisoformat(target_date).replace(
        hour=hh, minute=mm, tzinfo=ET)
    return (now if now is not None else datetime.now(ET)) >= cutoff


def _ticker_in(rule: str) -> str | None:
    """从冻结规则文本里取标的代码（跳过噪声词）。"""
    for tok in re.findall(r"\b[A-Z]{2,5}\b", rule):
        if tok not in _STOP:
            return tok
    return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--record", required=True, help="信念层记录 JSON")
    ap.add_argument("--only", default=None, help="只跑指定位点 id，逗号分隔")
    args = ap.parse_args(argv)

    rec = json.loads(Path(args.record).read_text(encoding="utf-8"))
    base, target = rec["base_date"], rec["target_date"]
    if not _session_closed(target):
        hh, mm = CLOSE_CUTOFF
        raise SystemExit(
            f"{target} 尚未收盘（判分需 >= {target} {hh:02d}:{mm:02d} ET）；"
            "盘中价不是收盘价，拒绝判分")
    preds = [p for p in rec.get("predicates", []) if p["check"] == "manual"]
    if args.only:
        want = {s.strip() for s in args.only.split(",")}
        preds = [p for p in preds if p["id"] in want]
    if not preds:
        raise SystemExit("记录里没有 check=manual 的位点")

    print(f"record   : {rec['record_id']}  status={rec['status']}")
    print(f"base     : {base}")
    print(f"target   : {target}")

    cache: dict[str, dict[str, float]] = {}

    def series(t: str) -> dict[str, float]:
        if t not in cache:
            cache[t] = closes(t)
        return cache[t]

    def need(t: str) -> tuple[float, float]:
        s = series(t)
        if base not in s or target not in s:
            raise SystemExit(f"{t}: 缺 {base} 或 {target} 收盘（收盘后才有）")
        return s[base], s[target]

    for p in preds:
        pid, rule = p["id"], p.get("rule", "")
        print(f"\n{pid} [{p['layer']}] {p['claim']}")
        print(f"     rule: {rule}")

        if pid == "P4":
            top = _ticker_in(rule)
            if top not in SECTOR_ETFS:
                raise SystemExit(f"P4: 规则标的 {top!r} 不在 11 板块表内")
            rets = {t: (need(t)[1] / need(t)[0] - 1.0) for t in SECTOR_ETFS}
            ranked = sorted(rets.items(), key=lambda kv: -kv[1])
            for i, (t, r) in enumerate(ranked, 1):
                mark = "  <-- 规则标的" if t == top else ""
                print(f"     {i:>2}. {t:<5} {SECTOR_ETFS[t]:<24} {r * 100:+6.2f}%{mark}")
            ok = ranked[0][0] == top
            print(f"     => {'PASS' if ok else 'FAIL'}  {top} 是否排第 1：{'是' if ok else '否'}")

        elif pid == "P5":
            m = re.search(r">=\s*([0-9]+(?:\.[0-9]+)?)", rule)
            if not m:
                raise SystemExit(f"P5: 无法从规则解析阈值：{rule}")
            thr = float(m.group(1))
            t = _ticker_in(rule)
            if not t:
                raise SystemExit(f"P5: 无法从规则解析标的：{rule}")
            _, c = need(t)
            ok = c >= thr
            print(f"     {t} {target} 收盘 = {c:.2f}    冻结阈值 >= {thr:.2f}")
            print(f"     => {'PASS' if ok else 'FAIL'}")

        elif pid == "P6":
            t = _ticker_in(rule)
            if not t:
                raise SystemExit(f"P6: 无法从规则解析标的：{rule}")
            b, c = need(t)
            print(f"     {t} {base}->{target}: {b:.2f} -> {c:.2f}  ({(c / b - 1.0) * 100:+.2f}%)")
            print("     => 需人工：『财报后首个交易日』与财报内容含义由人判断，本脚本不给 PASS/FAIL")

        else:
            print(f"     => 未实现的 manual 位点：{pid}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())