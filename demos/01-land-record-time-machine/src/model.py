"""Bitemporal store and dag-lineage graph for the Land Record Time Machine.

Two time axes are kept separate throughout:

  valid-time   when a right took effect, taken from the date of the order
  record-time  when the register actually recorded it

Conflating them is why "what did the record say on date X" is hard to answer
in a land administration system. Keeping them apart makes it a query.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass, asdict
from datetime import date
from typing import Iterable, Optional

OPEN_END = "9999-12-31"

EDGE_TYPES = ("RENUMBER", "SPLIT", "MERGE", "CORRECT", "EXTINGUISH", "RESTORE")

SCHEMA = """
CREATE TABLE IF NOT EXISTS parcel_state (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    ulpin              TEXT,
    village_code       TEXT NOT NULL,
    dag_no             TEXT NOT NULL,
    epoch              TEXT NOT NULL,          -- survey epoch, e.g. 'pre-1965' or '2027'
    patta_no           TEXT,
    pattadar           TEXT,
    area_bigha         REAL,
    classification     TEXT,
    valid_from         TEXT NOT NULL,
    valid_to           TEXT NOT NULL,
    record_from        TEXT NOT NULL,
    record_to          TEXT NOT NULL,
    order_no           TEXT,
    order_date         TEXT,
    authority          TEXT,
    source_ref         TEXT,
    extract_confidence REAL DEFAULT 1.0,
    inferred           INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS lineage_edge (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    village_code TEXT NOT NULL,
    from_dag    TEXT,
    from_epoch  TEXT,
    to_dag      TEXT,
    to_epoch    TEXT,
    edge_type   TEXT NOT NULL,
    event_date  TEXT NOT NULL,
    order_no    TEXT,
    order_date  TEXT,
    authority   TEXT,
    source_ref  TEXT,
    inferred    INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS ix_state_dag ON parcel_state(village_code, dag_no, epoch);
CREATE INDEX IF NOT EXISTS ix_edge_to   ON lineage_edge(village_code, to_dag, to_epoch);
CREATE INDEX IF NOT EXISTS ix_edge_from ON lineage_edge(village_code, from_dag, from_epoch);
"""


@dataclass
class ParcelState:
    village_code: str
    dag_no: str
    epoch: str
    patta_no: Optional[str] = None
    pattadar: Optional[str] = None
    area_bigha: Optional[float] = None
    classification: Optional[str] = None
    valid_from: str = "1900-01-01"
    valid_to: str = OPEN_END
    record_from: str = "1900-01-01"
    record_to: str = OPEN_END
    order_no: Optional[str] = None
    order_date: Optional[str] = None
    authority: Optional[str] = None
    source_ref: Optional[str] = None
    extract_confidence: float = 1.0
    inferred: int = 0
    ulpin: Optional[str] = None


@dataclass
class LineageEdge:
    village_code: str
    edge_type: str
    event_date: str
    from_dag: Optional[str] = None
    from_epoch: Optional[str] = None
    to_dag: Optional[str] = None
    to_epoch: Optional[str] = None
    order_no: Optional[str] = None
    order_date: Optional[str] = None
    authority: Optional[str] = None
    source_ref: Optional[str] = None
    inferred: int = 0


class Store:
    """Thin wrapper over SQLite. Nothing is ever updated in place."""

    def __init__(self, path: str = ":memory:"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    # ---------- writes ----------

    def add_state(self, s: ParcelState) -> int:
        d = asdict(s)
        cols = ", ".join(d)
        qs = ", ".join("?" for _ in d)
        cur = self.conn.execute(
            f"INSERT INTO parcel_state ({cols}) VALUES ({qs})", tuple(d.values())
        )
        self.conn.commit()
        return cur.lastrowid

    def add_edge(self, e: LineageEdge) -> int:
        d = asdict(e)
        cols = ", ".join(d)
        qs = ", ".join("?" for _ in d)
        cur = self.conn.execute(
            f"INSERT INTO lineage_edge ({cols}) VALUES ({qs})", tuple(d.values())
        )
        self.conn.commit()
        return cur.lastrowid

    def close_state(self, state_id: int, record_to: str) -> None:
        """Close a row in record-time. The old row stays readable for ever."""
        self.conn.execute(
            "UPDATE parcel_state SET record_to = ? WHERE id = ?", (record_to, state_id)
        )
        self.conn.commit()

    def close_valid(self, state_id: int, valid_to: str) -> None:
        self.conn.execute(
            "UPDATE parcel_state SET valid_to = ? WHERE id = ?", (valid_to, state_id)
        )
        self.conn.commit()

    # ---------- the two readings ----------

    def as_registered(self, village: str, dag: str, epoch: str, on: str) -> list[sqlite3.Row]:
        """What the register itself said on a given date.

        This is the reading a court examining an old deed needs: not the truth
        as now understood, but the text that was on the page at the time.
        """
        return list(self.conn.execute(
            """SELECT * FROM parcel_state
               WHERE village_code = ? AND dag_no = ? AND epoch = ?
                 AND record_from <= ? AND ? < record_to
               ORDER BY valid_from""",
            (village, dag, epoch, on, on),
        ))

    def as_believed(self, village: str, dag: str, epoch: str, on: str) -> list[sqlite3.Row]:
        """What is now believed to have been true on a given date.

        This is the reading a lender assessing a chain needs: the current best
        understanding, including corrections recorded long afterwards.
        """
        return list(self.conn.execute(
            """SELECT * FROM parcel_state
               WHERE village_code = ? AND dag_no = ? AND epoch = ?
                 AND valid_from <= ? AND ? < valid_to
                 AND record_to = ?
               ORDER BY valid_from""",
            (village, dag, epoch, on, on, OPEN_END),
        ))

    # ---------- lineage ----------

    def parents_of(self, village: str, dag: str, epoch: str) -> list[sqlite3.Row]:
        return list(self.conn.execute(
            """SELECT * FROM lineage_edge
               WHERE village_code = ? AND to_dag = ? AND to_epoch = ?
               ORDER BY event_date""",
            (village, dag, epoch),
        ))

    def children_of(self, village: str, dag: str, epoch: str) -> list[sqlite3.Row]:
        return list(self.conn.execute(
            """SELECT * FROM lineage_edge
               WHERE village_code = ? AND from_dag = ? AND from_epoch = ?
               ORDER BY event_date""",
            (village, dag, epoch),
        ))

    def all_parcels(self, village: Optional[str] = None) -> list[tuple[str, str, str]]:
        q = "SELECT DISTINCT village_code, dag_no, epoch FROM parcel_state"
        args: tuple = ()
        if village:
            q += " WHERE village_code = ?"
            args = (village,)
        q += " ORDER BY village_code, CAST(dag_no AS INTEGER), epoch"
        return [(r[0], r[1], r[2]) for r in self.conn.execute(q, args)]

    def villages(self) -> list[str]:
        return [r[0] for r in self.conn.execute(
            "SELECT DISTINCT village_code FROM parcel_state ORDER BY village_code")]
