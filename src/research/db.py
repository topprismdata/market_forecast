"""研究库打开方式（spec §3.2）。

与生产账本 data/ledger.db 完全分离：本模块只碰 research.db，
不导入、不引用 src/ledger/ 的任何内容。
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_VERSION = 1

_SCHEMA_SQL = Path(__file__).resolve().with_name("schema.sql")


def open_research(path: str | Path, *, create: bool = True) -> sqlite3.Connection:
    """打开（必要时新建）研究库并返回连接。

    - 文件不存在且 create=False → FileNotFoundError
    - 新建：executescript(schema.sql)，PRAGMA user_version 设为 SCHEMA_VERSION
    - 已存在但 user_version != SCHEMA_VERSION → RuntimeError（不许静默迁移）
    - PRAGMA foreign_keys=ON、recursive_triggers=ON；row_factory 保持默认 tuple

    recursive_triggers=ON 是 append-only/single-write 触发器的一部分：
    没有它，`INSERT OR REPLACE` 会走「先静默删旧行再插新行」路径，
    绕过 BEFORE DELETE/UPDATE 触发器（复审 C1 实测翻案）。
    """
    path = Path(path)
    if not path.exists():
        if not create:
            raise FileNotFoundError(path)
        conn = sqlite3.connect(path)
        conn.executescript(_SCHEMA_SQL.read_text(encoding="utf-8"))
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    else:
        conn = sqlite3.connect(path)
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version != SCHEMA_VERSION:
            conn.close()
            raise RuntimeError(
                f"research DB {path} has user_version={version}, "
                f"expected {SCHEMA_VERSION}（不许静默迁移）"
            )
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA recursive_triggers = ON")
    return conn
