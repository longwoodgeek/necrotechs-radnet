"""A2.13.3 isolated execution acceptance; no real operational permissions."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch

from radnet.members import Members
from radnet.credentials import Credentials
from radnet.security_generation import SecurityGenerations
from radnet.sessions import Sessions
from radnet.authorization_storage import ACTION
from radnet.authorization_execution import execute, initialize_fixture


def uid():
    return str(uuid4())


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "registry.db"
        self.station = uid()
        self.m = Members.initialize(self.path, self.station)
        self.addCleanup(self.m.close)
        self.founder = self.m.provision_sysop("founder", "Founder")
        self.member = self.m.allocate("member", "Member")
        self.other = self.m.allocate("other", "Other")
        c = Credentials(self.m)
        c.initialize()
        self.password = "execution fixture passphrase"
        c.enroll(self.member, self.password)
        SecurityGenerations(self.m).initialize()
        initialize_fixture(self.m)
        self.resource, self.second, self.operation = uid(), uid(), uid()
        with self.m.transaction():
            for resource in (self.resource, self.second):
                self.m.db.execute("INSERT INTO a2_resources_v1 VALUES(?,?,0)",
                                  (resource, self.station))
                self.m.db.execute("INSERT INTO aegis_values_v1 VALUES(?,0)", (resource,))
        self.now = 100.
        self.s = Sessions(self.path, self.station, clock=lambda: self.now)
        self.addCleanup(self.s.close)
        self.context = self.s.connection()
        self.handle = self.s.login(self.context, self.member, self.password)
        self.assertIsNotNone(self.handle)

    def grant(self, effect="allow", resource=None, member=None):
        with self.m.transaction():
            self.m.db.execute("INSERT INTO a2_permissions_v1 VALUES(?,?,?,?,?,?,?)",
                (uid(), self.station, member or self.member,
                 resource or self.resource, ACTION, effect, self.founder))

    def run_op(self, **changes):
        args = dict(sessions=self.s, context=self.context, handle=self.handle,
                    operation=self.operation, resource=self.resource, value=42)
        args.update(changes)
        return execute(**args)

    def state(self, value=0, audits=0):
        self.assertEqual(self.m.db.execute("SELECT value FROM aegis_values_v1 WHERE resource_uuid=?",
                                         (self.resource,)).fetchone()[0], value)
        self.assertEqual(self.m.db.execute("SELECT count(*) FROM aegis_audit_v1").fetchone()[0], audits)

    def denied(self, **changes):
        self.assertEqual(self.run_op(**changes).status, "denied")
        self.state()

    def test_commit_and_attribution(self):
        self.grant()
        result = self.run_op()
        self.assertEqual(result.status, "committed")
        self.assertEqual(result.operation_uuid, self.operation)
        self.state(42,1)
        row = self.m.db.execute("SELECT * FROM aegis_audit_v1").fetchone()
        self.assertEqual(tuple(row)[:6],
                         (self.operation,self.station,self.member,ACTION,self.resource,42))
        self.assertTrue(row[6])

    def test_default_deny(self):
        self.denied()

    def test_wrong_scope(self):
        self.grant(resource=self.second)
        self.denied()

    def test_other_member_grant(self):
        self.grant(member=self.other)
        self.denied()

    def test_denial_overrides(self):
        self.grant()
        self.grant("deny")
        self.denied()

    def test_unrelated_denial(self):
        self.grant()
        self.grant("deny",resource=self.second)
        self.assertEqual(self.run_op().status,"committed")
        self.state(42,1)

    def test_wrong_connection(self):
        self.grant()
        self.denied(context=self.s.connection())

    def test_wrong_handle(self):
        self.grant()
        self.denied(handle=b"x"*32)

    def test_logout(self):
        self.grant()
        self.s.logout(self.context,self.handle)
        self.denied()

    def test_locked_account(self):
        self.grant()
        self.m.lock(self.member)
        self.denied()

    def test_generation_change(self):
        self.grant()
        self.m.lock(self.member)
        self.m.lock(self.member,False)
        self.denied()

    def test_expired_session(self):
        self.grant()
        self.now += 900
        self.denied()

    def test_retired_resource(self):
        self.grant()
        with self.m.transaction():
            self.m.db.execute("UPDATE a2_resources_v1 SET retired=1 WHERE resource_uuid=?",
                              (self.resource,))
        self.denied()

    def test_unknown_resource(self):
        self.grant()
        self.denied(resource=uid())

    def test_missing_value_row(self):
        self.grant()
        with self.m.transaction():
            self.m.db.execute("DELETE FROM aegis_values_v1 WHERE resource_uuid=?",(self.resource,))
        self.assertEqual(self.run_op().status,"denied")
        self.assertEqual(self.m.db.execute("SELECT count(*) FROM aegis_audit_v1").fetchone()[0],0)

    def test_bad_values(self):
        self.grant()
        for value in (True, -1, 1000001, 1.0, "42", None):
            with self.subTest(value=value):
                self.denied(value=value)

    def test_invalid_operation(self):
        self.grant()
        self.denied(operation="invalid")

    def test_duplicate_operation(self):
        self.grant()
        self.assertEqual(self.run_op().status,"committed")
        self.assertEqual(self.run_op(value=99).status,"duplicate")
        self.state(42,1)

    def test_audit_failure_rolls_back(self):
        self.grant()
        # Inject after schema checks to exercise the audit rollback itself.
        from radnet import authorization_execution as execution
        validate = execution._validate
        def inject(db):
            validate(db)
            db.execute("CREATE TRIGGER injected_fault BEFORE INSERT ON aegis_audit_v1 "
                       "BEGIN SELECT RAISE(ABORT,'test audit failure'); END")
        with patch.object(execution, "_validate", side_effect=inject) as check:
            self.denied()
            check.assert_called_once()

    def test_expiry_after_mutation_rolls_back(self):
        self.grant()
        original = self.s._revalidate_locked
        calls = 0
        def recheck(*args):
            nonlocal calls
            calls += 1
            if calls == 2:
                self.now += 900
            return original(*args)
        with patch.object(self.s,"_revalidate_locked",side_effect=recheck):
            self.denied()
        self.assertEqual(calls,2)

    def test_database_open_failure(self):
        self.grant()
        with patch("radnet.authorization_execution.Members",side_effect=sqlite3.OperationalError("test")):
            self.denied()

    def test_schema_damage_denies(self):
        self.grant()
        with self.m.transaction():
            self.m.db.execute("DROP TRIGGER aegis_audit_no_delete_v1")
        self.denied()

    def test_audit_immutable(self):
        self.grant()
        self.assertEqual(self.run_op().status,"committed")
        for sql in ("DELETE FROM aegis_audit_v1","UPDATE aegis_audit_v1 SET value=99"):
            with self.assertRaises(sqlite3.IntegrityError):
                with self.m.transaction():
                    self.m.db.execute(sql)
        self.state(42,1)

    def test_reopen_persistence(self):
        self.grant()
        self.assertEqual(self.run_op().status,"committed")
        other = Members(self.path,self.station)
        try:
            self.assertEqual(other.db.execute("SELECT value FROM aegis_values_v1 WHERE resource_uuid=?",
                                             (self.resource,)).fetchone()[0],42)
            self.assertEqual(other.db.execute("SELECT operation_uuid FROM aegis_audit_v1").fetchone()[0],
                             self.operation)
        finally:
            other.close()
