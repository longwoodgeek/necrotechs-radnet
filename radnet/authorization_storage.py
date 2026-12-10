"""A2.13.1 experimental persistent policy reader, not an enforcement API.

Only disposable registry fixtures are supported. No public grant writer,
session acceptance, role expansion, bootstrap or protected operation.
A returned fixture is not authority. Caller owns the transaction.
"""
from .authorization_policy import Permission, PolicyFixture, _uuid, _action
from .members import MemberError

LIMIT = 256
ACTION = "test.resource.change"
DDL = {
    "a2_resources_v1": """CREATE TABLE a2_resources_v1 (
        resource_uuid TEXT PRIMARY KEY NOT NULL,
        station_uuid TEXT NOT NULL,
        retired INTEGER NOT NULL DEFAULT 0 CHECK(retired IN (0,1))
    )""",
    "a2_permissions_v1": """CREATE TABLE a2_permissions_v1 (
        permission_uuid TEXT PRIMARY KEY NOT NULL,
        station_uuid TEXT NOT NULL,
        member_uuid TEXT NOT NULL REFERENCES identities(member_uuid),
        resource_uuid TEXT NOT NULL REFERENCES a2_resources_v1(resource_uuid),
        action TEXT NOT NULL CHECK(action='test.resource.change'),
        effect TEXT NOT NULL CHECK(effect IN ('allow','deny')),
        issued_by TEXT NOT NULL REFERENCES identities(member_uuid),
        UNIQUE(member_uuid,resource_uuid,action,effect)
    )""",
    "a2_resource_no_delete_v1": """CREATE TRIGGER a2_resource_no_delete_v1
        BEFORE DELETE ON a2_resources_v1
        BEGIN SELECT RAISE(ABORT,'Permanent resource identity'); END""",
    "a2_resource_immutable_v1": """CREATE TRIGGER a2_resource_immutable_v1
        BEFORE UPDATE ON a2_resources_v1
        WHEN NEW.resource_uuid IS NOT OLD.resource_uuid
        OR NEW.station_uuid IS NOT OLD.station_uuid OR OLD.retired=1
        BEGIN SELECT RAISE(ABORT,'Immutable resource identity'); END""",
}

def _objects(db):
    return dict(tuple(row) for row in db.execute(
        "SELECT name,sql FROM sqlite_master WHERE name GLOB 'a2_*'"))

def _validate(members):
    db = members.db
    if not db.in_transaction:
        raise MemberError("Transaction required")
    if (db.execute("PRAGMA foreign_keys").fetchone()[0] != 1
            or db.execute("PRAGMA ignore_check_constraints").fetchone()[0] != 0):
        raise MemberError("Constraint enforcement required")
    row = db.execute("SELECT schema_version,station_uuid FROM registry_metadata WHERE singleton=1").fetchone()
    if not row or tuple(row) != (1, members.station_uuid) or not _uuid(members.station_uuid):
        raise MemberError("Registry mismatch")
    if _objects(db) != DDL:
        raise MemberError("Unrecognized A2 schema")

def initialize_fixture(members):
    """Explicit test-only additive setup; never silently repair partial schema."""
    with members.transaction():
        if not _objects(members.db):
            for sql in DDL.values():
                members.db.execute(sql)
        _validate(members)

def _bounded(db, sql, args=()):
    rows = db.execute(sql + " LIMIT ?", (*args, LIMIT + 1)).fetchall()
    if len(rows) > LIMIT:
        raise MemberError("A2 fixture bound exceeded")
    return rows

def load_fixture(members, member):
    """Load a bounded snapshot inside caller-owned transaction; may raise."""
    _validate(members)
    db, station = members.db, members.station_uuid
    if not _uuid(member):
        raise MemberError("Invalid member")
    identity = db.execute("SELECT identity_type FROM identities WHERE member_uuid=?", (member,)).fetchone()
    if not identity or identity[0] != "human":
        raise MemberError("Human identity required")
    resources = set()
    retired = set()
    for resource, owner, dead in _bounded(db,
            "SELECT resource_uuid,station_uuid,retired FROM a2_resources_v1"):
        if not _uuid(resource) or owner != station or type(dead) is not int or dead not in (0,1):
            raise MemberError("Malformed resource")
        (retired if dead else resources).add(resource)
    grants, denials = [], []
    rows = _bounded(db, """SELECT p.permission_uuid,p.station_uuid,p.resource_uuid,
        p.action,p.effect,p.issued_by,i.identity_type
        FROM a2_permissions_v1 p LEFT JOIN identities i ON i.member_uuid=p.issued_by
        WHERE p.member_uuid=?""", (member,))
    for pid, owner, resource, action, effect, issuer, kind in rows:
        if (not _uuid(pid) or owner != station or not _uuid(resource)
                or resource not in resources | retired or not _action(action)
                or action != ACTION or effect not in ("allow","deny")
                or not _uuid(issuer) or kind != "human"):
            raise MemberError("Malformed permission")
        if resource in retired:
            continue
        (grants if effect == "allow" else denials).append(Permission(action,resource,station))
    return PolicyFixture(station,member,frozenset((ACTION,)),frozenset(resources),
                         individual_grants=tuple(grants),denials=tuple(denials))
