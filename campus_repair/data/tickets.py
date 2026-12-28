import sqlite3
from pathlib import Path
from campus_repair.config import ROOT

class TicketRepository:
    def __init__(self, database):
        self.database = database

    def _read(self, sql, args):
        try:
            with sqlite3.connect(self.database, timeout=1) as db:
                db.row_factory = sqlite3.Row
                row = db.execute(sql, args).fetchone()
                return dict(row) if row else None
        except sqlite3.OperationalError as exc:
            raise TimeoutError("ticket_store_unavailable") from exc

    def find(self, number, owner):
        return self._read("SELECT * FROM tickets WHERE number=? AND owner=?", (number, owner))

    def latest(self, owner):
        return self._read("SELECT * FROM tickets WHERE owner=? ORDER BY created_at DESC, number DESC LIMIT 1", (owner,))


def initialize(database):
    Path(database).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database) as db:
        db.executescript((ROOT / "migrations/001_init.sql").read_text())
        db.executemany("INSERT OR IGNORE INTO tickets VALUES (?,?,?,?,?,?)", [
            ("R042", "A", "处理中", "宿舍水龙头漏水", "2026-01-02T10:00:00", "2026-01-01T09:00:00"),
            ("R041", "A", "已完成", "教室灯具维修", "2025-12-31T10:00:00", "2025-12-30T09:00:00"),
            ("R043", "B", "待受理", "宿舍门锁故障", "2026-01-03T10:00:00", "2026-01-03T09:00:00"),
        ])
