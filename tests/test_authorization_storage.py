"""A2.13.1 disposable registry fixtures; no operational grants."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from uuid import UUID

from radnet.members import Members, MemberError
from radnet.authorization_policy import Context, evaluate
from radnet.authorization_storage import ACTION, initialize_fixture, load_fixture


def uid(n):
    return str(UUID(int=n))


class AuthorizationStorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "registry.db"
        self.station = uid(1)
        self.m = Members.initialize(self.path, self.station)
        self.addCleanup(self.m.close)
        self.founder = self.m.provision_sysop("sysop", "SysOp")
        self.member = self.m.allocate("member", "Member")
        self.other = self.m.allocate("other", "Other")
        self.system = self.m.register_system(-1, "Goose")
        self.a, self.b = uid(10), uid(11)
        initialize_fixture(self.m)
        with self.m.transaction():
            self.m.db.executemany("INSERT INTO a2_resources_v1 VALUES(?,?,0)",
                                  [(self.a,self.station),(self.b,self.station)])

    def record(self, pid=20, member=None, resource=None, effect="allow",
               station=None, issuer=None):
        with self.m.transaction():
            self.m.db.execute("INSERT INTO a2_permissions_v1 VALUES(?,?,?,?,?,?,?)",
                (uid(pid), self.station if station is None else station,
                 self.member if member is None else member,
                 self.a if resource is None else resource, ACTION,effect,
                 self.founder if issuer is None else issuer))

    def fixture(self, member=None):
        with self.m.transaction():
            return load_fixture(self.m,self.member if member is None else member)

    def allowed(self, member=None, resource=None, action=ACTION):
        member = self.member if member is None else member
        # Deliberately synthetic session/eligibility flags: this is NOT enforcement.
        c = Context(self.station,member,"human","active",False,True)
        return evaluate(c,self.fixture(member),action,self.a if resource is None else resource)

    def test_empty_denies(self):
        self.assertFalse(self.allowed())

    def test_exact_scope(self):
        self.record()
        self.assertTrue(self.allowed())
        self.assertFalse(self.allowed(resource=self.b))
        self.assertFalse(self.allowed(action="test.resource.read"))

    def test_member_isolation(self):
        self.record()
        self.assertFalse(self.allowed(member=self.other))

    def test_denial_precedence(self):
        self.record()
        self.record(21,effect="deny")
        self.assertFalse(self.allowed())

    def test_other_resource_denial(self):
        self.record()
        self.record(21,resource=self.b,effect="deny")
        self.assertTrue(self.allowed())

    def test_no_founder_bypass(self):
        self.assertFalse(self.allowed(member=self.founder))

    def test_nonhuman_rejected(self):
        with self.assertRaises(MemberError):
            self.fixture(self.system)

    def test_unknown_member_rejected(self):
        with self.assertRaises(MemberError):
            self.fixture(uid(90))

    def test_foreign_permission_rejected(self):
        self.record(station=uid(2))
        with self.assertRaises(MemberError):
            self.fixture()

    def test_foreign_resource_rejected(self):
        with self.m.transaction():
            self.m.db.execute("INSERT INTO a2_resources_v1 VALUES(?,?,0)",(uid(12),uid(2)))
        with self.assertRaises(MemberError):
            self.fixture()

    def test_system_issuer_rejected(self):
        self.record(issuer=self.system)
        with self.assertRaises(MemberError):
            self.fixture()

    def test_invalid_permission_identity(self):
        self.record(pid=0)
        with self.assertRaises(MemberError):
            self.fixture()

    def test_retired_resource_denied(self):
        self.record()
        with self.m.transaction():
            self.m.db.execute("UPDATE a2_resources_v1 SET retired=1 WHERE resource_uuid=?",(self.a,))
        self.assertFalse(self.allowed())
        self.assertNotIn(self.a,self.fixture().resources)

    def test_retired_identity_cannot_reactivate(self):
        with self.m.transaction():
            self.m.db.execute("UPDATE a2_resources_v1 SET retired=1 WHERE resource_uuid=?",(self.a,))
        with self.assertRaises(sqlite3.IntegrityError):
            with self.m.transaction():
                self.m.db.execute("UPDATE a2_resources_v1 SET retired=0 WHERE resource_uuid=?",(self.a,))

    def test_resource_cannot_delete(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.m.transaction():
                self.m.db.execute("DELETE FROM a2_resources_v1 WHERE resource_uuid=?",(self.a,))

    def test_resource_cannot_rename_identity(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.m.transaction():
                self.m.db.execute("UPDATE a2_resources_v1 SET resource_uuid=? WHERE resource_uuid=?",(uid(12),self.a))

    def test_new_resource_does_not_inherit_grant(self):
        self.record()
        with self.m.transaction():
            self.m.db.execute("UPDATE a2_resources_v1 SET retired=1 WHERE resource_uuid=?",(self.a,))
            self.m.db.execute("INSERT INTO a2_resources_v1 VALUES(?,?,0)",(uid(12),self.station))
        self.assertFalse(self.allowed(resource=uid(12)))

    def test_transaction_required(self):
        with self.assertRaises(MemberError):
            load_fixture(self.m,self.member)

    def test_partial_schema_not_repaired(self):
        with self.m.transaction():
            self.m.db.execute("DROP TRIGGER a2_resource_no_delete_v1")
        with self.assertRaises(MemberError):
            initialize_fixture(self.m)
        with self.assertRaises(MemberError):
            self.fixture()

    def test_idempotent_setup_and_reopen(self):
        self.record()
        initialize_fixture(self.m)
        reopened = Members(self.path,self.station)
        try:
            with reopened.transaction():
                self.assertEqual(load_fixture(reopened,self.member),self.fixture_snapshot())
        finally:
            reopened.close()

    def fixture_snapshot(self):
        # Expected fixture, without starting a second write transaction.
        from radnet.authorization_policy import Permission, PolicyFixture
        return PolicyFixture(self.station,self.member,frozenset((ACTION,)),
            frozenset((self.a,self.b)),individual_grants=(Permission(ACTION,self.a,self.station),))

    def test_resource_limit_fails_closed(self):
        with self.m.transaction():
            self.m.db.executemany("INSERT INTO a2_resources_v1 VALUES(?,?,0)",
                                  [(uid(i),self.station) for i in range(100,355)])
        with self.assertRaises(MemberError):
            self.fixture()

    def test_permission_limit_fails_closed(self):
        with self.m.transaction():
            self.m.db.executemany("INSERT INTO a2_resources_v1 VALUES(?,?,0)",
                                  [(uid(i),self.station) for i in range(100,227)])
            for i,resource in enumerate([self.a,self.b]+[uid(i) for i in range(100,227)]):
                for j,effect in enumerate(("allow","deny")):
                    self.m.db.execute("INSERT INTO a2_permissions_v1 VALUES(?,?,?,?,?,?,?)",
                        (uid(1000+i*2+j),self.station,self.member,resource,ACTION,effect,self.founder))
        with self.assertRaises(MemberError):
            self.fixture()

    def test_foreign_keys_required(self):
        self.m.db.execute("PRAGMA foreign_keys=OFF")
        with self.assertRaises(MemberError):
            self.fixture()

    def test_check_constraints_required(self):
        self.m.db.execute("PRAGMA ignore_check_constraints=ON")
        with self.assertRaises(MemberError):
            self.fixture()
