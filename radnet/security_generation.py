"""A1.1 trusted-local security generation; not an authentication grant."""
from .members import MemberError, SCHEMA, uid, require_known_triggers, require_constraints
import sqlite3
from functools import lru_cache

TABLE = "security_generations_v1"
DDL = {
    TABLE: """CREATE TABLE security_generations_v1 (
        member_uuid TEXT PRIMARY KEY NOT NULL REFERENCES identities(member_uuid),
        generation BLOB NOT NULL UNIQUE CHECK(typeof(generation)='blob' AND length(generation)=32)
    )""",
    "security_generation_human_v1": """CREATE TRIGGER security_generation_human_v1
        BEFORE INSERT ON security_generations_v1 WHEN NOT EXISTS (
            SELECT 1 FROM identities WHERE member_uuid=NEW.member_uuid AND identity_type='human')
        BEGIN SELECT RAISE(ABORT,'Human generation required'); END""",
    "security_generation_no_delete_v1": """CREATE TRIGGER security_generation_no_delete_v1
        BEFORE DELETE ON security_generations_v1
        BEGIN SELECT RAISE(ABORT,'Permanent security generation'); END""",
    "security_generation_update_v1": """CREATE TRIGGER security_generation_update_v1
        BEFORE UPDATE ON security_generations_v1
        WHEN NEW.member_uuid IS NOT OLD.member_uuid OR NEW.generation IS OLD.generation
        BEGIN SELECT RAISE(ABORT,'Generation must advance'); END""",
    "security_generation_identity_v1": """CREATE TRIGGER security_generation_identity_v1
        AFTER INSERT ON identities WHEN NEW.identity_type='human'
        BEGIN INSERT INTO security_generations_v1 VALUES(NEW.member_uuid,randomblob(32)); END""",
}

def _advance(name, event, table, member, condition):
    return f"""CREATE TRIGGER {name} {event} ON {table} WHEN {condition}
        BEGIN
            UPDATE security_generations_v1 SET generation=randomblob(32) WHERE member_uuid={member};
            SELECT CASE WHEN changes()<>1 THEN RAISE(ABORT,'Missing security generation') END;
        END"""

for name, event, table, member, condition in (
    ("account", "AFTER UPDATE OF account_status,security_locked", "identities",
     "NEW.member_uuid", "NEW.identity_type='human' AND (NEW.account_status IS NOT OLD.account_status OR NEW.security_locked IS NOT OLD.security_locked)"),
    ("credential_insert", "AFTER INSERT", "credentials_v1", "NEW.member_uuid", "1"),
    ("credential_delete", "AFTER DELETE", "credentials_v1", "OLD.member_uuid", "1"),
    ("profile_insert", "AFTER INSERT", "member_profiles", "NEW.member_uuid",
     "EXISTS (SELECT 1 FROM identities WHERE member_uuid=NEW.member_uuid AND identity_type='human')"),
    ("profile_delete", "AFTER DELETE", "member_profiles", "OLD.member_uuid",
     "EXISTS (SELECT 1 FROM identities WHERE member_uuid=OLD.member_uuid AND identity_type='human')"),
    ("profile_login", "AFTER UPDATE OF login_name", "member_profiles", "NEW.member_uuid",
     "NEW.login_name IS NOT OLD.login_name AND EXISTS (SELECT 1 FROM identities WHERE member_uuid=NEW.member_uuid AND identity_type='human')"),
):
    name = "security_generation_" + name + "_v1"
    DDL[name] = _advance(name, event, table, member, condition)

DDL["security_generation_profile_identity_v1"] = """CREATE TRIGGER security_generation_profile_identity_v1
    BEFORE UPDATE OF member_uuid ON member_profiles WHEN NEW.member_uuid IS NOT OLD.member_uuid
    BEGIN SELECT RAISE(ABORT,'Profile identity immutable'); END"""

def _normalized(sql):
    # Preserve string literals and case; only collapse formatting whitespace.
    return " ".join(sql.strip().rstrip(";").split())

@lru_cache(maxsize=1)
def _dependency_ddl():
    """Generate immutable canonical definitions on a disposable connection."""
    from .credentials import Credentials
    from contextlib import contextmanager
    db = sqlite3.connect(":memory:")
    try:
        db.executescript(SCHEMA)
        class Registry:
            pass
        registry = Registry()
        registry.db = db
        @contextmanager
        def transaction():
            db.execute("BEGIN IMMEDIATE")
            try:
                yield
                db.commit()
            except BaseException:
                db.rollback()
                raise
        registry.transaction = transaction
        Credentials(registry).initialize()
        return tuple(db.execute("SELECT name,sql FROM sqlite_master WHERE sql IS NOT NULL").fetchall())
    finally:
        db.close()


class SecurityGenerations:
    def __init__(self, members):
        self.members = members
        self.db = members.db

    def _objects(self):
        return {row[0]: row[1] for row in self.db.execute(
            "SELECT name,sql FROM sqlite_master WHERE name GLOB 'security_generation*'")}

    def _validate_dependencies(self):
        # Canonical dependency definitions are generated once per process.
        for name, sql in _dependency_ddl():
            actual = self.db.execute("SELECT sql FROM sqlite_master WHERE name=?", (name,)).fetchone()
            if not actual or not actual[0] or _normalized(actual[0]) != _normalized(sql):
                raise MemberError("Unrecognized authentication dependency schema")
        from .recovery import DELETE_TRIGGER
        known = dict(_dependency_ddl())
        known.update(DDL)
        known["recovery_credential_delete_v1"] = DELETE_TRIGGER
        require_known_triggers(self.db, ("identities", "member_profiles", "login_reservations",
            "registry_metadata", "credentials_v1", TABLE, "recovery_codes_v1",
            "recovery_audit_v1", "recognitions"), known)
        require_constraints(self.db)
        row = self.db.execute("SELECT schema_version,station_uuid FROM registry_metadata WHERE singleton=1").fetchone()
        if not row or tuple(row) != (1, self.members.station_uuid):
            raise MemberError("Registry schema or station mismatch")

    def _validate(self):
        objects = self._objects()
        if set(objects) != set(DDL) or any(
                not objects[name] or _normalized(objects[name]) != _normalized(sql)
                for name, sql in DDL.items()):
            raise MemberError("Unrecognized security generation schema")
        if self.db.execute("""SELECT 1 FROM identities i LEFT JOIN security_generations_v1 g
            USING(member_uuid) WHERE i.identity_type='human' AND
            (g.member_uuid IS NULL OR typeof(g.generation)<>'blob' OR length(g.generation)<>32)
            LIMIT 1""").fetchone():
            raise MemberError("Missing or malformed human generation")
        if self.db.execute("""SELECT 1 FROM security_generations_v1 g LEFT JOIN identities i
            USING(member_uuid) WHERE i.member_uuid IS NULL OR i.identity_type<>'human' LIMIT 1""").fetchone():
            raise MemberError("Unexpected security generation")

    def initialize(self):
        """Atomic additive initialization; never repair a partial extension."""
        with self.members.transaction():
            self._validate_dependencies()
            if not self._objects():
                for sql in DDL.values():
                    self.db.execute(sql)
                self.db.execute("""INSERT INTO security_generations_v1
                    SELECT member_uuid,randomblob(32) FROM identities WHERE identity_type='human'""")
            self._validate()

    def current(self, member, *, propagate_db_error=False):
        """Internal marker only; callers must separately verify eligibility and proof."""
        try:
            # One consistent read snapshot for schema and row validation.
            own = not self.db.in_transaction
            if own:
                self.db.execute("BEGIN")
            try:
                self._validate_dependencies()
                self._validate()
                row = self.db.execute("""SELECT generation FROM security_generations_v1
                    JOIN identities USING(member_uuid) WHERE member_uuid=? AND identity_type='human'""",
                    (uid(member),)).fetchone()
                return row[0] if row and type(row[0]) is bytes and len(row[0])==32 else None
            finally:
                if own:
                    self.db.rollback()
        except sqlite3.Error:
            if propagate_db_error:
                raise
            return None
        except (MemberError, ValueError, TypeError):
            return None
