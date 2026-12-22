"""Local membership storage. Trusted local API only; not an authorization boundary."""
import os
import re
import sqlite3
import uuid
import unicodedata
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

class MemberError(ValueError):
    pass

def uid(value):
    try:
        if str(uuid.UUID(value)) == value:
            return value
    except (ValueError, TypeError, AttributeError):
        pass
    raise MemberError('Invalid canonical UUID')

def now():
    return datetime.now(timezone.utc).isoformat()

def label(value, limit=64):
    if not isinstance(value, str) or not value.strip() or len(value)>limit or any(unicodedata.category(c).startswith('C') for c in value):
        raise MemberError('Invalid text')
    return value.strip()

SCHEMA = '''
CREATE TABLE registry_metadata (singleton INTEGER PRIMARY KEY CHECK(singleton=1), schema_version INTEGER NOT NULL, station_uuid TEXT NOT NULL, created_at TEXT NOT NULL, next_member_number INTEGER NOT NULL CHECK(next_member_number>=1));
CREATE TABLE identities (member_uuid TEXT PRIMARY KEY NOT NULL, member_number INTEGER UNIQUE NOT NULL, identity_type TEXT NOT NULL, account_status TEXT NOT NULL CHECK(account_status IN ('active','suspended','revoked')), security_locked INTEGER NOT NULL DEFAULT 0 CHECK(security_locked IN (0,1)), created_at TEXT NOT NULL, revoked_at TEXT, CHECK((identity_type='human' AND member_number>=0) OR (identity_type='system' AND member_number<0)), CHECK((account_status='revoked')=(revoked_at IS NOT NULL)));
CREATE TABLE login_reservations (login_name TEXT PRIMARY KEY NOT NULL);
CREATE TABLE member_profiles (member_uuid TEXT PRIMARY KEY REFERENCES identities(member_uuid), login_name TEXT UNIQUE REFERENCES login_reservations(login_name), display_name TEXT NOT NULL, home_station_uuid TEXT NOT NULL);
CREATE TABLE recognitions (recognition_uuid TEXT PRIMARY KEY, member_uuid TEXT NOT NULL REFERENCES member_profiles(member_uuid) ON DELETE CASCADE, recognition_type TEXT NOT NULL, title TEXT NOT NULL, citation TEXT NOT NULL, awarded_by TEXT NOT NULL REFERENCES identities(member_uuid), awarded_at TEXT NOT NULL, issuing_station_uuid TEXT NOT NULL);
CREATE TRIGGER no_identity_delete BEFORE DELETE ON identities BEGIN SELECT RAISE(ABORT,'Permanent identity'); END;
CREATE TRIGGER immutable_identity BEFORE UPDATE ON identities WHEN NEW.member_uuid<>OLD.member_uuid OR NEW.member_number<>OLD.member_number OR NEW.identity_type<>OLD.identity_type OR NEW.created_at<>OLD.created_at OR OLD.account_status='revoked' BEGIN SELECT RAISE(ABORT,'Immutable identity'); END;
CREATE TRIGGER no_login_delete BEFORE DELETE ON login_reservations BEGIN SELECT RAISE(ABORT,'Reserved login'); END;
CREATE TRIGGER no_login_update BEFORE UPDATE ON login_reservations BEGIN SELECT RAISE(ABORT,'Reserved login'); END;
CREATE TRIGGER no_system_login BEFORE INSERT ON member_profiles WHEN NEW.login_name IS NOT NULL AND (SELECT identity_type FROM identities WHERE member_uuid=NEW.member_uuid)='system' BEGIN SELECT RAISE(ABORT,'System login prohibited'); END;
CREATE TRIGGER no_system_login_update BEFORE UPDATE ON member_profiles WHEN NEW.login_name IS NOT NULL AND (SELECT identity_type FROM identities WHERE member_uuid=NEW.member_uuid)='system' BEGIN SELECT RAISE(ABORT,'System login prohibited'); END;
'''

def require_known_triggers(db, tables, definitions):
    """Check by target, including connection-local triggers on main tables."""
    placeholders = ",".join("?" for _ in tables)
    for catalog in ("sqlite_master", "sqlite_temp_master"):
        rows = db.execute(
            f"SELECT name,sql FROM {catalog} WHERE type='trigger' "
            f"AND tbl_name COLLATE NOCASE IN ({placeholders})", tuple(tables))
        for name, sql in rows:
            if catalog == "sqlite_temp_master" or not sql or definitions.get(name) != sql:
                raise MemberError("Unexpected trigger on protected table")


def require_constraints(db):
    for pragma, expected in (("foreign_keys", 1), ("ignore_check_constraints", 0)):
        row = db.execute("PRAGMA " + pragma).fetchone()
        if row is None or row[0] != expected:
            raise MemberError("Constraint enforcement required")


class Members:
    @classmethod
    def initialize(cls, path, station_uuid):
        uid(station_uuid)
        path=Path(path)
        fd=os.open(path, os.O_CREAT|os.O_EXCL|os.O_WRONLY, 0o600)
        os.close(fd)
        db=sqlite3.connect(path)
        try:
            db.executescript('BEGIN IMMEDIATE;'+SCHEMA)
            db.execute('INSERT INTO registry_metadata VALUES(1,1,?,?,1)', (station_uuid,now()))
            db.commit()
        finally:
            db.close()
        return cls(path,station_uuid)

    def __init__(self,path,station_uuid, *, readonly=False):
        self.station_uuid=uid(station_uuid)
        mode = 'ro' if readonly else 'rw'
        self.db=sqlite3.connect(Path(path).resolve().as_uri()+'?mode='+mode,
                                uri=True,timeout=0.25 if readonly else 10)
        self.db.row_factory=sqlite3.Row
        try:
            self.db.execute('PRAGMA foreign_keys=ON')
            row=self.db.execute('SELECT * FROM registry_metadata WHERE singleton=1').fetchone()
            if not row or row['schema_version']!=1 or row['station_uuid']!=station_uuid:
                raise MemberError('Registry schema or station mismatch')
            if not readonly:
                self.db.execute('PRAGMA journal_mode=WAL')
        except BaseException:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    @contextmanager
    def transaction(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def _insert(self,number,kind,login,display,home):
        if kind=="human" and login is None: raise MemberError("Human login required")
        member=str(uuid.uuid4())
        display=label(display)
        if login is not None:
            if not isinstance(login,str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{1,32}',login):
                raise MemberError('Invalid login name')
            login=login.lower()
            self.db.execute('INSERT INTO login_reservations VALUES(?)',(login,))
        self.db.execute('INSERT INTO identities VALUES(?,?,?,?,0,?,NULL)',(member,number,kind,'active',now()))
        self.db.execute('INSERT INTO member_profiles VALUES(?,?,?,?)',(member,login,display,home))
        return member

    def provision_sysop(self,login,display):
        with self.transaction():
            return self._insert(0,'human',login,display,self.station_uuid)

    def register_system(self,number,display):
        if type(number) is not int or number>=0:
            raise MemberError('Negative system number required')
        with self.transaction():
            return self._insert(number,'system',None,display,self.station_uuid)

    def allocate(self,login,display):
        with self.transaction():
            founder=self.db.execute('SELECT 1 FROM identities WHERE member_number=0 AND account_status<>\'revoked\'').fetchone()
            if not founder:
                raise MemberError('Founding SysOp required')
            number=self.db.execute('SELECT next_member_number FROM registry_metadata').fetchone()[0]
            maximum=self.db.execute('SELECT COALESCE(MAX(member_number),0) FROM identities').fetchone()[0]
            if number<=maximum:
                raise MemberError('Allocation counter inconsistent')
            member=self._insert(number,'human',login,display,self.station_uuid)
            self.db.execute('UPDATE registry_metadata SET next_member_number=?',(number+1,))
            return member

    def get(self,member):
        row=self.db.execute('SELECT i.*,p.display_name,p.home_station_uuid FROM identities i LEFT JOIN member_profiles p USING(member_uuid) WHERE i.member_uuid=?',(uid(member),)).fetchone()
        return dict(row) if row else None

    def by_number(self,number):
        row=self.db.execute('SELECT member_uuid FROM identities WHERE member_number=?',(number,)).fetchone()
        return self.get(row[0]) if row else None

    def _live(self,member):
        row=self.get(member)
        if not row or row['account_status']=='revoked':
            raise MemberError('Unknown or revoked identity')
        return row

    def set_display(self,member,display):
        with self.transaction():
            self._live(member)
            self.db.execute('UPDATE member_profiles SET display_name=? WHERE member_uuid=?',(label(display),member))

    def suspend(self,member,suspended=True):
        if type(suspended) is not bool: raise MemberError('Boolean required')
        with self.transaction():
            row=self._live(member)
            if row['member_number']==0: raise MemberError('Founder recovery policy pending')
            self.db.execute('UPDATE identities SET account_status=? WHERE member_uuid=?',('suspended' if suspended else 'active',member))

    def lock(self,member,locked=True):
        if type(locked) is not bool: raise MemberError('Boolean required')
        with self.transaction():
            if self._live(member)['identity_type']!='human': raise MemberError('Not a human account')
            self.db.execute('UPDATE identities SET security_locked=? WHERE member_uuid=?',(int(locked),member))

    def revoke(self,member):
        with self.transaction():
            if self._live(member)['member_number']==0: raise MemberError('Founder succession policy pending')
            self.db.execute("UPDATE identities SET account_status='revoked',revoked_at=? WHERE member_uuid=?",(now(),member))

    def obscure(self,member):
        with self.transaction():
            row=self.get(member)
            if not row or row['account_status']!='revoked': raise MemberError('Revocation required')
            self.db.execute('DELETE FROM member_profiles WHERE member_uuid=?',(member,))

    def recognize(self,member,kind,title,citation,awarded_by):
        with self.transaction():
            self._live(member)
            self._live(awarded_by)
            rid=str(uuid.uuid4())
            self.db.execute('INSERT INTO recognitions VALUES(?,?,?,?,?,?,?,?)',(rid,member,label(kind),label(title),label(citation,1000),awarded_by,now(),self.station_uuid))
            return rid

    def recognitions(self,member):
        return [dict(r) for r in self.db.execute('SELECT * FROM recognitions WHERE member_uuid=? ORDER BY awarded_at,recognition_uuid',(uid(member),))]
