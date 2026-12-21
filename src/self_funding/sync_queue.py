from __future__ import annotations

import sqlite3
from pathlib import Path

from .ledger import connect, init_db
from .storage import DEFAULT_ROOT, LocalStagingBackend, sha256_file

def init_sync_queue() -> None:
    init_db()
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sync_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                local_path TEXT NOT NULL,
                target_path TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN ('pending', 'synced', 'failed')),
                remote_file_id TEXT,
                last_error TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(local_path, target_path, sha256)
            )
        """)

def stage_file(source: Path, target_path: str, root: Path = DEFAULT_ROOT) -> int:
    init_sync_queue()
    backend = LocalStagingBackend(root)
    relative = backend.put(source, target_path)
    local_path = str((backend.root / relative).resolve())
    digest = sha256_file(Path(local_path))
    with connect() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO sync_queue(local_path, target_path, sha256, status)
            VALUES (?, ?, ?, 'pending')
        """, (local_path, target_path, digest))
        row = conn.execute("""
            SELECT id FROM sync_queue
            WHERE local_path=? AND target_path=? AND sha256=?
        """, (local_path, target_path, digest)).fetchone()
        return int(row["id"])

def queue_items(status: str = "pending") -> list[sqlite3.Row]:
    init_sync_queue()
    if status not in {"pending", "synced", "failed", "all"}:
        raise ValueError("status must be pending, synced, failed, or all")
    with connect() as conn:
        if status == "all":
            return conn.execute("SELECT * FROM sync_queue ORDER BY id").fetchall()
        return conn.execute(
            "SELECT * FROM sync_queue WHERE status=? ORDER BY id", (status,)
        ).fetchall()

def mark_synced(item_id: int, remote_file_id: str = "") -> None:
    init_sync_queue()
    with connect() as conn:
        cur = conn.execute("""
            UPDATE sync_queue SET status='synced', remote_file_id=?,
                last_error='', updated_at=CURRENT_TIMESTAMP WHERE id=?
        """, (remote_file_id, item_id))
        if cur.rowcount != 1:
            raise ValueError(f"sync queue item {item_id} does not exist")

def mark_failed(item_id: int, error: str) -> None:
    init_sync_queue()
    with connect() as conn:
        cur = conn.execute("""
            UPDATE sync_queue SET status='failed', last_error=?,
                updated_at=CURRENT_TIMESTAMP WHERE id=?
        """, (error[:2000], item_id))
        if cur.rowcount != 1:
            raise ValueError(f"sync queue item {item_id} does not exist")
