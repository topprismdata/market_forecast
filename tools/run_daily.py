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
from datetime import date, datetime, timedelta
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


def last_bars(conn, asset, n, before: str):
    """issue_day 之前最后 n+1 根收盘（严格 session_date < issue_day，绝不碰当日）。"""
    rows = conn.execute(
        "SELECT session_date, c FROM daily_observation WHERE asset_id=? AND session_date < ?"
        " ORDER BY session_date DESC LIMIT ?",
        (asset, before, n + 1),
    ).fetchall()
    return rows[::-1]


def predict(conn, asset: str, issue_day: str) -> dict:
    """模型本体：唯一的预测路径。生产与回测都只走这里，防止两套口径漂移。"""
    rows = last_bars(conn, asset, SIGMA_WINDOW, issue_day)
    if len(rows) < SIGMA_WINDOW + 1:
        raise SystemExit(f"{asset}: issue_day={issue_day} 之前只有 {len(rows)} 根 bar，需要 {SIGMA_WINDOW + 1}")
    closes = [r[1] for r in rows]
    rets = [closes[i] / closes[i - 1] - 1 for i in range(1, len(closes))]
    sigma = statistics.stdev(rets[-SIGMA_WINDOW:])
    if sigma == 0.0:
        # 停牌/数据冻结：正态位置尺度族在该退化点无定义。不编造区间，交给调用方拒绝。
        raise SystemExit(f"{asset}: 最近 {SIGMA_WINDOW} 日收益标准差为 0，v0 对此退化情形无定义")
    r_prev = rets[-1]
    mu = max(-CLIP, min(CLIP, ALPHA * r_prev))
    return {
        "rows": rows,
        "sigma": sigma,
        "mu": mu,
        "r_prev": r_prev,
        "p_up": ND.cdf(ALPHA * r_prev / sigma),
        "quantiles": tuple(round(mu + sigma * ND.inv_cdf(t), 6) for t in QUANTILES),
    }


def build(conn, asset: str, issue_day: str) -> list[Forecast]:
    m = predict(conn, asset, issue_day)
    rows, sigma, mu, p_up, qs, r_prev = (m["rows"], m["sigma"], m["mu"], m["p_up"],
                                         m["quantiles"], m["r_prev"])

    # 夏令时由 ZoneInfo 换算：硬写 -05:00 会让 3–11 月的 07:20 ET 变成 08:20 ET 写进不可改的链
    issued = datetime.fromisoformat(f"{issue_day}T07:20:00").replace(tzinfo=ET).isoformat()
    input_hash = f"sigma60={sigma:.8f};r_prev={r_prev:.8f};last_session={rows[-1][0]}"
    # 到期日（ADR 0001 / 方案 D）：Y_{T,h} = C_{T+h-1} / C_{T-1} - 1，计划 §0 冻结公式。
    # target_date = C_{T+h-1}，即 issue_day 之后第 h-1 个交易日；h=1 时就是 issue_day 当日收盘。
    # 只用交易日历推导，不用"已落库序列第 h 条"——缺一天会被当靶目，把缺口藏进 target_date。
    from ledger.calendar import nyse_sessions
    out = []
    for hid in ("H_CLOSE_1", "H_CLOSE_5", "H_CLOSE_10", "H_CLOSE_21"):
        h = horizon_h(hid)
        span_end = (date.fromisoformat(issue_day) + timedelta(days=6 * h + 30)).isoformat()
        sessions = nyse_sessions(asset, issue_day, span_end)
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


def next_issue_day(last_bar: str) -> str:
    """数据停在 last_bar 时的最早合法发布日：其后的第一个交易日。

    写账本必须给显式 issue_day 并过 07:20 门禁；不给日期只做演示，不写库。
    """
    from ledger.calendar import nyse_sessions
    span_end = (date.fromisoformat(last_bar) + timedelta(days=12)).isoformat()
    days = nyse_sessions("", last_bar, span_end)
    if len(days) < 2:
        raise SystemExit(f"{last_bar} 之后 12 天内无交易日；请先更新行情")
    return days[1]


def main(argv):
    pos = [a for a in argv[1:] if not a.startswith("--")]
    if pos and not pos[0].endswith(".db"):
        raise SystemExit(f"参数顺序是 <db> [asset] [issue_date]；{pos[0]!r} 不是 .db 路径")
    db = pos[0] if pos else "data/ledger.db"
    asset = pos[1] if len(pos) > 1 else "SPY"
    conn = connect(db)
    last = conn.execute(
        "SELECT MAX(session_date) FROM daily_observation WHERE asset_id=?", (asset,)
    ).fetchone()[0]
    demo = "--demo" in argv
    explicit = pos[2] if len(pos) > 2 else None
    issue_day = explicit or next_issue_day(last)
    now = datetime.now(ET)
    issued_dt = datetime.fromisoformat(f"{issue_day}T07:20:00").replace(tzinfo=ET)
    if issued_dt > now and not demo and explicit:
        raise SystemExit(
            f"issue_day {issue_day} 07:20 ET 尚未到达；对未来发布日的预测是 DEMO，"
            f"加 --demo 只打印不写账本"
        )
    built = build(conn, asset, issue_day)
    if demo or not explicit:
        why = "--demo" if demo else "未指定发布日"
        print(f"[DEMO — 不写账本 ({why})] issue_day={issue_day} 输入截止=前一交易日收盘")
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
