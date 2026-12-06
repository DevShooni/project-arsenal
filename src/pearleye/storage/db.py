"""SQLite database initialization and connection management."""

import sqlite3
from pathlib import Path
from typing import Union

SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS sleeves (
    sleeve_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    tier TEXT NOT NULL,
    stage TEXT NOT NULL,
    target_capital_weight REAL NOT NULL,
    max_drawdown_pct REAL NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    grade TEXT NOT NULL DEFAULT 'UNGRADED',
    verdict TEXT NOT NULL DEFAULT 'PENDING',
    t_stat REAL,
    sharpe REAL,
    return_pct REAL,
    trade_count INTEGER NOT NULL DEFAULT 0,
    placebo_void INTEGER,
    gate_score TEXT NOT NULL DEFAULT '',
    source_ref TEXT NOT NULL DEFAULT '',
    governor_state TEXT NOT NULL DEFAULT 'normal',
    governor_scale REAL NOT NULL DEFAULT 1.0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS research_tests (
    test_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    family TEXT NOT NULL,
    tier TEXT NOT NULL DEFAULT 'tactical_alpha',
    stage TEXT NOT NULL DEFAULT 'backtested',
    grade TEXT NOT NULL DEFAULT 'UNGRADED',
    verdict TEXT NOT NULL DEFAULT 'PENDING',
    gate_score TEXT NOT NULL DEFAULT '',
    return_pct REAL,
    t_stat REAL,
    max_drawdown_pct REAL,
    trade_count INTEGER NOT NULL DEFAULT 0,
    placebo_void INTEGER,
    fragility INTEGER,
    reason TEXT NOT NULL DEFAULT '',
    source_ref TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS portfolio_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    total_equity REAL NOT NULL,
    cash_balance REAL NOT NULL,
    invested_notional REAL NOT NULL,
    gross_exposure_pct REAL NOT NULL,
    net_exposure_pct REAL NOT NULL,
    realized_income_total REAL NOT NULL,
    unrealized_pnl REAL NOT NULL,
    drawdown_pct REAL NOT NULL,
    monthly_income_run_rate REAL NOT NULL,
    mode TEXT NOT NULL,
    positions_json TEXT NOT NULL,
    sleeve_equities_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fills (
    order_id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    quantity REAL NOT NULL,
    fill_price REAL NOT NULL,
    notional REAL NOT NULL,
    fee REAL NOT NULL,
    slippage_cost REAL NOT NULL,
    mode TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS income_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    sleeve_id TEXT NOT NULL,
    category TEXT NOT NULL,
    amount REAL NOT NULL,
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS governor_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    sleeve_id TEXT NOT NULL,
    from_state TEXT NOT NULL,
    to_state TEXT NOT NULL,
    scale REAL NOT NULL,
    reason TEXT NOT NULL,
    metrics_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS system_alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    level TEXT NOT NULL,
    source TEXT NOT NULL,
    message TEXT NOT NULL,
    resolved INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS rd_hypotheses (
    hyp_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    family TEXT NOT NULL,
    tier TEXT NOT NULL,
    stage TEXT NOT NULL,
    payer_mechanism TEXT NOT NULL,
    data_route TEXT NOT NULL,
    guardrail TEXT NOT NULL,
    expected_trades INTEGER NOT NULL DEFAULT 0,
    expected_monthly_cycles INTEGER NOT NULL DEFAULT 0,
    tail_bounds_defined INTEGER NOT NULL DEFAULT 0,
    cost_model TEXT NOT NULL,
    benchmark TEXT NOT NULL,
    assigned_to TEXT NOT NULL DEFAULT 'Quant-AI-Queue',
    verdict TEXT NOT NULL DEFAULT 'PENDING',
    t_stat REAL,
    return_pct REAL,
    notes TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);

-- G21 Option C per-stage verdict/evidence projection.
-- Key resolution (AG-012 vs AG-015 §6): uses AG-012's (hyp_id, stage, run_id)
-- as the composite primary key and records first_window as a field of the
-- Stage 3 record rather than a separate key dimension.
CREATE TABLE IF NOT EXISTS hypothesis_stage_records (
    hyp_id TEXT NOT NULL,
    stage TEXT NOT NULL,
    run_id TEXT NOT NULL,
    first_window TEXT NOT NULL DEFAULT '',
    pass_id TEXT NOT NULL,
    preregistration_id TEXT NOT NULL,
    attempt_id TEXT NOT NULL,
    gate_version TEXT NOT NULL,
    stage_disposition TEXT NOT NULL,
    research_verdict TEXT,
    binding_passed INTEGER NOT NULL,
    binding_total INTEGER NOT NULL,
    gate_rows_json TEXT NOT NULL,
    power_status_json TEXT NOT NULL,
    power_status_sha256 TEXT NOT NULL,
    power_manifest_sha256 TEXT NOT NULL,
    evidence_artifacts_json TEXT NOT NULL,
    amendment_ref TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    PRIMARY KEY (hyp_id, stage, run_id)
);

-- G21 rows are append-only. Corrections require a D2 amendment reference or a
-- new D2 run identity; in-place updates and deletes are rejected by the store.
CREATE TRIGGER IF NOT EXISTS hypothesis_stage_records_no_update
BEFORE UPDATE ON hypothesis_stage_records
BEGIN
    SELECT RAISE(ABORT, 'hypothesis_stage_records is append-only; use a D2 amendment reference');
END;

CREATE TRIGGER IF NOT EXISTS hypothesis_stage_records_no_delete
BEFORE DELETE ON hypothesis_stage_records
BEGIN
    SELECT RAISE(ABORT, 'hypothesis_stage_records is append-only; rows cannot be deleted');
END;
"""


def connect(db_path: Union[str, Path]) -> sqlite3.Connection:
    """Open a SQLite connection with row_factory configured."""
    path = Path(db_path)
    if str(db_path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Union[str, Path]) -> sqlite3.Connection:
    """Create schema if needed and return an initialized connection."""
    conn = connect(db_path)
    conn.executescript(SCHEMA_SQL)
    columns = {row[1] for row in conn.execute("PRAGMA table_info(rd_hypotheses)")}
    if "expected_monthly_cycles" not in columns:
        conn.execute(
            "ALTER TABLE rd_hypotheses ADD COLUMN expected_monthly_cycles INTEGER NOT NULL DEFAULT 0"
        )
    if "tail_bounds_defined" not in columns:
        conn.execute(
            "ALTER TABLE rd_hypotheses ADD COLUMN tail_bounds_defined INTEGER NOT NULL DEFAULT 0"
        )
    conn.commit()
    return conn
