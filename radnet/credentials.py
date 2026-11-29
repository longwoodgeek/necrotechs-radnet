"""C1 credential storage; trusted local API, not a remote authentication boundary."""
import hashlib
import sqlite3
import secrets
import threading
from .members import MemberError, uid, now

N, R, P = 131072, 8, 1
_SLOT = threading.BoundedSemaphore(1)

def derive(password, salt):
    if not isinstance(password, str) or not 15 <= len(password) <= 256:
        raise MemberError('Password must contain 15 to 256 characters')
    try:
        raw = password.encode('utf-8')
    except UnicodeError:
        raise MemberError('Invalid password encoding') from None
    if not _SLOT.acquire(blocking=False):
        raise MemberError('Credential processing busy')
    try:
        return hashlib.scrypt(raw, salt=salt, n=N, r=R, p=P,
                              dklen=32, maxmem=256*1024*1024)
    finally:
        _SLOT.release()

class Credentials:
    def __init__(self, members):
        self.members = members
        self.db = members.db

    def initialize(self):
        # Additive extension: preserve membership schema version and all rows.
        with self.members.transaction():
            self.db.execute('''CREATE TABLE IF NOT EXISTS credentials_v1 (
                member_uuid TEXT PRIMARY KEY NOT NULL REFERENCES identities(member_uuid),
                algorithm TEXT NOT NULL CHECK(algorithm='scrypt-v1'),
                salt BLOB NOT NULL CHECK(length(salt)=32),
                digest BLOB NOT NULL CHECK(length(digest)=32),
                created_at TEXT NOT NULL)''')
            self.db.execute('''CREATE TRIGGER IF NOT EXISTS credential_human_v1
                BEFORE INSERT ON credentials_v1 WHEN NOT EXISTS (
                SELECT 1 FROM identities JOIN member_profiles USING(member_uuid)
                WHERE member_uuid=NEW.member_uuid AND identity_type='human'
                AND account_status='active' AND security_locked=0 AND login_name IS NOT NULL)
                BEGIN SELECT RAISE(ABORT,'Ineligible credential identity'); END''')
            self.db.execute('''CREATE TRIGGER IF NOT EXISTS credential_immutable_v1
                BEFORE UPDATE ON credentials_v1 BEGIN SELECT RAISE(ABORT,'Credential replacement not enabled'); END''')
            self.db.execute('''CREATE TRIGGER IF NOT EXISTS credential_revoke_v1
                AFTER UPDATE OF account_status ON identities WHEN NEW.account_status='revoked'
                BEGIN DELETE FROM credentials_v1 WHERE member_uuid=NEW.member_uuid; END''')

    def _eligible(self, member):
        row = self.members.get(uid(member))
        if not row or row['identity_type']!='human' or row['account_status']!='active' or row['security_locked']:
            raise MemberError('Ineligible credential identity')

    def enroll(self, member, password):
        self._eligible(member)
        if self.db.execute('SELECT 1 FROM credentials_v1 WHERE member_uuid=?',(member,)).fetchone():
            raise MemberError('Credential already exists')
        salt = secrets.token_bytes(32)
        digest = derive(password, salt)
        with self.members.transaction():
            self._eligible(member)
            if self.db.execute('SELECT 1 FROM credentials_v1 WHERE member_uuid=?',(member,)).fetchone():
                raise MemberError('Credential already exists')
            self.db.execute('INSERT INTO credentials_v1 VALUES(?,?,?,?,?)',
                            (member,'scrypt-v1',salt,digest,now()))

    def _verification_record(self, member):
        return self.db.execute("""SELECT c.algorithm,c.salt,c.digest,c.created_at
            FROM credentials_v1 c JOIN identities i USING(member_uuid)
            JOIN member_profiles p USING(member_uuid)
            WHERE c.member_uuid=? AND i.identity_type='human'
            AND i.account_status='active' AND i.security_locked=0
            AND p.login_name IS NOT NULL""", (uid(member),)).fetchone()

    def verify(self, member, password):
        """Trusted local verification only; no session or authorization grant."""
        try:
            row = self._verification_record(member)
            if row is None:
                return False
            algorithm, salt, digest, created_at = tuple(row)
            if (algorithm != 'scrypt-v1' or type(salt) is not bytes
                    or len(salt) != 32 or type(digest) is not bytes
                    or len(digest) != 32 or not isinstance(created_at, str)
                    or not created_at):
                return False
            candidate = derive(password, salt)
            if not secrets.compare_digest(candidate, digest):
                return False
            with self.members.transaction():
                current = self._verification_record(member)
                return current is not None and tuple(current) == tuple(row)
        except (MemberError, sqlite3.Error, ValueError, MemoryError, OverflowError):
            return False

    def replace_password(self, member, current_password, new_password):
        """Atomic local password change; no recovery or lock clearing."""
        try:
            row = self._verification_record(member)
            if row is None:
                return False
            algorithm, salt, digest, created_at = tuple(row)
            if (algorithm != 'scrypt-v1' or type(salt) is not bytes
                    or len(salt) != 32 or type(digest) is not bytes
                    or len(digest) != 32 or not isinstance(created_at, str)
                    or not created_at):
                return False
            if not secrets.compare_digest(derive(current_password, salt), digest):
                return False
            new_salt = secrets.token_bytes(32)
            new_digest = derive(new_password, new_salt)
            with self.members.transaction():
                current = self._verification_record(member)
                if current is None or tuple(current) != tuple(row):
                    return False
                self.db.execute('DELETE FROM credentials_v1 WHERE member_uuid=?', (member,))
                self.db.execute('INSERT INTO credentials_v1 VALUES(?,?,?,?,?)',
                                (member, 'scrypt-v1', new_salt, new_digest, now()))
            return True
        except (MemberError, sqlite3.Error, ValueError, MemoryError, OverflowError):
            return False
