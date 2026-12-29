"""SQLite persistence."""
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS campaigns (
    number INTEGER PRIMARY KEY AUTOINCREMENT,
    run_key TEXT UNIQUE,
    status TEXT NOT NULL,
    received INTEGER NOT NULL,
    valid INTEGER NOT NULL,
    rejected INTEGER NOT NULL,
    unknown_values TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS records (
    campaign INTEGER NOT NULL REFERENCES campaigns(number),
    record_id TEXT NOT NULL,
    features TEXT NOT NULL,
    priority_score INTEGER,
    segment TEXT,
    reason_codes TEXT,
    PRIMARY KEY (campaign, record_id)
);
CREATE TABLE IF NOT EXISTS rejected_rows (
    campaign INTEGER NOT NULL REFERENCES campaigns(number),
    record_id TEXT NOT NULL,
    reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS workflow_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    execution_id TEXT NOT NULL,
    workflow TEXT NOT NULL,
    campaign_id TEXT,
    status TEXT NOT NULL,
    detail TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (execution_id, workflow)
);
CREATE TABLE IF NOT EXISTS drafts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    campaign INTEGER NOT NULL REFERENCES campaigns(number),
    segment TEXT NOT NULL,
    segment_size INTEGER NOT NULL,
    ai_summary TEXT NOT NULL,
    message_angle TEXT NOT NULL,
    draft_subject TEXT NOT NULL,
    draft_message TEXT NOT NULL,
    personalization_fields TEXT NOT NULL,
    cautions TEXT NOT NULL,
    model TEXT,
    approval_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (approval_status IN ('pending', 'approved', 'rejected')),
    reviewed_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (campaign, segment)
);
"""


@contextmanager
def connect(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    try:
        connection.executescript(SCHEMA)
        with connection:
            yield connection
    finally:
        connection.close()


def campaign_id(number: int) -> str:
    return f"demo_campaign_{number:03d}"


def find_campaign(db: sqlite3.Connection, identifier: str) -> sqlite3.Row | None:
    for row in db.execute("SELECT * FROM campaigns"):
        if campaign_id(row["number"]) == identifier:
            return row
    return None


def save_import(db: sqlite3.Connection, result, features_of, run_key: str | None = None) -> str:
    cursor = db.execute(
        "INSERT INTO campaigns (run_key, status, received, valid, rejected, unknown_values) "
        "VALUES (?, 'imported', ?, ?, ?, ?)",
        (run_key, result.received, len(result.valid), len(result.rejected),
         json.dumps(result.unknown_values)),
    )
    number = cursor.lastrowid
    db.executemany(
        "INSERT INTO records (campaign, record_id, features) VALUES (?, ?, ?)",
        [(number, r["record_id"], json.dumps(features_of(r))) for r in result.valid],
    )
    db.executemany(
        "INSERT INTO rejected_rows VALUES (?, ?, ?)",
        [(number, r["record_id"], r["reason"]) for r in result.rejected],
    )
    return campaign_id(number)


def find_processed_campaign(db: sqlite3.Connection, identifier: str) -> sqlite3.Row | None:
    """Like find_campaign, but 'latest' means the newest processed campaign."""
    if identifier == "latest":
        return db.execute("SELECT * FROM campaigns WHERE status = 'processed' "
                          "ORDER BY number DESC LIMIT 1").fetchone()
    return find_campaign(db, identifier)


def list_drafts(db: sqlite3.Connection, number: int) -> list[dict]:
    drafts = []
    for row in db.execute("SELECT * FROM drafts WHERE campaign = ? ORDER BY id", (number,)):
        draft = dict(row)
        draft["campaign_id"] = campaign_id(draft.pop("campaign"))
        for column in ("personalization_fields", "cautions"):
            draft[column] = json.loads(draft[column])
        drafts.append(draft)
    return drafts
