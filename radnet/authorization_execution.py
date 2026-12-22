"""A2.13.3 disposable synthetic execution only; no operational authority."""
import sqlite3
from dataclasses import dataclass
from .members import Members, MemberError, now, require_known_triggers
from .sessions import Sessions
from .authorization_policy import Context, evaluate, _uuid
from .authorization_storage import ACTION, load_fixture, initialize_fixture as init_policy

DDL = {
    "aegis_values_v1": """CREATE TABLE aegis_values_v1 (
        resource_uuid TEXT PRIMARY KEY NOT NULL REFERENCES a2_resources_v1(resource_uuid),
        value INTEGER NOT NULL CHECK(typeof(value)='integer' AND value BETWEEN 0 AND 1000000)
    )""",
    "aegis_audit_v1": """CREATE TABLE aegis_audit_v1 (
        operation_uuid TEXT PRIMARY KEY NOT NULL,
        station_uuid TEXT NOT NULL,
        actor_uuid TEXT NOT NULL REFERENCES identities(member_uuid),
        action TEXT NOT NULL CHECK(action='test.resource.change'),
        resource_uuid TEXT NOT NULL REFERENCES a2_resources_v1(resource_uuid),
        value INTEGER NOT NULL CHECK(typeof(value)='integer' AND value BETWEEN 0 AND 1000000),
        committed_at TEXT NOT NULL
    )""",
    "aegis_audit_no_update_v1": """CREATE TRIGGER aegis_audit_no_update_v1
        BEFORE UPDATE ON aegis_audit_v1
        BEGIN SELECT RAISE(ABORT,'Immutable audit'); END""",
    "aegis_audit_no_delete_v1": """CREATE TRIGGER aegis_audit_no_delete_v1
        BEFORE DELETE ON aegis_audit_v1
        BEGIN SELECT RAISE(ABORT,'Permanent audit'); END""",
}

@dataclass(frozen=True)
class Result:
    status: str
    operation_uuid: str

def _objects(db):
    return dict(tuple(row) for row in db.execute(
        "SELECT name,sql FROM sqlite_master WHERE name GLOB 'aegis_*'"))

def _validate(db):
    require_known_triggers(db, ("aegis_values_v1", "aegis_audit_v1"), DDL)
    if _objects(db) != DDL:
        raise MemberError("Unrecognized execution fixture schema")

def initialize_fixture(members):
    """Test-only setup; no implicit setup from execute."""
    init_policy(members)
    with members.transaction():
        if not _objects(members.db):
            for sql in DDL.values():
                members.db.execute(sql)
        _validate(members.db)

def _commit(db):
    """Internal commit seam for controlled failure qualification."""
    db.commit()


def execute(sessions, context, handle, operation, resource, value):
    """Fixed synthetic action. Caller must be trusted local dispatcher.

    Operation UUID is a correlation identifier, never a permission.
    Duplicate IDs are refused, not replayed. Unknown outcomes require offline
    reconciliation against audit before retry. No session renewal in this slice.
    """
    if (type(sessions) is not Sessions or not _uuid(operation)
            or not _uuid(resource) or type(value) is not int
            or not 0 <= value <= 1000000):
        return Result("denied", operation if _uuid(operation) else "")
    members = None
    attempted_commit = False
    try:
        captured = sessions._capture(context, handle)
        if captured is None:
            return Result("denied", operation)
        members = Members(sessions.path, sessions.station)
        db = members.db
        db.execute("BEGIN IMMEDIATE")
        # DB first, then session lock. Rollback/commit before releasing lock.
        with sessions._lock:
            try:
                _validate(db)
                member = sessions._revalidate_locked(members, context, handle, captured)
                if member is None:
                    return Result("denied", operation)
                policy = load_fixture(members, member)
                row = db.execute("SELECT identity_type,account_status,security_locked FROM identities WHERE member_uuid=?", (member,)).fetchone()
                if row is None or tuple(row) != ("human","active",0):
                    return Result("denied", operation)
                if not evaluate(Context(sessions.station,member,row[0],row[1],False,True),
                                policy,ACTION,resource):
                    return Result("denied", operation)
                if db.execute("SELECT 1 FROM aegis_audit_v1 WHERE operation_uuid=?", (operation,)).fetchone():
                    return Result("duplicate", operation)
                changed = db.execute("UPDATE aegis_values_v1 SET value=? WHERE resource_uuid=?", (value,resource))
                if changed.rowcount != 1:
                    return Result("denied", operation)
                audit = db.execute("INSERT INTO aegis_audit_v1 VALUES(?,?,?,?,?,?,?)",
                    (operation,sessions.station,member,ACTION,resource,value,now()))
                if audit.rowcount != 1:
                    return Result("denied", operation)
                if sessions._revalidate_locked(members,context,handle,captured) != member:
                    return Result("denied", operation)
                attempted_commit = True
                _commit(db)
                return Result("committed", operation)
            finally:
                if db.in_transaction:
                    db.rollback()
    except (MemberError, sqlite3.Error, ValueError, TypeError, OSError, MemoryError, OverflowError):
        return Result("uncertain" if attempted_commit else "denied", operation)
    finally:
        if members is not None:
            members.close()
