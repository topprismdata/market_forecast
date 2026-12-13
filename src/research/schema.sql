-- 研究专用，schema 独立于生产账本；不参与生产结算
-- 照抄自 docs/specs/2026-12-13-spy-volatility-walkforward-design.md §3.2（冻结 DDL）。
-- PRAGMA user_version / foreign_keys 由 research.db.open_research 负责设置，不在此文件内。

CREATE TABLE bars_raw (            -- 原始 payload 落盘后的规范化视图
  asset_id TEXT NOT NULL,
  session_date TEXT NOT NULL,
  o REAL NOT NULL, h REAL NOT NULL, l REAL NOT NULL, c REAL NOT NULL,
  volume REAL,
  payload_sha256 TEXT NOT NULL,    -- 整个 range=15y payload 的 sha256
  fetched_at TEXT NOT NULL,
  available_at TEXT NOT NULL,      -- {date}T16:05:00-05:00 / -04:00（按当日 ET 偏移）
  PRIMARY KEY (asset_id, session_date)
);

CREATE TABLE session_calendar_sourced (  -- 逐年官方日历（来源级 provenance）
  asset_id TEXT NOT NULL,
  session_date TEXT NOT NULL,
  year INTEGER NOT NULL,
  source_url TEXT NOT NULL,
  source_capture_ts TEXT NOT NULL,   -- Wayback 14 位时间戳
  source_sha256 TEXT NOT NULL,
  PRIMARY KEY (asset_id, session_date, source_url)
);

CREATE TABLE calendar_year_status (      -- 每年取证状态，决定该年能否进 walk-forward
  year INTEGER PRIMARY KEY,
  status TEXT NOT NULL CHECK (status IN ('OFFICIAL','MISSING_OFFICIAL')),
  source_url TEXT, source_sha256 TEXT, note TEXT
);

CREATE TABLE walkforward_pred (          -- 每候选 × 每日一条，append-only
  track TEXT NOT NULL CHECK (track IN ('SCALE','DIRECTION')),
  run_id TEXT NOT NULL,
  arm TEXT NOT NULL,                       -- SCALE: M0..M3；DIRECTION: BASE, LR8
  issue_date TEXT NOT NULL,
  target_date TEXT NOT NULL,
  sigma REAL CHECK (sigma IS NULL OR sigma > 0),   -- SCALE 轨；DIRECTION 轨为 NULL
  qlike REAL,                      -- SCALE 轨的损失；DIRECTION 轨为 NULL
  p_up REAL CHECK (p_up IS NULL OR (p_up > 0 AND p_up < 1)),  -- DIRECTION 轨
  brier REAL,                      -- DIRECTION 轨的损失；SCALE 轨为 NULL
  realized_return REAL NOT NULL,
  in_test_window INTEGER NOT NULL CHECK (in_test_window IN (0,1)),
  PRIMARY KEY (track, run_id, arm, target_date)
);

CREATE TABLE walkforward_fit (           -- 每窗口 × 每 arm 的拟合记录（参数、收敛、迭代）
  track TEXT NOT NULL CHECK (track IN ('SCALE','DIRECTION')),
  run_id TEXT NOT NULL, arm TEXT NOT NULL, window_id TEXT NOT NULL,
  train_start TEXT, train_end TEXT, test_start TEXT, test_end TEXT,
  params_json TEXT NOT NULL, converged INTEGER NOT NULL,
  n_iter INTEGER, ll REAL, message TEXT,
  PRIMARY KEY (track, run_id, arm, window_id)
);

CREATE TABLE verdict (
  track TEXT NOT NULL CHECK (track IN ('SCALE','DIRECTION')),
  run_id TEXT NOT NULL,
  prereg_sha256 TEXT NOT NULL,
  verdict TEXT NOT NULL CHECK (verdict IN ('GAIN','NO_GAIN','INSUFFICIENT_EVIDENCE')),
  top_arm TEXT NOT NULL,        -- SCALE: M0..M3 中胜者；DIRECTION: 'LR8' 或 'BASE'
  primary_diff REAL NOT NULL,      -- 主指标差值：SCALE=QLIKE(cand)-QLIKE(M0)，DIRECTION=Brier(cand)-Brier(BASE)；<0 为改善
  ci_lo REAL NOT NULL, ci_hi REAL NOT NULL,
  eras_json TEXT NOT NULL,         -- 各测试窗/分年差值
  written_at TEXT NOT NULL,
  PRIMARY KEY (track, run_id)      -- spec §3.2 原文置于列中间（SQLite 不接受）；移至末尾，语义不变
);

-- 判决只允许写一次：UPDATE/DELETE 都被拒
CREATE TRIGGER verdict_single_write BEFORE UPDATE ON verdict
  BEGIN SELECT RAISE(ABORT,'verdict is single-write'); END;
CREATE TRIGGER verdict_no_delete BEFORE DELETE ON verdict
  BEGIN SELECT RAISE(ABORT,'verdict is single-write'); END;
CREATE TRIGGER pred_no_update BEFORE UPDATE ON walkforward_pred
  BEGIN SELECT RAISE(ABORT,'walkforward_pred is append-only'); END;
CREATE TRIGGER pred_no_delete BEFORE DELETE ON walkforward_pred
  BEGIN SELECT RAISE(ABORT,'walkforward_pred is append-only'); END;
