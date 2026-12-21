from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

DEFAULT_DB = Path("data/self_funding.sqlite3")
WEIGHTS = {
    "demand": 0.25,
    "gap": 0.15,
    "build_cost": 0.15,
    "automation": 0.15,
    "recurring": 0.10,
    "market": 0.15,
    "risk": 0.05,
}


def db_path() -> Path:
    return Path(os.environ.get("SELF_FUNDING_DB", str(DEFAULT_DB))).expanduser()


def connect() -> sqlite3.Connection:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS opportunities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                customer TEXT NOT NULL,
                problem TEXT NOT NULL,
                solution TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'candidate',
                demand INTEGER NOT NULL,
                gap INTEGER NOT NULL,
                build_cost INTEGER NOT NULL,
                automation INTEGER NOT NULL,
                recurring INTEGER NOT NULL,
                market INTEGER NOT NULL,
                risk INTEGER NOT NULL,
                score REAL NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS evidence (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                opportunity_id INTEGER NOT NULL REFERENCES opportunities(id),
                note TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS cash_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                opportunity_id INTEGER NOT NULL REFERENCES opportunities(id),
                kind TEXT NOT NULL CHECK(kind IN ('revenue', 'cost')),
                amount REAL NOT NULL CHECK(amount >= 0),
                currency TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )


def score_opportunity(values: dict[str, int]) -> float:
    for key in WEIGHTS:
        value = int(values[key])
        if not 1 <= value <= 5:
            raise ValueError(f"{key} must be between 1 and 5")
    total = 0.0
    for key, weight in WEIGHTS.items():
        value = values[key]
        normalized = (6 - value) / 5 if key == "risk" else value / 5
        total += normalized * weight * 100
    return round(total, 1)


def add_opportunity(data: dict[str, Any], evidence: str = "") -> int:
    score = score_opportunity(data)
    with connect() as conn:
        cur = conn.execute(
            """INSERT INTO opportunities
            (title, customer, problem, solution, demand, gap, build_cost,
             automation, recurring, market, risk, score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                data["title"], data["customer"], data["problem"], data["solution"],
                data["demand"], data["gap"], data["build_cost"], data["automation"],
                data["recurring"], data["market"], data["risk"], score,
            ),
        )
        oid = int(cur.lastrowid)
        if evidence.strip():
            conn.execute(
                "INSERT INTO evidence (opportunity_id, note) VALUES (?, ?)",
                (oid, evidence.strip()),
            )
        return oid


def list_opportunities() -> list[sqlite3.Row]:
    with connect() as conn:
        return conn.execute(
            "SELECT * FROM opportunities ORDER BY score DESC, id ASC"
        ).fetchall()


def get_opportunity(oid: int) -> sqlite3.Row | None:
    with connect() as conn:
        return conn.execute("SELECT * FROM opportunities WHERE id = ?", (oid,)).fetchone()


def add_note(oid: int, note: str) -> None:
    with connect() as conn:
        exists = conn.execute("SELECT 1 FROM opportunities WHERE id = ?", (oid,)).fetchone()
        if not exists:
            raise ValueError(f"Opportunity {oid} does not exist")
        conn.execute(
            "INSERT INTO evidence (opportunity_id, note) VALUES (?, ?)", (oid, note)
        )


def add_cash_entry(oid: int, kind: str, amount: float, currency: str, note: str) -> None:
    if kind not in {"revenue", "cost"}:
        raise ValueError("kind must be revenue or cost")
    if amount < 0:
        raise ValueError("amount must be non-negative")
    with connect() as conn:
        exists = conn.execute("SELECT 1 FROM opportunities WHERE id = ?", (oid,)).fetchone()
        if not exists:
            raise ValueError(f"Opportunity {oid} does not exist")
        conn.execute(
            """INSERT INTO cash_entries
            (opportunity_id, kind, amount, currency, note)
            VALUES (?, ?, ?, ?, ?)""",
            (oid, kind, amount, currency.upper(), note),
        )


def evidence_for(oid: int) -> list[sqlite3.Row]:
    with connect() as conn:
        return conn.execute(
            "SELECT * FROM evidence WHERE opportunity_id = ? ORDER BY id", (oid,)
        ).fetchall()


def cash_summary() -> list[sqlite3.Row]:
    with connect() as conn:
        return conn.execute(
            """SELECT currency,
            SUM(CASE WHEN kind='revenue' THEN amount ELSE 0 END) AS revenue,
            SUM(CASE WHEN kind='cost' THEN amount ELSE 0 END) AS costs,
            SUM(CASE WHEN kind='revenue' THEN amount ELSE -amount END) AS net
            FROM cash_entries GROUP BY currency ORDER BY currency"""
        ).fetchall()


def import_rows(rows: list[dict[str, str]]) -> list[int]:
    required = {"title", "customer", "problem", "solution", *WEIGHTS.keys()}
    created: list[int] = []
    for line_no, row in enumerate(rows, start=2):
        missing = required - set(row)
        if missing:
            raise ValueError(f"CSV row {line_no} missing columns: {', '.join(sorted(missing))}")
        data: dict[str, Any] = {key: row[key] for key in ("title", "customer", "problem", "solution")}
        data.update({key: int(row[key]) for key in WEIGHTS})
        created.append(add_opportunity(data, row.get("evidence", "")))
    return created
