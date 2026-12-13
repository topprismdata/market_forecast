#!/usr/bin/env python3
"""v0 每日预测：SPY，α=0 预注册常数，σ=60 日滚动标准差（ddof=1）。

口径（计划 §5）：
  p_up = Φ(α·r_{T-1} / σ̂_60)
  μ, σ = clip(α·r_{T-1}, ±1%), σ̂_60
  q    = 正态分位数(μ, σ)

α=0 是预注册候选之一，含义明确：无方向信号，p_up=0.5，区间只表达波动。
这不是缺陷，是 v0 的诚实基线——它必须被记录，才能证明后续模型是否真的更好。

语义：issue_day 必须是**已到达的发布日**（其 07:20 ET 已过去，且输入只用 issue_day 前一交易日收盘）。
对未来的发布日算出的预测是 DEMO，不得写入 forecast_ledger。

用法：python3 tools/run_daily.py <db> [asset] [issue_date] [--demo]
"""
from __future__ import annotations

import statistics
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from statistics import NormalDist

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ledger.ledger import (  # noqa: E402
    ET, Forecast, connect, horizon_h, insert_forecast,
)

ALPHA = 0.0            # 预注册常数（候选 {−0.1, 0, +0.1} 中的一个，训练期外选定）
SIGMA_WINDOW = 60
CLIP = 0.01
QUANTILES = (0.10, 0.25, 0.50, 0.75, 0.90)
PROTOCOL_HASH = "v0-alpha0-sigma60-clip1pct"
ND = NormalDist()


def last_bars(conn, asset, n):
    rows = conn.execute(
        "SELECT session_date, c FROM daily_observation WHERE asset_id=? ORDER BY session_date DESC LIMIT ?",
        (asset, n + 1),
    ).fetchall()
    return rows[::-1]


def build(conn, asset: str, issue_day: str) -> list[Forecast]:
    rows = last_bars(conn, asset, SIGMA_WINDOW)
    closes = [r[1] for r in rows]
    rets = [closes[i] / closes[i - 1] - 1 for i in range(1, len(closes))]
    sigma = statistics.stdev(rets[-SIGMA_WINDOW:])
    r_prev = rets[-1]
    mu = max(-CLIP, min(CLIP, ALPHA * r_prev))
    p_up = ND.cdf(ALPHA * r_prev / sigma)
    qs = tuple(round(mu + sigma * ND.inv_cdf(t), 6) for t in QUANTILES)

    issued = f"{issue_day}T07:20:00-05:00"  # 必须在 07:25 截点之前
    input_hash = f"sigma60={sigma:.8f};r_prev={r_prev:.8f};last_session={rows[-1][0]}"
    # 到期日：issue_day 之后第 h 个**真实交易日**。v0 用 NYSE 假日表（2026–2028）推导，
    # 不用"已落库序列第 h 条"——那样缺一天就会被当作靶目，把缺口藏进 target_date。
    from ledger.calendar import nyse_sessions
    start = (date.fromisoformat(issue_day).fromordinal(
        date.fromisoformat(issue_day).toordinal() + 1)).isoformat()
    out = []
    for hid in ("H_CLOSE_1", "H_CLOSE_5", "H_CLOSE_10", "H_CLOSE_21"):
        h = horizon_h(hid)
        span_end = (date.fromisoformat(start).fromordinal(
            date.fromisoformat(start).toordinal() + 6 * h + 30)).isoformat()
        sessions = nyse_sessions(asset, start, span_end)
        if len(sessions) < h:
            raise SystemExit(f"{hid}: calendar cannot resolve target beyond {span_end}")
        target = sessions[h - 1]
        out.append(Forecast(
            asset_id=asset, layer="MACRO", horizon_id=hid, target_date=target,
            batch_id=f"DAILY-{issue_day}-0720-ET", forecast_family="DAILY_PRE",
            model_id="v0-alpha0", issued_at=issued, p_up=round(p_up, 6),
            quantiles=qs, model_hash=f"alpha={ALPHA};window={SIGMA_WINDOW};clip={CLIP}",
            protocol_hash=PROTOCOL_HASH, input_hash=input_hash, is_production=1,
        ))
    return out


def main(argv):
    db = argv[1] if len(argv) > 1 else "ledger.db"
    asset = argv[2] if len(argv) > 2 else "SPY"
    conn = connect(db)
    last = conn.execute(
        "SELECT MAX(session_date) FROM daily_observation WHERE asset_id=?", (asset,)
    ).fetchone()[0]
    demo = "--demo" in argv
    issue_day = next((a for a in argv[3:] if not a.startswith("--")), last)
    issued_dt = datetime.fromisoformat(f"{issue_day}T07:20:00-05:00")
    if issued_dt > datetime.now(ET) and not demo:
        raise SystemExit(
            f"issue_day {issue_day} 07:20 ET 尚未到达；对未来发布日的预测是 DEMO，"
            f"加 --demo 只打印不写账本"
        )
    built = build(conn, asset, issue_day)
    if demo:
        print(f"[DEMO — 不写账本] issue_day={issue_day} 输入截止=前一交易日收盘")
        for f in built:
            print(f"{f.horizon_id:10s} target={f.target_date:10s} p_up={f.p_up:.4f} "
                  f"q10..q90={f.quantiles[0]:+.4f}..{f.quantiles[-1]:+.4f}")
        return
    for f in built:
        try:
            fid = insert_forecast(conn, f)
            print(f"{f.horizon_id:10s} target={f.target_date:10s} p_up={f.p_up:.4f} "
                  f"q10..q90={f.quantiles[0]:+.4f}..{f.quantiles[-1]:+.4f} id={fid[:14]}")
        except Exception as exc:
            print(f"{f.horizon_id:10s} REJECTED: {exc}")


if __name__ == "__main__":
    main(sys.argv)
