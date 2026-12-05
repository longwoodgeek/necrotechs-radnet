"""Local bounded message-board service. Authors are unverified."""
import json
import sqlite3
import unicodedata
from contextlib import closing
from pathlib import Path
from .core import EventStore, kind_marker, JournalError, JournalDegraded

BOARD_LIMIT = 100
PAGE_SIZE = 10
ORIGIN_LIMIT = 220


class BoardError(ValueError):
    pass


def bounded(value, name, limit):
    if not isinstance(value, str):
        raise BoardError(f"{name} must be 1..{limit} characters")
    value = value.strip()
    if not value or len(value) > limit:
        raise BoardError(f"{name} must be 1..{limit} characters")
    # Cc covers C0, DEL and C1 (8-bit CSI); Cf covers bidi overrides; Cs lone surrogates.
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs") and ch not in "\n\t" for ch in value):
        raise BoardError(f"{name} contains control characters")
    return value


def _body(event):
    """The decoded JSON object in an event body, or None for anything else."""
    try:
        data = json.loads(event["body"])
    except (ValueError, KeyError, TypeError, RecursionError):
        return None
    return data if isinstance(data, dict) else None


def _title(data):
    title = data.get("title")
    return title if isinstance(title, str) and 0 < len(title) <= 100 else None


class Boards:
    def __init__(self, path):
        self.path = Path(path)

    def _rows(self, db, kinds):
        """(id, envelope) of the given kinds in receipt order, from one connection."""
        markers = [kind_marker(k) for k in kinds]
        where = " OR ".join("instr(envelope, ?) > 0" for _ in markers)
        rows = db.execute(f"SELECT id,envelope FROM events WHERE {where} ORDER BY received_seq", markers)
        result = []
        for eid, data in rows:
            try:
                event = json.loads(data)
            except (ValueError, RecursionError):
                continue
            if isinstance(event, dict) and event.get("kind") in kinds:
                result.append((eid, event))
        return result

    def _read(self, kinds=None):
        if not self.path.is_file():
            return []
        try:
            with closing(sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
                if kinds is None:
                    rows = db.execute("SELECT id,envelope FROM events ORDER BY received_seq").fetchall()
                    return [(eid, json.loads(data)) for eid, data in rows]
                return self._rows(db, kinds)
        except (sqlite3.Error, OSError, ValueError, RecursionError) as exc:
            raise BoardError("Journal unavailable") from exc

    def events(self):
        return self._read()

    @staticmethod
    def _boards_from(rows):
        result = []
        for eid, event in rows:
            if event.get("kind") != "board.create":
                continue
            data = _body(event)
            if data is not None and _title(data):
                origin = data.get("origin")
                result.append({"id": eid, "title": data["title"],
                               "origin": origin if isinstance(origin, str) else None})
        return result

    def boards(self):
        return self._boards_from(self._read(("board.create",)))[:BOARD_LIMIT]

    def _board_messages(self, board_id):
        rows = self._read(("board.create", "board.message"))
        if board_id not in {b["id"] for b in self._boards_from(rows)[:BOARD_LIMIT]}:
            raise BoardError("Unknown board")
        messages = []
        for eid, event in rows:
            if event.get("kind") != "board.message":
                continue
            data = _body(event)
            if data is None or data.get("board_id") != board_id:
                continue
            if not isinstance(data.get("title"), str) or not isinstance(data.get("body"), str):
                continue
            messages.append({"id": eid, "author": event.get("author", "?"),
                             "title": data["title"], "body": data["body"],
                             "parent": data.get("parent"),
                             "origin": data.get("origin") if isinstance(data.get("origin"), str) else None,
                             "parent_missing": bool(data.get("parent_origin")) and not data.get("parent")})
        return messages

    def messages(self, board_id, page=1):
        if type(page) is not int or not 1 <= page <= 10000:
            raise BoardError("Page out of range")
        start = (page - 1) * PAGE_SIZE
        return self._board_messages(board_id)[start:start + PAGE_SIZE]

    def pages(self, board_id):
        """Number of pages a board's messages fill (at least 1)."""
        return max(1, -(-len(self._board_messages(board_id)) // PAGE_SIZE))

    def page_for_event(self, board_id, eid):
        """Locate a specific post in receipt order, not the latest page."""
        for index, message in enumerate(self._board_messages(board_id)):
            if message["id"] == eid:
                page = index // PAGE_SIZE + 1
                if page > 10000:
                    raise BoardError("Saved post is beyond the supported page range")
                return page
        raise BoardError("Post not found on this board")

    def _write(self, kind, author, body, parents, check):
        """Append under the write lock; check(db) runs inside the same transaction, so
        limits and reply targets cannot change between the check and the append."""
        store = None
        try:
            store = EventStore(self.path)
            store.db.execute("BEGIN IMMEDIATE")
            check(store.db)
            eid = store.append(kind, author, body, parents)
            store.db.commit()
            return eid
        except JournalError as exc:
            raise BoardError(str(exc)) from exc
        except (sqlite3.Error, OSError) as exc:
            raise BoardError("Journal write unavailable") from exc
        finally:
            if store is not None:
                if store.db.in_transaction:
                    store.db.rollback()
                store.close()

    def create_board(self, title, author, origin=None):
        title = bounded(title, "title", 100)
        author = bounded(author, "author", 32)

        def check(db):
            if len(self._boards_from(self._rows(db, ("board.create",)))) >= BOARD_LIMIT:
                raise BoardError("Board limit reached")
        payload = {"title": title}
        if origin is not None:
            payload["origin"] = bounded(origin, "origin", ORIGIN_LIMIT)
        return self._write("board.create", author, json.dumps(payload), [], check)

    def post(self, board_id, author, title, body, parent=None, origin=None, parent_origin=None):
        author = bounded(author, "author", 32)
        title = bounded(title, "title", 100)
        body = bounded(body, "body", 4000)
        # Read-only first, so posting to an unknown board never creates a journal.
        if board_id not in {b["id"] for b in self.boards()}:
            raise BoardError("Unknown board")

        def check(db):
            if board_id not in {b["id"] for b in self._boards_from(self._rows(db, ("board.create",)))[:BOARD_LIMIT]}:
                raise BoardError("Unknown board")
            if parent is None:
                return
            row = db.execute("SELECT envelope FROM events WHERE id=?", (parent,)).fetchone()
            try:
                target = json.loads(row[0]) if row else None
            except (ValueError, RecursionError):
                target = None
            if not isinstance(target, dict) or target.get("kind") != "board.message":
                raise BoardError("Reply target missing")
            data = _body(target)
            if data is None:
                raise BoardError("Invalid reply target")
            if data.get("board_id") != board_id:
                raise BoardError("Reply target belongs to another board")
        payload = {"board_id": board_id, "title": title, "body": body, "parent": parent}
        if origin is not None:
            payload["origin"] = bounded(origin, "origin", ORIGIN_LIMIT)
        if parent_origin is not None:
            payload["parent_origin"] = bounded(parent_origin, "parent origin", ORIGIN_LIMIT)
        return self._write("board.message", author, json.dumps(payload, ensure_ascii=False),
                           [parent] if parent else [], check)
