"""Append-only local event store. No cryptographic identity or federation yet."""
import hashlib
import json
import os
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


def damaged_events(db, *, log_chains=None):
    """Inspect stored hashes, structures and log chains in receipt order."""
    from .captains_log import validate_log_event

    require_journal_schema(db)
    bad = []
    chains = {} if log_chains is None else log_chains
    for eid, raw, seq in db.execute(
            "SELECT id, CAST(envelope AS BLOB), received_seq FROM events ORDER BY received_seq"):
        try:
            event = json.loads(bytes(raw).decode("utf-8"))
            if not valid_envelope(event, seq) or event_id(event) != eid:
                bad.append(eid)
                continue
            if event["kind"] in ("log.create", "log.correct"):
                validate_log_event(eid, event, seq, chains)
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
            bad.append(eid)
    return bad


def require_journal_schema(db):
    """Recognize the legacy journal schema without changing the database."""
    table = db.execute(
        "SELECT type FROM sqlite_master WHERE name='events'").fetchone()
    if table != ("table",):
        raise JournalError("not a RadNet journal (no events table); original preserved")
    columns = db.execute("PRAGMA table_info(events)").fetchall()
    expected = [("id", "TEXT", 0, 1), ("envelope", "TEXT", 1, 0),
                ("received_seq", "INTEGER", 1, 0)]
    actual = [(row[1], row[2].upper(), row[3], row[5]) for row in columns]
    if actual != expected:
        raise JournalError("Unrecognized RadNet journal schema; original preserved")
    # The legacy schema has no triggers on events. An unknown trigger could
    # mutate preserved records during an otherwise valid append.
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='trigger' AND tbl_name='events'").fetchone():
        raise JournalError("Unrecognized journal triggers; original preserved")
    # Check uniqueness on receipt sequence without trusting index names.
    unique_sequence = False
    for index in db.execute("PRAGMA index_list(events)"):
        if index[2] and not index[4]:
            fields = db.execute(
                "SELECT name FROM pragma_index_info(?) ORDER BY seqno",
                (index[1],)).fetchall()
            if fields == [("received_seq",)]:
                unique_sequence = True
    if not unique_sequence:
        raise JournalError("Journal receipt sequence constraint missing; original preserved")


class EventStore:
    def __init__(self, path, readonly=False):
        """Open an existing recognized journal or explicitly initialize a missing one."""
        path = Path(path)
        self.path = str(path)
        uri = path.absolute().as_uri()
        self.db = None
        created = False
        try:
            if readonly and not path.is_file():
                raise JournalError(f"no journal at {self.path}")
            if not readonly:
                # Exclusive creation prevents treating an existing empty file as new.
                try:
                    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                except FileExistsError:
                    pass
                else:
                    os.close(fd)
                    created = True
            if not created:
                # Inspect before a writable connection or persistent PRAGMA.
                reader = sqlite3.connect(uri + "?mode=ro", uri=True)
                try:
                    require_journal_schema(reader)
                finally:
                    reader.close()
            self.db = sqlite3.connect(
                uri + ("?mode=ro" if readonly else "?mode=rw"), uri=True)
            if readonly:
                require_journal_schema(self.db)
                return
            self.db.execute("PRAGMA foreign_keys=ON")
            self.db.execute("PRAGMA busy_timeout=5000")
            self.db.execute("BEGIN IMMEDIATE")
            if created:
                self.db.execute("""CREATE TABLE events (
                    id TEXT PRIMARY KEY,
                    envelope TEXT NOT NULL,
                    received_seq INTEGER NOT NULL UNIQUE
                )""")
            else:
                require_journal_schema(self.db)
            self.db.commit()
            # Do not change journal mode on existing media merely by opening it.
            if created:
                self.db.execute("PRAGMA journal_mode=WAL")
        except (sqlite3.Error, OSError, JournalError):
            if self.db is not None:
                self.db.close()
            # Never unlink a file after failed initialization; preserve for inspection.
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
            log_chains = {}
            if damaged_events(self.db, log_chains=log_chains):
                raise JournalDegraded(DEGRADED_NOTICE)
            seq = self.db.execute("SELECT COALESCE(MAX(received_seq), 0)+1 FROM events").fetchone()[0]
            envelope = {"schema": 1, "kind": kind, "author": author, "body": body, "parents": sorted(parents), "local_seq": seq}
            if not valid_envelope(envelope, seq):
                raise ValueError("Invalid event structure")
            eid = event_id(envelope)
            if kind in ("log.create", "log.correct"):
                from .captains_log import validate_log_event
                try:
                    validate_log_event(eid, envelope, seq, log_chains)
                except (ValueError, TypeError, KeyError, AttributeError, RecursionError) as exc:
                    raise ValueError("Invalid log event or correction chain") from exc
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
