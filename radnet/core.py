"""Append-only local event store. No cryptographic identity or federation yet."""
import hashlib
import json
import re
import sqlite3
from pathlib import Path

EVENT_ID = re.compile(r"[0-9a-f]{64}")


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def event_id(event):
    return hashlib.sha256(canonical(event).encode("utf-8")).hexdigest()


def kind_marker(kind):
    """The exact text a canonical envelope of this kind contains. Body text is a JSON
    string with its quotes escaped, so it can never contain this marker by accident.
    Used to pre-filter rows in SQL; callers still check the decoded kind."""
    return canonical({"kind": kind})[1:-1]


class JournalError(ValueError):
    """The journal is missing or is not a RadNet journal."""


class JournalDegraded(JournalError):
    """Existing records failed integrity checks; preserve them and refuse writes."""


DEGRADED_NOTICE = ("Journal degraded: writes disabled pending integrity review. "
                   "Preserve the original and consider recovery on alternative storage.")


def valid_envelope(event, seq):
    if not isinstance(event, dict):
        return False
    if (type(event.get("schema")) is not int or event["schema"] != 1
            or type(seq) is not int or seq < 1
            or type(event.get("local_seq")) is not int or event["local_seq"] != seq
            or not all(isinstance(event.get(k), str) and event[k]
                       for k in ("kind", "author"))
            or not isinstance(event.get("body"), str)):
        return False
    parents = event.get("parents")
    if (not isinstance(parents, list)
            or any(not isinstance(p, str) or not EVENT_ID.fullmatch(p) for p in parents)
            or len(parents) != len(set(parents))):
        return False
    kind = event["kind"]
    if kind in ("board.create", "board.message"):
        data = json.loads(event["body"])
        if not isinstance(data, dict):
            return False
        if not isinstance(data.get("title"), str) or not 1 <= len(data["title"]) <= 100:
            return False
        if kind == "board.message":
            board = data.get("board_id")
            if not isinstance(board, str) or not EVENT_ID.fullmatch(board):
                return False
            if not isinstance(data.get("body"), str) or not 1 <= len(data["body"]) <= 4000:
                return False
            parent = data.get("parent")
            if parent is not None and (not isinstance(parent, str) or not EVENT_ID.fullmatch(parent)):
                return False
            if parents != ([parent] if parent else []):
                return False
        elif parents:
            return False
    return True


def damaged_events(db):
    """Inspect stored hashes, envelope structure and known board payloads."""
    bad = []
    for eid, raw, seq in db.execute(
            "SELECT id, CAST(envelope AS BLOB), received_seq FROM events"):
        try:
            event = json.loads(bytes(raw).decode("utf-8"))
            if not valid_envelope(event, seq) or event_id(event) != eid:
                bad.append(eid)
        except (ValueError, TypeError, RecursionError):
            bad.append(eid)
    return bad


class EventStore:
    def __init__(self, path, readonly=False):
        """readonly: open an existing journal without creating or changing anything
        (no new file, no events table, no journal_mode switch)."""
        self.path = str(Path(path))
        if readonly:
            if not Path(path).is_file():
                raise JournalError(f"no journal at {self.path}")
            self.db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
            try:
                found = self.db.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='events'").fetchone()
            except sqlite3.Error as exc:
                self.db.close()
                raise JournalError("not a readable SQLite journal") from exc
            if not found:
                self.db.close()
                raise JournalError("not a RadNet journal (no events table)")
            return
        self.db = sqlite3.connect(self.path)
        try:
            self.db.execute("PRAGMA foreign_keys=ON")
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA busy_timeout=5000")
            self.db.execute("""CREATE TABLE IF NOT EXISTS events (
                id TEXT PRIMARY KEY,
                envelope TEXT NOT NULL,
                received_seq INTEGER NOT NULL UNIQUE
            )""")
            self.db.commit()
        except sqlite3.Error:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def append(self, kind, author, body, parents=None):
        if not kind or not author or not isinstance(body, str):
            raise ValueError("kind and author required; body must be text")
        parents = list(parents or [])
        if any(not isinstance(p, str) or not EVENT_ID.fullmatch(p) for p in parents) or len(parents) != len(set(parents)):
            raise ValueError("parents must be unique SHA-256 identifiers (64 lowercase hex)")
        # Local sequence is an ordering of receipt, NOT proof of causal or wall-clock order.
        # Only the transaction owner may commit or roll back. A caller joining
        # validation and multiple writes must retain control of that transaction.
        owns_transaction = not self.db.in_transaction
        try:
            if owns_transaction:
                self.db.execute("BEGIN IMMEDIATE")
            if damaged_events(self.db):
                raise JournalDegraded(DEGRADED_NOTICE)
            seq = self.db.execute("SELECT COALESCE(MAX(received_seq), 0)+1 FROM events").fetchone()[0]
            envelope = {"schema": 1, "kind": kind, "author": author, "body": body, "parents": sorted(parents), "local_seq": seq}
            if not valid_envelope(envelope, seq):
                raise ValueError("Invalid event structure")
            eid = event_id(envelope)
            self.db.execute("INSERT INTO events(id, envelope, received_seq) VALUES(?,?,?)", (eid, canonical(envelope), seq))
            if owns_transaction:
                self.db.commit()
        except BaseException:
            if owns_transaction and self.db.in_transaction:
                self.db.rollback()
            raise
        return eid

    def get(self, eid):
        row = self.db.execute("SELECT envelope FROM events WHERE id=?", (eid,)).fetchone()
        return json.loads(row[0]) if row else None

    def list(self, limit=50):
        if not 1 <= limit <= 1000:
            raise ValueError("limit must be 1..1000")
        return [{"id": eid, **json.loads(data)} for eid, data in self.db.execute(
            "SELECT id,envelope FROM events ORDER BY received_seq DESC LIMIT ?", (limit,))]

    def verify(self):
        """IDs of records failing hash or structural validation."""
        return damaged_events(self.db)
