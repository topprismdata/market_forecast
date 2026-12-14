"""score_manual_predicates 的离线测试：规则文本解析 + 排序/阈值判定（不联网）。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import score_manual_predicates as smp  # noqa: E402


def test_ticker_in_skips_rule_noise():
    assert smp._ticker_in("收盘后取 11 个 GICS 板块 ETF 当日收益，XLC 排第 1 → PASS") == "XLC"
    assert smp._ticker_in("NVDA 12-14 收盘 >= 125.00 → PASS") == "NVDA"
    assert smp._ticker_in("记录 ORCL 财报后首个交易日方向与幅度；方向本身不设 PASS/FAIL") == "ORCL"


def _record(tmp_path: Path) -> Path:
    rec = {
        "record_id": "TEST", "status": "PRE_CLOSE_FROZEN",
        "base_date": "2026-12-10", "target_date": "2026-12-11",
        "predicates": [
            {"id": "P4", "layer": "sector", "claim": "XLC 最强", "check": "manual",
             "rule": "收盘后取 11 个 GICS 板块 ETF 当日收益，XLC 排第 1 → PASS"},
            {"id": "P5", "layer": "stock", "claim": "NVDA 守住 125", "check": "manual",
             "rule": "NVDA 12-14 收盘 >= 125.00 → PASS"},
            {"id": "P6", "layer": "stock", "claim": "ORCL 财报反应", "check": "manual",
             "rule": "记录 ORCL 财报后首个交易日方向与幅度；方向本身不设 PASS/FAIL"},
        ],
    }
    p = tmp_path / "rec.json"
    p.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    return p


def test_ranks_sectors_and_applies_frozen_threshold(monkeypatch, capsys, tmp_path):
    base, target = "2026-12-10", "2026-12-11"
    # XLC 给最大涨幅 → 应排第 1 → P4 PASS
    fake = {t: {base: 100.0, target: 100.0} for t in smp.SECTOR_ETFS}
    for i, t in enumerate(smp.SECTOR_ETFS):
        fake[t][target] = 100.0 + (10 if t == "XLC" else i)
    fake["NVDA"] = {base: 100.0, target: 126.0}   # >= 125 → PASS
    fake["ORCL"] = {base: 100.0, target: 99.0}    # 只报幅度，不给 PASS/FAIL
    monkeypatch.setattr(smp, "closes", lambda t: fake[t])

    rc = smp.main(["--record", str(_record(tmp_path))])
    out = capsys.readouterr().out
    assert rc == 0
    assert "1. XLC" in out and "规则标的" in out
    assert "P4" in out and "=> PASS" in out.split("P5")[0]
    assert "NVDA 2026-12-11 收盘 = 126.00" in out
    assert "需人工" in out


def test_session_closed_boundary_is_1605_et():
    from datetime import datetime
    # 盘中 15:00 ET：目标日未完成，必须判为「未收盘」
    assert smp._session_closed("2026-12-14",
                               now=datetime(2026, 12, 14, 15, 0, tzinfo=smp.ET)) is False
    # 收盘后 5 分钟整：放行
    assert smp._session_closed("2026-12-14",
                               now=datetime(2026, 12, 14, 16, 5, tzinfo=smp.ET)) is True


def test_main_refuses_when_target_session_not_closed(tmp_path):
    # 目标日在未来 → 会话必然未收盘 → main 必须在联网前就拒绝
    rec = json.loads(_record(tmp_path).read_text(encoding="utf-8"))
    rec["target_date"] = "2099-01-02"
    p = tmp_path / "rec_future.json"
    p.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(SystemExit):
        smp.main(["--record", str(p)])


def test_missing_target_close_is_refused_not_fabricated(monkeypatch, capsys, tmp_path):
    # 目标日尚未收盘：必须报错退出，不能拿旧数据顶替
    fake = {t: {"2026-12-10": 100.0} for t in list(smp.SECTOR_ETFS) + ["NVDA", "ORCL"]}
    monkeypatch.setattr(smp, "closes", lambda t: fake[t])
    with pytest.raises(SystemExit):
        smp.main(["--record", str(_record(tmp_path))])