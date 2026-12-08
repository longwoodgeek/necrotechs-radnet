"""Local recovery codes. No remote authentication or authorization grant."""
import hashlib
import re
import secrets
import sqlite3

from .credentials import Credentials, derive
from .members import MemberError, now

BATCH_SIZE = 8


def code_digest(code):
    if not isinstance(code, str) or not re.fullmatch(r"[0-9a-f]{64}", code):
        raise MemberError("Invalid recovery code")
    return hashlib.sha256(bytes.fromhex(code)).digest()


class Recovery:
    def __init__(self, members):
        self.members = members
        self.db = members.db
        self.credentials = Credentials(members)

    def initialize(self):
        """Additive schema; requires the existing credential extension."""
        with self.members.transaction():
            self.db.execute("SELECT member_uuid FROM credentials_v1 LIMIT 0")
            self.db.execute("""CREATE TABLE IF NOT EXISTS recovery_codes_v1 (
                member_uuid TEXT NOT NULL REFERENCES credentials_v1(member_uuid)
                    ON DELETE CASCADE,
                digest BLOB NOT NULL UNIQUE CHECK(typeof(digest)='blob' AND length(digest)=32),
                PRIMARY KEY(member_uuid,digest))""")
            self.db.execute("""CREATE TABLE IF NOT EXISTS recovery_audit_v1 (
                event_id INTEGER PRIMARY KEY,
                member_uuid TEXT NOT NULL REFERENCES identities(member_uuid),
                action TEXT NOT NULL CHECK(action IN ('issued','recovered')),
                occurred_at TEXT NOT NULL)""")
            self.db.execute("""CREATE TRIGGER IF NOT EXISTS recovery_credential_delete_v1
                AFTER DELETE ON credentials_v1 BEGIN
                DELETE FROM recovery_codes_v1 WHERE member_uuid=OLD.member_uuid;
                END""")

    def _record(self, member):
        row = self.credentials._verification_record(member)
        if row is None:
            return None
        algorithm, salt, digest, created = tuple(row)
        if (algorithm != "scrypt-v1" or type(salt) is not bytes or len(salt) != 32
                or type(digest) is not bytes or len(digest) != 32
                or not isinstance(created, str) or not created):
            return None
        return tuple(row)

    def _has_code(self, member, digest):
        return self.db.execute(
            "SELECT 1 FROM recovery_codes_v1 WHERE member_uuid=? AND digest=?",
            (member, digest)).fetchone() is not None

    def _audit(self, member, action):
        self.db.execute(
            "INSERT INTO recovery_audit_v1(member_uuid,action,occurred_at) VALUES(?,?,?)",
            (member, action, now()))

    def issue(self, member, password):
        """Return one new batch only after commit; None on failure."""
        try:
            before = self._record(member)
            if before is None:
                return None
            if not secrets.compare_digest(derive(password, before[1]), before[2]):
                return None
            codes = tuple(secrets.token_hex(32) for _ in range(BATCH_SIZE))
            with self.members.transaction():
                if self._record(member) != before:
                    return None
                self.db.execute("DELETE FROM recovery_codes_v1 WHERE member_uuid=?", (member,))
                self.db.executemany(
                    "INSERT INTO recovery_codes_v1 VALUES(?,?)",
                    [(member, code_digest(code)) for code in codes])
                self._audit(member, "issued")
            return codes
        except (MemberError, sqlite3.Error, ValueError, MemoryError, OverflowError):
            return None

    def recover(self, member, code, new_password):
        """Atomically replace credentials and invalidate every code in the batch."""
        try:
            digest = code_digest(code)
            before = self._record(member)
            if before is None or not self._has_code(member, digest):
                return False
            salt = secrets.token_bytes(32)
            replacement = derive(new_password, salt)
            with self.members.transaction():
                if self._record(member) != before or not self._has_code(member, digest):
                    return False
                # Delete all codes explicitly as well as via the credential FK.
                self.db.execute("DELETE FROM recovery_codes_v1 WHERE member_uuid=?", (member,))
                self.db.execute("DELETE FROM credentials_v1 WHERE member_uuid=?", (member,))
                self.db.execute("INSERT INTO credentials_v1 VALUES(?,?,?,?,?)",
                                (member, "scrypt-v1", salt, replacement, now()))
                self._audit(member, "recovered")
            return True
        except (MemberError, sqlite3.Error, ValueError, MemoryError, OverflowError):
            return False
