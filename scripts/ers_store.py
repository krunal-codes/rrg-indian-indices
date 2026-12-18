"""SQLite historical storage for versioned weekly ERS calculations and refresh logs."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = ROOT / "data" / "ers" / "ers_history.db"


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn


def init_db(db_path: Path | None = None) -> None:
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS ers_configs (
                config_version TEXT PRIMARY KEY,
                config_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ers_weekly_scores (
                calc_date TEXT NOT NULL,
                symbol TEXT NOT NULL,
                benchmark TEXT NOT NULL,
                universe_id TEXT NOT NULL,
                config_version TEXT NOT NULL,
                price REAL,
                market_cap_cr REAL,
                liquidity_cr REAL,
                dist_200dma_pct REAL,
                above_200dma INTEGER,
                stock_ret_12w REAL NOT NULL,
                bench_ret_12w REAL NOT NULL,
                raw_rs_12w REAL NOT NULL,
                rs_p1 REAL NOT NULL,
                rs_p2 REAL NOT NULL,
                rs_p3 REAL NOT NULL,
                prev_accel REAL NOT NULL,
                latest_accel REAL NOT NULL,
                weighted_accel REAL NOT NULL,
                rs_score REAL NOT NULL,
                accel_score REAL NOT NULL,
                ers_score REAL NOT NULL,
                opportunity_category TEXT NOT NULL,
                stage_label TEXT,
                sector TEXT,
                industry TEXT,
                sub_industry TEXT,
                classification_available INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (calc_date, symbol, universe_id, config_version)
            );

            CREATE INDEX IF NOT EXISTS idx_ers_date_cfg
                ON ers_weekly_scores (config_version, universe_id, calc_date);

            CREATE INDEX IF NOT EXISTS idx_ers_sym_cfg
                ON ers_weekly_scores (symbol, config_version, universe_id, calc_date);

            CREATE TABLE IF NOT EXISTS ers_refresh_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                status TEXT NOT NULL,
                calc_date TEXT,
                universe_id TEXT,
                config_version TEXT,
                eligible_count INTEGER,
                unclassified_count INTEGER,
                weeks_computed INTEGER,
                duration_ms INTEGER,
                error_message TEXT
            );
            """
        )


def save_config_version(config_version: str, config_dict: dict[str, Any], db_path: Path | None = None) -> None:
    init_db(db_path)
    now = datetime.now(timezone.utc).isoformat()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO ers_configs (config_version, config_json, created_at)
            VALUES (?, ?, ?)
            """,
            (config_version, json.dumps(config_dict, sort_keys=True), now),
        )


def upsert_weekly_scores(df: pd.DataFrame, db_path: Path | None = None) -> int:
    """Insert or ignore weekly snapshot rows (idempotent per calc_date, symbol, universe_id, config_version)."""
    if df.empty:
        return 0
    init_db(db_path)
    cols = [
        "calc_date", "symbol", "benchmark", "universe_id", "config_version",
        "price", "market_cap_cr", "liquidity_cr", "dist_200dma_pct", "above_200dma",
        "stock_ret_12w", "bench_ret_12w", "raw_rs_12w",
        "rs_p1", "rs_p2", "rs_p3", "prev_accel", "latest_accel", "weighted_accel",
        "rs_score", "accel_score", "ers_score", "opportunity_category",
        "stage_label", "sector", "industry", "sub_industry", "classification_available",
    ]
    records = []
    for row in df.to_dict(orient="records"):
        records.append(tuple(None if pd.isna(row.get(c)) else row.get(c) for c in cols))

    placeholders = ",".join(["?"] * len(cols))
    sql = f"""
        INSERT OR REPLACE INTO ers_weekly_scores ({",".join(cols)})
        VALUES ({placeholders})
    """
    with get_connection(db_path) as conn:
        conn.executemany(sql, records)
    return len(records)


def get_stored_dates(
    config_version: str,
    universe_id: str,
    benchmark: str | None = None,
    db_path: Path | None = None,
) -> list[str]:
    init_db(db_path)
    with get_connection(db_path) as conn:
        if benchmark:
            rows = conn.execute(
                """
                SELECT DISTINCT calc_date
                FROM ers_weekly_scores
                WHERE config_version = ? AND universe_id = ? AND benchmark = ?
                ORDER BY calc_date ASC
                """,
                (config_version, universe_id, benchmark),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT DISTINCT calc_date
                FROM ers_weekly_scores
                WHERE config_version = ? AND universe_id = ?
                ORDER BY calc_date ASC
                """,
                (config_version, universe_id),
            ).fetchall()
    return [r["calc_date"] for r in rows]


def load_week_scores(
    calc_date: str,
    config_version: str,
    universe_id: str,
    benchmark: str | None = None,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    init_db(db_path)
    with get_connection(db_path) as conn:
        if benchmark:
            rows = conn.execute(
                """
                SELECT * FROM ers_weekly_scores
                WHERE calc_date = ? AND config_version = ? AND universe_id = ? AND benchmark = ?
                ORDER BY ers_score DESC, raw_rs_12w DESC
                """,
                (calc_date, config_version, universe_id, benchmark),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM ers_weekly_scores
                WHERE calc_date = ? AND config_version = ? AND universe_id = ?
                ORDER BY ers_score DESC, raw_rs_12w DESC
                """,
                (calc_date, config_version, universe_id),
            ).fetchall()
    return [dict(r) for r in rows]


def load_symbol_history(
    symbol: str,
    config_version: str,
    universe_id: str,
    benchmark: str | None = None,
    limit: int = 104,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    init_db(db_path)
    with get_connection(db_path) as conn:
        if benchmark:
            rows = conn.execute(
                """
                SELECT * FROM ers_weekly_scores
                WHERE symbol = ? AND config_version = ? AND universe_id = ? AND benchmark = ?
                ORDER BY calc_date DESC
                LIMIT ?
                """,
                (symbol, config_version, universe_id, benchmark, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM ers_weekly_scores
                WHERE symbol = ? AND config_version = ? AND universe_id = ?
                ORDER BY calc_date DESC
                LIMIT ?
                """,
                (symbol, config_version, universe_id, limit),
            ).fetchall()
    out = [dict(r) for r in rows]
    out.reverse()
    return out


def log_refresh_start(universe_id: str, config_version: str, db_path: Path | None = None) -> int:
    init_db(db_path)
    now = datetime.now(timezone.utc).isoformat()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO ers_refresh_logs (started_at, status, universe_id, config_version)
            VALUES (?, 'running', ?, ?)
            """,
            (now, universe_id, config_version),
        )
        return int(cur.lastrowid)


def log_refresh_finish(
    log_id: int,
    status: str,
    calc_date: str | None = None,
    eligible_count: int | None = None,
    unclassified_count: int | None = None,
    weeks_computed: int | None = None,
    duration_ms: int | None = None,
    error_message: str | None = None,
    db_path: Path | None = None,
) -> None:
    now = datetime.now(timezone.utc).isoformat()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE ers_refresh_logs
            SET finished_at = ?, status = ?, calc_date = ?, eligible_count = ?,
                unclassified_count = ?, weeks_computed = ?, duration_ms = ?, error_message = ?
            WHERE id = ?
            """,
            (now, status, calc_date, eligible_count, unclassified_count, weeks_computed, duration_ms, error_message, log_id),
        )


def get_latest_refresh_log(db_path: Path | None = None) -> dict[str, Any] | None:
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT * FROM ers_refresh_logs
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()
        last_ok = conn.execute(
            """
            SELECT * FROM ers_refresh_logs
            WHERE status = 'success'
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()
    if not row:
        return None
    res = dict(row)
    res["lastSuccess"] = dict(last_ok) if last_ok else None
    return res
