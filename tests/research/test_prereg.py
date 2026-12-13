from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from write_prereg import N_WINDOWS, build_prereg, canonical_sha256  # noqa: E402

from conftest import _seeded_db  # noqa: E402


def test_windows_are_disjoint_and_cover_tail(tmp_path):
    conn = _seeded_db(tmp_path)
    p = build_prereg(conn, "2026-12-13")
    ws = p["windows"]
    assert len(ws) == N_WINDOWS == 10
    for a, b in zip(ws, ws[1:]):
        assert a["test_end"] < b["test_start"]
        assert a["train_end"] < a["test_start"]
    assert all(w["train_end"] < w["test_start"] <= w["test_end"] for w in ws)


def test_windows_train_length_is_exactly_1000(tmp_path):
    conn = _seeded_db(tmp_path)
    p = build_prereg(conn, "2026-12-13")
    assert p["train"] == 1000 and p["test"] == 250 and p["stride"] == 250
    assert p["warmup"] == 253
    # 窗口按会话下标推进：每个训练窗恰好 1000 个会话、每个测试窗恰好 250 个
    import sys as _s
    _s.path.insert(0, str(ROOT / "tools"))
    from write_prereg import _sessions
    from conftest import official_sessions
    idx = {d: i for i, d in enumerate(official_sessions()[:3772])}
    for w in p["windows"]:
        assert idx[w["train_end"]] - idx[w["train_start"]] + 1 == 1000
        assert idx[w["test_end"]] - idx[w["test_start"]] + 1 == 250
        assert idx[w["test_start"]] == idx[w["train_end"]] + 1
    assert idx[p["windows"][-1]["test_end"]] <= 3771


def test_prereg_is_stable_hash(tmp_path):
    conn = _seeded_db(tmp_path)
    p = build_prereg(conn, "2026-12-13")
    assert canonical_sha256(p) == canonical_sha256(dict(p))
    q = build_prereg(conn, "2026-12-13")
    assert canonical_sha256(p) == canonical_sha256(q)


def test_prereg_rejects_short_history(tmp_path):
    conn = _seeded_db(tmp_path, n=1200)
    with pytest.raises(SystemExit, match="insufficient history"):
        build_prereg(conn, "2026-12-13")


def test_gate_and_bootstrap_match_spec(tmp_path):
    conn = _seeded_db(tmp_path)
    p = build_prereg(conn, "2026-12-13")
    assert p["bootstrap"] == {"block_mean": 20, "n": 10000, "seed": 20261213}
    assert p["gate"]["window_win_rate"] == 0.60
    assert p["gate"]["ci95_upper_lt_zero"] is True
    assert p["price_basis"] == "RAW_CLOSE_DIVIDENDS_INCLUDED"
    assert p["arms_scale"] == ["M0", "M1", "M2", "M3"]
    assert p["arms_direction"] == ["BASE", "LR8"]
