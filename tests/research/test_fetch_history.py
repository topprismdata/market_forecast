"""Task 2: SPY 15y payload 拉取与规范化导入（raw close、ET 日期、幂等导入）。

纪律：测试永不联网——fetch() 通过可注入 transport 打桩；
--save-only 路径不建库，导入只发生在显式调用 import_bars 时。
"""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from fetch_spy_history import (  # noqa: E402
    Bar,
    check_calendar_gate,
    fetch,
    import_bars,
    normalize,
    payload_sha256,
    save_payload,
)
from research.db import open_research  # noqa: E402

# t1 = 2011-12-13 01:00 UTC → ET 2011-12-12 20:00 → session_date 2011-12-12
T1 = 1323738000
T2 = T1 + 2 * 86400

SAMPLE = {"chart": {"result": [{"timestamp": [T1, T2],
    "indicators": {"quote": [{"open": [1.0, None], "high": [2.0, 2.0],
                              "low": [0.5, 0.5], "close": [1.5, 9.9], "volume": [100, 200]}],
                   "adjclose": [{"adjclose": [1.2, 7.7]}]}}]}}


def test_normalize_uses_raw_close_not_adjclose():
    bars = normalize(SAMPLE)
    assert len(bars) == 1              # 第二根 OHLC 缺 open → 跳过
    assert bars[0].c == 1.5            # 不是 1.2


def test_normalize_uses_new_york_date():
    # t1 对应 UTC 2011-12-13 01:00 → ET 2011-12-12
    assert normalize(SAMPLE)[0].session_date == "2011-12-12"


def test_import_is_idempotent(tmp_path):
    conn = open_research(tmp_path / "r.db")
    bars = normalize(SAMPLE)
    assert import_bars(conn, bars, "shaX", "2026-12-13T00:00:00Z") == 1
    assert import_bars(conn, bars, "shaX", "2026-12-13T00:00:00Z") == 0
    assert conn.execute("SELECT COUNT(*) FROM bars_raw").fetchone()[0] == 1


def test_import_rejects_silent_overwrite_on_new_snapshot(tmp_path):
    conn = open_research(tmp_path / "r.db")
    import_bars(conn, normalize(SAMPLE), "shaA", "2026-12-13T00:00:00Z")
    with pytest.raises(RuntimeError, match="payload changed"):
        import_bars(conn, normalize(SAMPLE), "shaB", "2026-12-14T00:00:00Z")


# ---- 以下为控制器裁决追加的门禁/接口测试（brief 4 条之外） ----


def test_import_writes_available_at_with_et_offset(tmp_path):
    # 2011-12-12 在 ET 是 EST（UTC-5）：available_at 必须是 -05:00 而非 -04:00
    conn = open_research(tmp_path / "r.db")
    import_bars(conn, normalize(SAMPLE), "shaX", "2026-12-13T00:00:00Z")
    row = conn.execute("SELECT available_at FROM bars_raw").fetchone()[0]
    assert row == "2011-12-12T16:05:00-05:00"


def test_payload_sha256_is_canonical_json_digest():
    import hashlib
    want = hashlib.sha256(
        json.dumps(SAMPLE, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    assert payload_sha256(SAMPLE) == want


def test_fetch_uses_injected_transport_and_url_contract():
    seen = {}

    def stub(url, headers):
        seen["url"] = url
        seen["ua"] = headers.get("User-Agent")
        return SAMPLE

    assert fetch(transport=stub) is SAMPLE
    assert seen["url"] == (
        "https://query1.finance.yahoo.com/v8/finance/chart/SPY"
        "?range=15y&interval=1d&events=div%2Csplit"
    )
    assert seen["ua"]


def test_fetch_raises_on_chart_error():
    def bad(url, headers):
        return {"chart": {"error": "Not Found", "result": None}}

    with pytest.raises(RuntimeError, match="Not Found"):
        fetch(transport=bad)


def test_save_payload_writes_dated_json(tmp_path):
    p = save_payload(SAMPLE, tmp_path)
    assert p.name.startswith("SPY_15y_") and p.suffix == ".json"
    assert json.loads(p.read_text(encoding="utf-8")) == SAMPLE


def test_calendar_gate_skips_when_nyse_hist_missing(tmp_path, monkeypatch, capsys):
    # Task 3 未落地：nyse_hist 不存在（或缺 HOLIDAY_TABLE）→ SKIP，返回 []，不建权威假日集
    stub = types.ModuleType("research.nyse_hist")  # 故意不带 HOLIDAY_TABLE
    monkeypatch.setitem(sys.modules, "research.nyse_hist", stub)
    conn = open_research(tmp_path / "r.db")
    assert check_calendar_gate(conn) == []
    out = capsys.readouterr().out
    assert "calendar gate: SKIPPED (nyse_hist not available; enforced in Task 3)" in out


def test_bar_is_namedtuple_with_expected_fields():
    b = normalize(SAMPLE)[0]
    assert isinstance(b, Bar)
    assert (b.session_date, b.o, b.h, b.l, b.c) == ("2011-12-12", 1.0, 2.0, 0.5, 1.5)
    assert b.volume == 100

def test_save_only_never_creates_research_db(tmp_path, monkeypatch):
    """--save-only 的硬约束：不建库、不导入（回归测试，防止 import 前移）。"""
    from fetch_spy_history import main as cli_main

    monkeypatch.setattr("fetch_spy_history.fetch", lambda *a, **k: SAMPLE)
    db = tmp_path / "r.db"
    rc = cli_main(["--save-only", "--outdir", str(tmp_path), "--db", str(db)])
    assert rc == 0
    assert not db.exists()
    assert list(tmp_path.glob("SPY_15y_*.json"))


# ---- --from-file 离线路径与日历闸正/负测试 ----


def _no_network(*a, **k):
    raise AssertionError("must not fetch over network")


def _stub_gate_skip(monkeypatch):
    """把 research.nyse_hist 换成无 HOLIDAY_TABLE 的 stub → 闸 SKIPPED。"""
    stub = types.ModuleType("research.nyse_hist")
    monkeypatch.setitem(sys.modules, "research.nyse_hist", stub)


def test_from_file_imports_offline_with_market_time(tmp_path, monkeypatch):
    """--from-file：不联网、不再落盘；fetched_at 取 meta.regularMarketTime（epoch→UTC ISO）。"""
    from datetime import datetime, timezone
    from fetch_spy_history import main as cli_main

    monkeypatch.setattr("fetch_spy_history.fetch", _no_network)
    _stub_gate_skip(monkeypatch)

    payload = json.loads(json.dumps(SAMPLE))
    payload["chart"]["result"][0]["meta"] = {"regularMarketTime": T1}
    src = tmp_path / "payload.json"
    src.write_text(json.dumps(payload), encoding="utf-8")
    db = tmp_path / "r.db"
    outdir = tmp_path / "out"
    rc = cli_main(["--from-file", str(src), "--db", str(db),
                   "--outdir", str(outdir)])
    assert rc == 0
    assert not outdir.exists()                      # 不落盘
    assert not list(tmp_path.glob("SPY_15y_*.json"))
    conn = open_research(db)
    assert conn.execute("SELECT COUNT(*) FROM bars_raw").fetchone()[0] == 1
    fetched = conn.execute("SELECT fetched_at FROM bars_raw").fetchone()[0]
    assert fetched == datetime.fromtimestamp(T1, timezone.utc).isoformat()


def test_from_file_falls_back_to_mtime(tmp_path, monkeypatch):
    """meta 缺 regularMarketTime → fetched_at 退化为源文件 mtime（UTC ISO）。"""
    from datetime import datetime, timezone
    from fetch_spy_history import main as cli_main

    monkeypatch.setattr("fetch_spy_history.fetch", _no_network)
    _stub_gate_skip(monkeypatch)

    src = tmp_path / "payload.json"
    src.write_text(json.dumps(SAMPLE), encoding="utf-8")  # 无 meta
    db = tmp_path / "r.db"
    rc = cli_main(["--from-file", str(src), "--db", str(db),
                   "--outdir", str(tmp_path / "out")])
    assert rc == 0
    conn = open_research(db)
    fetched = conn.execute("SELECT fetched_at FROM bars_raw").fetchone()[0]
    want = datetime.fromtimestamp(src.stat().st_mtime, timezone.utc).isoformat()
    assert fetched == want


def _gate_stub(monkeypatch, holidays):
    stub = types.ModuleType("research.nyse_hist")
    stub.HOLIDAY_TABLE = {2011: holidays}
    # record_calendar_history 在模块级 import sessions_for_year；闸路径不调用它
    stub.sessions_for_year = lambda year: None
    monkeypatch.setitem(sys.modules, "research.nyse_hist", stub)


def _window_2011_sessions():
    """2011-12-12..2011-12-31 内的工作日，减去假日 12-26（独立复算的预言）。"""
    from datetime import date, timedelta
    d, out = date(2011, 12, 12), []
    while d <= date(2011, 12, 31):
        if d.weekday() < 5 and d != date(2011, 12, 26):
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _insert_bars(conn, dates):
    conn.executemany(
        "INSERT INTO bars_raw VALUES ('SPY',?,1,2,0.5,1.5,100,'shaG',"
        "'2026-12-13T00:00:00+00:00',?||'T16:05:00-05:00')",
        [(d, d) for d in dates])
    conn.commit()


def test_calendar_gate_passes_on_exact_window_match(tmp_path, monkeypatch):
    """2011 部分年：bars 与窗口内工作日−假日双向等号 → 闸通过（返回空）。"""
    from datetime import date
    from fetch_spy_history import check_calendar_gate
    _gate_stub(monkeypatch, [date(2011, 12, 26)])
    conn = open_research(tmp_path / "r.db")
    _insert_bars(conn, _window_2011_sessions())
    assert check_calendar_gate(conn) == []


def test_calendar_gate_fails_on_missing_and_ghost(tmp_path, monkeypatch):
    """缺一个会话 或 多一个幽灵交易日 → SystemExit（双向等号）。"""
    from datetime import date
    from fetch_spy_history import check_calendar_gate
    _gate_stub(monkeypatch, [date(2011, 12, 26)])

    conn = open_research(tmp_path / "missing.db")
    sessions = _window_2011_sessions()
    _insert_bars(conn, sessions[:-1])               # 缺最后一天
    with pytest.raises(SystemExit, match="disagrees"):
        check_calendar_gate(conn)

    conn2 = open_research(tmp_path / "ghost.db")
    _insert_bars(conn2, sessions + ["2011-12-26"])  # 假日当交易日 → 幽灵
    with pytest.raises(SystemExit, match="disagrees"):
        check_calendar_gate(conn2)
