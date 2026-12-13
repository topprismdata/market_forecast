-- market_forecast ledger schema v0.2
-- 冻结依据：docs/plans/2026-12-13-multihorizon-ledger.md
-- 约束在 SQLite 层执行：唯一键、外键、CHECK、不可变触发器、单链头。
-- 迁移方式：每次 PRAGMA user_version 递增，禁止就地 ALTER 绕过本文件。

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS daily_observation (
  asset_id             TEXT NOT NULL,
  session_date         TEXT NOT NULL,            -- YYYY-MM-DD
  o                    REAL NOT NULL,
  h                    REAL NOT NULL,
  l                    REAL NOT NULL,
  c                    REAL NOT NULL,
  source_snapshot_hash TEXT NOT NULL,
  available_at         TEXT NOT NULL,            -- ISO8601 UTC，数据在此时点真实可得
  PRIMARY KEY (asset_id, session_date)
);

CREATE TABLE IF NOT EXISTS forecast_ledger (
  forecast_id     TEXT PRIMARY KEY,
  asset_id        TEXT NOT NULL,
  layer           TEXT NOT NULL,
  horizon_id      TEXT NOT NULL,
  target_key      TEXT NOT NULL,                 -- asset_id|horizon_id|target_date
  target_date     TEXT NOT NULL,
  batch_id        TEXT NOT NULL,
  forecast_family TEXT NOT NULL,
  model_id        TEXT NOT NULL,                 -- 生产/影子/对照模型各自独立 id
  revision_of     TEXT REFERENCES forecast_ledger(forecast_id),
  revision_reason TEXT,
  is_production   INTEGER NOT NULL CHECK(is_production IN (0,1)),  -- 1=正式，0=影子（影子不得污染正式评分）
  issued_at       TEXT NOT NULL,                 -- ISO8601，带时区
  p_up            REAL NOT NULL,
  q10 REAL NOT NULL, q25 REAL NOT NULL, q50 REAL NOT NULL,
  q75 REAL NOT NULL, q90 REAL NOT NULL,
  model_hash      TEXT NOT NULL,
  protocol_hash   TEXT NOT NULL,
  input_hash      TEXT NOT NULL,
  forecast_hash   TEXT NOT NULL,
  prev_hash       TEXT NOT NULL,
  CHECK (layer IN ('MACRO','MESO','MICRO')),
  CHECK (forecast_family IN ('DAILY_PRE','EVENT_POST')),
  CHECK (horizon_id IN ('H_CLOSE_1','H_CLOSE_5','H_CLOSE_10','H_CLOSE_21','H_CLOSE_63','H_CLOSE_252')),
  CHECK (p_up > 0 AND p_up < 1),
  CHECK (q10 <= q25 AND q25 <= q50 AND q50 <= q75 AND q75 <= q90),
  CHECK ((revision_of IS NULL) = (revision_reason IS NULL)),
  CHECK (revision_of IS NULL OR revision_of <> forecast_id)
);

-- 同一目标同一预测族只允许一条正式预测（is_production=1）；影子模型（is_production=0）不受此限，
-- 但默认评分只统计正式预测（score 的 include_shadow 门）。
CREATE UNIQUE INDEX IF NOT EXISTS ux_production_forecast_target
  ON forecast_ledger(target_key, forecast_family)
  WHERE is_production = 1 AND revision_of IS NULL;

-- 修订：同一目标同一预测族下，同一 model_id 最多一条 revision
CREATE UNIQUE INDEX IF NOT EXISTS ux_forecast_revision
  ON forecast_ledger(revision_of)
  WHERE revision_of IS NOT NULL;

CREATE INDEX IF NOT EXISTS ix_forecast_due ON forecast_ledger(target_key, target_date);

CREATE TABLE IF NOT EXISTS outcome_ledger (
  target_key      TEXT PRIMARY KEY,
  asset_id        TEXT NOT NULL,
  realized_return REAL NOT NULL,
  observed_at     TEXT NOT NULL,
  outcome_hash    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evaluation_ledger (
  forecast_id  TEXT PRIMARY KEY REFERENCES forecast_ledger(forecast_id),
  outcome_id   TEXT NOT NULL REFERENCES outcome_ledger(target_key),
  brier        REAL NOT NULL,
  pinball_sum  REAL NOT NULL,
  hit_dir      INTEGER NOT NULL CHECK (hit_dir IN (0,1)),
  eval_version TEXT NOT NULL,
  evaluated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS void_ledger (
  target_key    TEXT PRIMARY KEY,
  reason        TEXT NOT NULL,
  detail        TEXT,
  recorded_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chain_head (
  name     TEXT PRIMARY KEY,
  head     TEXT NOT NULL,
  seq      INTEGER NOT NULL,
  updated_at TEXT NOT NULL
);

INSERT OR IGNORE INTO chain_head(name, head, seq, updated_at)
  VALUES ('forecast_ledger', 'GENESIS', 0, '1970-01-01T00:00:00Z');

-- ============ 不可变触发器 ============
-- forecast_ledger：只能 INSERT，禁止 UPDATE / DELETE
CREATE TRIGGER IF NOT EXISTS trg_forecast_no_update
BEFORE UPDATE ON forecast_ledger
BEGIN
  SELECT RAISE(ABORT, 'forecast_ledger is append-only: use a revision row (revision_of)');
END;

CREATE TRIGGER IF NOT EXISTS trg_forecast_no_delete
BEFORE DELETE ON forecast_ledger
BEGIN
  SELECT RAISE(ABORT, 'forecast_ledger is append-only: DELETE forbidden');
END;

-- outcome_ledger / evaluation_ledger / void_ledger 同样只追加
CREATE TRIGGER IF NOT EXISTS trg_outcome_no_update
BEFORE UPDATE ON outcome_ledger
BEGIN SELECT RAISE(ABORT, 'outcome_ledger is append-only'); END;

CREATE TRIGGER IF NOT EXISTS trg_outcome_no_delete
BEFORE DELETE ON outcome_ledger
BEGIN SELECT RAISE(ABORT, 'outcome_ledger is append-only'); END;

CREATE TRIGGER IF NOT EXISTS trg_eval_no_update
BEFORE UPDATE ON evaluation_ledger
BEGIN SELECT RAISE(ABORT, 'evaluation_ledger is append-only'); END;

CREATE TRIGGER IF NOT EXISTS trg_void_no_update
BEFORE UPDATE ON void_ledger
BEGIN SELECT RAISE(ABORT, 'void_ledger is append-only'); END;

-- daily_observation 与链头可更新（数据修订/链推进），但链头只能 +1
CREATE TRIGGER IF NOT EXISTS trg_chain_head_monotonic
BEFORE UPDATE ON chain_head
WHEN NEW.seq <> OLD.seq + 1 OR NEW.head = OLD.head
BEGIN
  SELECT RAISE(ABORT, 'chain_head must advance exactly one link');
END;

-- 官方交易日历（可选）。存在时，结算能区分"数据缺口"与"当天休市"；
-- 不存在时缺口不可见，报告必须标注 calendar_coverage=NONE。
CREATE TABLE IF NOT EXISTS session_calendar (
  asset_id     TEXT NOT NULL,
  session_date TEXT NOT NULL,
  source       TEXT NOT NULL,
  PRIMARY KEY (asset_id, session_date)
);
