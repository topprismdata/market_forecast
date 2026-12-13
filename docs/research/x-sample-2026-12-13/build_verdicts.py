"""按 URL 生成两臂的判定表：共享 URL 继承 A 臂裁决，新帖逐条判定。

判据见 docs/research/x-sample-rubric.json（冻结）。期限必须可执行（本周/下月/Q1 前/具体到期日）。
"""
import csv, json

ROOT = "/Users/guohongbin/market_forecast/docs/research/x-sample-2026-12-13"
# URL -> (target, direction, horizon, note) | None
VERDICT = {
    # ── A 臂 20 条 ─────────────────────────────────────────────
    "Ryanbuckets777/status/2131983548840345656": ("SPY", "up", "12/18 opex", "买 12/18 到期 SPY 看涨期权"),
    "o0kingreyes0o/status/2131982131253706754": None,
    "Sri_kanthp/status/2131981865053774326": ("SPY", "down", "破 324 后", "AAPL 破位拖 SPY 下探 298/274"),
    "AnthonySandford/status/2131981188533240231": None,
    "silentmax/status/2131981101275238872": None,
    "NorthWestSasqu1/status/2131980498197201041": None,
    "iWatchUSleeeep/status/2131980426759508137": ("SPY", "down", "本周", "看跌旗形下破 + 50 周均线受阻；周度节点 698/710"),
    "IainInvests/status/2131978438118441294": None,
    "SPXplays/status/2131976604180205831": None,
    "JC_GetRichSlow/status/2131976055712068077": ("RSP", "down", "12/24", "等权 RSP 缺口 24 日前回补，市场整体转下"),
    "wevest171/status/2131975572188434610": None,
    "reader20/status/2131975148446322693": None,
    "DVI_Newsletter/status/2131975131492950319": None,
    "SPXplays/status/2131975087754825732": None,
    "GKaparakos/status/2131974878551314888": None,
    "DVI_Newsletter/status/2131974842807382123": None,
    "JC_GetRichSlow/status/2131974803112570969": None,
    "JC_GetRichSlow/status/2131974492398481745": None,
    "pooperred/status/2131974203838722077": None,
    "JC_GetRichSlow/status/2131973536361431417": None,
    # ── B 臂新增 7 条 ──────────────────────────────────────────
    "Seventytimes777/status/2131984219207504300": None,
    "SPXplays/status/2131981101598130654": None,
    "cultcoinz/status/2131981081712664645": None,
    "LiquidityMentor/status/2131979043218374675": None,
    "ConfluenceReads/status/2131977488267903483": None,
    "GeraldElwel/status/2131975736919564588": None,
    "monica23313008/status/2131975712303378604": None,
}
REASON = {
    "o0kingreyes0o/status/2131982131253706754": "仅情绪，无方向无期限",
    "AnthonySandford/status/2131981188533240231": "flow 复盘，非前瞻",
    "silentmax/status/2131981101275238872": "只有 ticker + 情绪",
    "NorthWestSasqu1/status/2131980498197201041": "仅口号",
    "IainInvests/status/2131978438118441294": "疑问句，无承诺方向；期限=一月也无标的价位",
    "SPXplays/status/2131976604180205831": "卖订阅，站外链接",
    "wevest171/status/2131975572188434610": "引流社群",
    "reader20/status/2131975148446322693": "50/50 + 引用的『多年熊市』期限不可执行",
    "DVI_Newsletter/status/2131975131492950319": "文章引流",
    "SPXplays/status/2131975087754825732": "事件日历，无方向",
    "GKaparakos/status/2131974878551314888": "只有 ticker 无主张",
    "DVI_Newsletter/status/2131974842807382123": "营销",
    "JC_GetRichSlow/status/2131974803112570969": "方向明确（等权转下）但无期限",
    "JC_GetRichSlow/status/2131974492398481745": "COST 目标 600-700，方向明确但无期限",
    "pooperred/status/2131974203838722077": "引用他人业绩",
    "JC_GetRichSlow/status/2131973536361431417": "XLP 看空，方向明确但无期限",
    "Seventytimes777/status/2131984219207504300": "条件式，期限=年底，不可执行",
    "SPXplays/status/2131981101598130654": "赞助内容，偏题",
    "cultcoinz/status/2131981081712664645": "DCA 口号；$SPX 是 SPX6900 模因币，非指数",
    "LiquidityMentor/status/2131979043218374675": "宏观感慨，无标的无期限",
    "ConfluenceReads/status/2131977488267903483": "$SPX 7400 下方有价位但无期限",
    "GeraldElwel/status/2131975736919564588": "励志营销",
    "monica23313008/status/2131975712303378604": "引用的信号无期限",
}


def key(url: str) -> str:
    return url.split("x.com/")[1]


def build(arm: str) -> None:
    raw = json.load(open(f"{ROOT}/arm{arm}_raw.json"))
    rows = []
    for i, r in enumerate(raw, 1):
        k = key(r["u"])
        v = VERDICT[k]
        tgt, d, h, note = v if v else ("", "", "", REASON[k])
        rows.append({"idx": i, "url": r["u"], "posted_at_utc": r["t"], "target": tgt,
                     "direction": d, "horizon": h, "falsifiable": "yes" if v else "no",
                     "realized_1d": "", "realized_5d": "", "notes": note})
    with open(f"{ROOT}/arm{arm}_scored.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(arm, "falsifiable:", [r["idx"] for r in rows if r["falsifiable"] == "yes"])


if __name__ == "__main__":
    assert len(VERDICT) == 27 and set(VERDICT) == set(REASON) | {
        k for k, v in VERDICT.items() if v}
    for a in ("A", "B"):
        build(a)
