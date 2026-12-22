"""A1.3 single-process trusted-local session registry; no authorization."""
from dataclasses import dataclass, field
import math
import os
from pathlib import Path
from contextlib import closing
import secrets
import sqlite3
import threading
import time
import weakref

from .authentication import Authentication
from .members import Members, MemberError, uid


@dataclass(eq=False)
class _Connection:
    """Server-owned identity object, never supplied by a remote client."""
    owner: object = field(repr=False)
    closed: bool = False


@dataclass(frozen=True)
class _Session:
    member: str
    generation: bytes = field(repr=False)
    context: _Connection = field(repr=False)
    idle: float
    absolute: float
    incarnation: object = field(default_factory=object, repr=False, compare=False)


class Sessions:
    """One registry per station per process. All interfaces must share it."""
    _owners = weakref.WeakValueDictionary()
    _owners_lock = threading.Lock()

    def __init__(self, path, station, *, per_member=4, capacity=32,
                 idle=900, lifetime=3600, clock=time.monotonic):
        self.station = uid(station)
        self.path = Path(path).resolve()
        if (type(per_member) is not int or type(capacity) is not int
                or not 1 <= per_member <= capacity <= 32):
            raise ValueError("Invalid session capacity")
        if (type(idle) not in (int, float) or type(lifetime) not in (int, float)
                or not math.isfinite(idle) or not math.isfinite(lifetime)
                or not 0 < idle <= lifetime <= 3600):
            raise ValueError("Invalid session lifetime")
        self.per_member = per_member
        self.capacity = capacity
        self.idle = idle
        self.lifetime = lifetime
        self.clock = clock
        self._lock = threading.Lock()
        self._sessions = {}
        self._pending = {}
        self._closed = False
        self._last_time = None
        self._pid = os.getpid()
        self._owner = object()
        self._key = (self._pid, self.station)
        with self._owners_lock:
            if self._owners.get(self._key) is not None:
                raise MemberError("Station already has a local session registry")
            self._owners[self._key] = self

    def _live(self):
        return not self._closed and os.getpid() == self._pid

    def _context(self, context):
        return (self._live() and type(context) is _Connection
                and context.owner is self._owner and not context.closed)

    def connection(self):
        with self._lock:
            if not self._live():
                return None
            return _Connection(self._owner)

    def _time(self):
        value = self.clock()
        if (type(value) not in (int, float) or not math.isfinite(value)
                or (self._last_time is not None and value < self._last_time)):
            # A clock fault invalidates all existing and pending admissions.
            self._sessions.clear()
            self._pending.clear()
            raise ValueError("Invalid monotonic clock")
        self._last_time = value
        return value

    def _expire(self, now):
        for handle, session in list(self._sessions.items()):
            if now >= min(session.idle, session.absolute):
                del self._sessions[handle]

    def _room(self, member, context):
        return (self._context(context) and context not in self._pending
                and not any(s.context is context for s in self._sessions.values())
                and len(self._sessions) + len(self._pending) < self.capacity
                and sum(s.member == member for s in self._sessions.values())
                + sum(p[0] == member for p in self._pending.values()) < self.per_member)

    def _generation(self, member):
        # Only standalone validation uses a read snapshot. Admission and
        # protected actions still recheck under their write transaction.
        with closing(Members(self.path, self.station, readonly=True)) as m:
            m.db.execute("BEGIN")
            snapshot = Authentication(m)._snapshot(member, propagate_db_error=True)
            return snapshot[0] if snapshot is not None else None

    def login(self, context, member, password):
        """Authenticate directly; never consume a caller-provided proof."""
        ticket = None
        try:
            member = uid(member)
            with self._lock:
                if not self._context(context):
                    return None
                self._expire(self._time())
                if not self._room(member, context):
                    return None
                ticket = object()
                self._pending[context] = (member, ticket)
            # No registry lock held during hashing or DB operations.
            m = Members(self.path, self.station)
            try:
                auth = Authentication(m)
                proof = auth.prove(member, password)
                if proof is None:
                    return None
                with m.transaction():
                    snapshot = auth._snapshot(member)
                    if (snapshot is None or snapshot[0] != proof.generation
                            or proof.station_uuid != self.station
                            or proof.member_uuid != member):
                        return None
                # An account change after this committed check is caught on use.
            finally:
                m.close()
            with self._lock:
                if (not self._context(context)
                        or self._pending.get(context) != (member, ticket)):
                    return None
                now = self._time()
                handle = secrets.token_bytes(32)
                if handle in self._sessions:
                    return None
                self._sessions[handle] = _Session(member, proof.generation,
                    context, now + self.idle, now + self.lifetime)
                del self._pending[context]
                return handle
        except (MemberError, sqlite3.Error, ValueError, TypeError, OSError,
                MemoryError, OverflowError):
            return None
        finally:
            if ticket is not None:
                with self._lock:
                    if self._pending.get(context) == (member, ticket):
                        del self._pending[context]

    def validate(self, context, handle, *, activity=False):
        """Return member UUID after fresh validation; never grant permissions.

        activity=True is reserved for trusted accepted meaningful activity.
        """
        if type(handle) is not bytes or len(handle) != 32 or type(activity) is not bool:
            return None
        try:
            with self._lock:
                if not self._context(context):
                    return None
                self._expire(self._time())
                session = self._sessions.get(handle)
                if session is None or session.context is not context:
                    return None
            try:
                generation = self._generation(session.member)
            except sqlite3.OperationalError as error:
                # Extended result codes carry the primary code in the low byte.
                # Deny without idle renewal. Next use must read fresh state.
                if (getattr(error, "sqlite_errorcode", -1) & 255) in (
                        sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                    return None
                raise
            with self._lock:
                if not self._context(context):
                    return None
                now = self._time()
                self._expire(now)
                current = self._sessions.get(handle)
                if (current is None or current.context is not context
                        or current.incarnation is not session.incarnation
                        or current.member != session.member
                        or current.generation != session.generation):
                    return None
                if generation != current.generation:
                    del self._sessions[handle]
                    return None
                if activity:
                    self._sessions[handle] = _Session(current.member,
                        current.generation, context,
                        min(current.absolute, max(current.idle, now + self.idle)),
                        current.absolute, current.incarnation)
                return current.member
        except (MemberError, sqlite3.Error, ValueError, TypeError, OSError,
                MemoryError, OverflowError):
            # Do not remove a replacement session on an old request failure.
            with self._lock:
                current = self._sessions.get(handle)
                if (current is not None and "session" in locals()
                        and session is not None and current.context is context
                        and current.incarnation is session.incarnation):
                    del self._sessions[handle]
            return None

    def _capture(self, context, handle):
        """Internal incarnation snapshot before waiting for a DB transaction."""
        if type(handle) is not bytes or len(handle) != 32:
            return None
        with self._lock:
            if not self._context(context):
                return None
            self._expire(self._time())
            session = self._sessions.get(handle)
            return session if session is not None and session.context is context else None

    def _revalidate_locked(self, members, context, handle, captured):
        """Internal helper: caller owns DB write transaction AND registry lock.

        No authority or commit capability returned. Only for trusted integration.
        A mere in_transaction flag cannot prove write-lock ownership; dispatcher
        must acquire BEGIN IMMEDIATE itself, on the registry connection.
        """
        if (type(members) is not Members or not members.db.in_transaction
                or members.station_uuid != self.station
                or type(captured) is not _Session or type(handle) is not bytes
                or len(handle) != 32 or not self._context(context)):
            return None
        # Check the main path and reject attachments. This cannot prove
        # open-file identity across a live replacement. Freeze before restore.
        databases = {row[1]: row[2] for row in members.db.execute("PRAGMA database_list")}
        if databases.keys() - {"main", "temp"}:
            return None
        filename = databases.get("main")
        if not filename or Path(filename).resolve() != self.path:
            return None
        self._expire(self._time())
        current = self._sessions.get(handle)
        if (current is None or current.context is not context
                or current.incarnation is not captured.incarnation
                or current.member != captured.member
                or current.generation != captured.generation):
            return None
        snapshot = Authentication(members)._snapshot(current.member)
        if snapshot is None or snapshot[0] != current.generation:
            del self._sessions[handle]
            return None
        self._expire(self._time())
        return current.member if self._sessions.get(handle) is current else None

    def logout(self, context, handle):
        with self._lock:
            if not self._context(context) or type(handle) is not bytes:
                return False
            session = self._sessions.get(handle)
            if session is None or session.context is not context:
                return False
            del self._sessions[handle]
            return True

    def disconnect(self, context):
        with self._lock:
            if not self._context(context):
                return False
            context.closed = True
            self._pending.pop(context, None)
            for handle, session in list(self._sessions.items()):
                if session.context is context:
                    del self._sessions[handle]
            return True

    def prune(self):
        """Revalidate without holding the lock across DB reads.

        A clock fault clears the registry and raises ValueError to the scheduler.
        """
        with self._lock:
            if not self._live():
                return
            self._expire(self._time())
            entries = [(s.context, h) for h, s in self._sessions.items()]
        for context, handle in entries:
            self.validate(context, handle)

    def close(self):
        with self._lock:
            self._closed = True
            self._sessions.clear()
            self._pending.clear()
        with self._owners_lock:
            if self._owners.get(self._key) is self:
                del self._owners[self._key]
