"""Temporary registry checks. No listener or operational authorization."""
import sqlite3
import unittest
from unittest.mock import patch

import test_sessions
import test_authorization_execution
from radnet.members import Members
from radnet.security_generation import SecurityGenerations


class SnapshotTests(unittest.TestCase):
    setUp = test_sessions.SessionsTests.setUp
    login = test_sessions.SessionsTests.login

    def test_wal_reader_during_writer_and_after_commit(self):
        context, handle = self.login()
        with self.m.transaction():
            self.m.db.execute("UPDATE identities SET security_locked=1 WHERE member_uuid=?", (self.member,))
            # Only the committed state is visible. This check grants no authority.
            self.s.prune()
            self.assertEqual(self.s.validate(context, handle), self.member)
        self.assertIsNone(self.s.validate(context, handle))
        self.assertNotIn(handle, self.s._sessions)

    def test_busy_cannot_renew_or_evict(self):
        context, handle = self.login()
        initial = self.s._sessions[handle]
        self.now += 30
        for code in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED, sqlite3.SQLITE_BUSY_SNAPSHOT):
            error = sqlite3.OperationalError("contention")
            error.sqlite_errorcode = code
            with patch.object(SecurityGenerations, "_validate", side_effect=error):
                self.assertIsNone(self.s.validate(context, handle, activity=True))
                self.s.prune()
            self.assertIs(self.s._sessions[handle], initial)
            self.assertEqual(self.s.validate(context, handle), self.member)
        self.now = initial.idle
        self.assertIsNone(self.s.validate(context, handle))

    def test_unknown_io_error_still_evicts(self):
        context, handle = self.login()
        with patch.object(self.s, "_generation", side_effect=sqlite3.OperationalError("unknown")):
            self.assertIsNone(self.s.validate(context, handle))
        self.assertIsNone(self.s.validate(context, handle))

    def test_reader_is_read_only(self):
        reader = Members(self.path, self.station, readonly=True)
        self.addCleanup(reader.close)
        with self.assertRaises(sqlite3.OperationalError):
            reader.db.execute("DELETE FROM recognitions")

    def test_local_trigger_refused(self):
        self.m.db.execute("CREATE TEMP TRIGGER extra BEFORE INSERT ON main.identities BEGIN SELECT 1; END")
        self.assertIsNone(self.g.current(self.member))


class TriggerTests(unittest.TestCase):
    setUp = test_authorization_execution.ExecutionTests.setUp
    grant = test_authorization_execution.ExecutionTests.grant
    run_op = test_authorization_execution.ExecutionTests.run_op
    state = test_authorization_execution.ExecutionTests.state
    denied = test_authorization_execution.ExecutionTests.denied

    def test_unexpected_trigger_denies_even_without_side_effects(self):
        self.grant()
        for table in ("identities", "credentials_v1", "security_generations_v1",
                      "a2_resources_v1", "a2_permissions_v1", "aegis_values_v1", "aegis_audit_v1"):
            with self.subTest(table=table):
                self.assertEqual(self.s.validate(self.context, self.handle), self.member)
                with self.m.transaction():
                    self.m.db.execute(f"CREATE TRIGGER extra BEFORE INSERT ON {table} BEGIN SELECT 1; END")
                self.denied()
                with self.m.transaction():
                    self.m.db.execute("DROP TRIGGER extra")
                # Damage may revoke the session. Start each case with a fresh login.
                self.s.disconnect(self.context)
                self.context = self.s.connection()
                self.handle = self.s.login(self.context, self.member, self.password)
                self.assertIsNotNone(self.handle)
        self.assertEqual(self.run_op().status, "committed")
