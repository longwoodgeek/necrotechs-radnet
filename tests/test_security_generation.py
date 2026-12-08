"""A1.1 qualification; all registries disposable, no live identities."""
import sqlite3
import tempfile
import unittest
import uuid
from pathlib import Path

from radnet.members import Members, MemberError
from radnet.credentials import Credentials
from radnet.recovery import Recovery
from radnet.security_generation import SecurityGenerations


class SecurityGenerationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "members.db"
        self.station = str(uuid.uuid4())
        self.m = Members.initialize(self.path, self.station)
        self.addCleanup(self.m.close)
        self.founder = self.m.provision_sysop("founder", "Founder")
        self.member = self.m.allocate("member", "Member")
        self.goose = self.m.register_system(-1, "Goose")
        self.c = Credentials(self.m)
        self.c.initialize()
        self.g = SecurityGenerations(self.m)
        self.p = "original test passphrase"
        self.new = "replacement test passphrase"

    def initialize(self):
        self.g.initialize()
        value = self.g.current(self.member)
        self.assertIsInstance(value, bytes)
        self.assertEqual(len(value), 32)
        return value

    def changed(self, before, member=None):
        value = self.g.current(member or self.member)
        self.assertIsInstance(value, bytes)
        self.assertEqual(len(value), 32)
        self.assertNotEqual(value, before)
        return value

    def test_migration_preserves_existing_credential_and_identity(self):
        self.c.enroll(self.member, self.p)
        identity = self.m.get(self.member)
        credential = tuple(self.m.db.execute("SELECT * FROM credentials_v1").fetchone())
        a = self.initialize()
        self.assertNotEqual(a, self.g.current(self.founder))
        self.assertIsNone(self.g.current(self.goose))
        self.assertEqual(self.m.get(self.member), identity)
        self.assertEqual(tuple(self.m.db.execute("SELECT * FROM credentials_v1").fetchone()), credential)
        self.assertTrue(self.c.verify(self.member, self.p))

    def test_idempotence_and_reopen(self):
        a = self.initialize()
        self.g.initialize()
        other = Members(self.path, self.station)
        self.addCleanup(other.close)
        SecurityGenerations(other).initialize()
        self.assertEqual(SecurityGenerations(other).current(self.member), a)

    def test_new_human_and_system(self):
        self.initialize()
        human = self.m.allocate("other", "Other")
        machine = self.m.register_system(-2, "Test machine")
        self.changed(None, human)
        self.assertIsNone(self.g.current(machine))
        self.assertIsNone(self.g.current(str(uuid.uuid4())))

    def test_lock_unlock_never_restore(self):
        a = self.initialize()
        self.m.lock(self.member)
        b = self.changed(a)
        self.m.lock(self.member, False)
        c = self.changed(b)
        self.assertNotEqual(a, c)

    def test_suspend_resume_never_restore(self):
        a = self.initialize()
        self.m.suspend(self.member)
        b = self.changed(a)
        self.m.suspend(self.member, False)
        c = self.changed(b)
        self.assertNotEqual(a, c)

    def test_noop_display_recognition_and_other_account(self):
        a = self.initialize()
        self.m.lock(self.member, False)
        self.m.suspend(self.member, False)
        self.m.set_display(self.member, "New display")
        self.m.recognize(self.member, "service", "Thanks", "Test", self.founder)
        self.m.lock(self.founder)
        self.assertEqual(self.g.current(self.member), a)

    def test_credential_enrollment_rotation_and_deletion(self):
        a = self.initialize()
        self.c.enroll(self.member, self.p)
        b = self.changed(a)
        self.assertTrue(self.c.replace_password(self.member, self.p, self.new))
        c = self.changed(b)
        with self.m.transaction():
            self.m.db.execute("DELETE FROM credentials_v1 WHERE member_uuid=?", (self.member,))
        self.changed(c)

    def test_recovery_and_batch_issuance(self):
        self.initialize()
        self.c.enroll(self.member, self.p)
        a = self.g.current(self.member)
        recovery = Recovery(self.m)
        recovery.initialize()
        codes = recovery.issue(self.member, self.p)
        self.assertIsNotNone(codes)
        self.assertEqual(self.g.current(self.member), a)
        self.assertTrue(recovery.recover(self.member, codes[0], self.new))
        self.changed(a)
        self.assertTrue(self.c.verify(self.member, self.new))

    def test_revocation_and_obscuration(self):
        self.initialize()
        self.c.enroll(self.member, self.p)
        a = self.g.current(self.member)
        self.m.revoke(self.member)
        b = self.changed(a)
        self.m.obscure(self.member)
        self.changed(b)
        self.assertFalse(self.c.verify(self.member, self.p))

    def test_login_change_and_profile_reinsert(self):
        a = self.initialize()
        with self.m.transaction():
            self.m.db.execute("INSERT INTO login_reservations VALUES('changed')")
            self.m.db.execute("UPDATE member_profiles SET login_name='changed' WHERE member_uuid=?", (self.member,))
        b = self.changed(a)
        with self.m.transaction():
            row = tuple(self.m.db.execute("SELECT * FROM member_profiles WHERE member_uuid=?", (self.member,)).fetchone())
            self.m.db.execute("DELETE FROM member_profiles WHERE member_uuid=?", (self.member,))
        c = self.changed(b)
        with self.m.transaction():
            self.m.db.execute("INSERT INTO member_profiles VALUES(?,?,?,?)", row)
        self.changed(c)

    def test_rollback(self):
        a = self.initialize()
        with self.assertRaises(RuntimeError):
            with self.m.transaction():
                self.m.db.execute("UPDATE identities SET security_locked=1 WHERE member_uuid=?", (self.member,))
                self.changed(a)
                raise RuntimeError("synthetic failure")
        self.assertEqual(self.g.current(self.member), a)
        self.assertEqual(self.m.get(self.member)["security_locked"], 0)

    def test_other_connection_invalidation(self):
        a = self.initialize()
        other = Members(self.path, self.station)
        self.addCleanup(other.close)
        other.lock(self.member)
        b = self.changed(a)
        other.lock(self.member, False)
        self.changed(b)

    def test_partial_schema_refused_without_repair(self):
        with self.m.transaction():
            self.m.db.execute("CREATE TABLE security_generations_v1(member_uuid TEXT)")
        with self.assertRaises(MemberError):
            self.g.initialize()
        self.assertIsNone(self.g.current(self.member))
        self.assertEqual(len(self.m.db.execute("PRAGMA table_info(security_generations_v1)").fetchall()), 1)

    def test_missing_trigger_refuses_reinitialization_and_read(self):
        self.initialize()
        with self.m.transaction():
            self.m.db.execute("DROP TRIGGER security_generation_account_v1")
        with self.assertRaises(MemberError):
            self.g.initialize()
        self.assertIsNone(self.g.current(self.member))

    def test_missing_generation_fails_closed_and_aborts_state_change(self):
        self.initialize()
        with self.m.transaction():
            self.m.db.execute("DROP TRIGGER security_generation_no_delete_v1")
            self.m.db.execute("DELETE FROM security_generations_v1 WHERE member_uuid=?", (self.member,))
            from radnet.security_generation import DDL
            self.m.db.execute(DDL["security_generation_no_delete_v1"])
        self.assertIsNone(self.g.current(self.member))
        with self.assertRaises(MemberError):
            self.g.initialize()
        with self.assertRaises(sqlite3.IntegrityError):
            self.m.lock(self.member)
        self.assertEqual(self.m.get(self.member)["security_locked"], 0)

    def test_malformed_generation_refuses_read(self):
        self.initialize()
        self.m.db.execute("PRAGMA ignore_check_constraints=ON")
        with self.m.transaction():
            self.m.db.execute("UPDATE security_generations_v1 SET generation=x'00' WHERE member_uuid=?", (self.member,))
        self.m.db.execute("PRAGMA ignore_check_constraints=OFF")
        self.assertIsNone(self.g.current(self.member))
        with self.assertRaises(MemberError):
            self.g.initialize()

    def test_credential_dependency_missing(self):
        with self.m.transaction():
            self.m.db.execute("DROP TRIGGER credential_human_v1")
        with self.assertRaises(MemberError):
            self.g.initialize()
        self.assertIsNone(self.g.current(self.member))

    def test_generation_constraints(self):
        a = self.initialize()
        for sql, params in (
            ("DELETE FROM security_generations_v1 WHERE member_uuid=?", (self.member,)),
            ("UPDATE security_generations_v1 SET generation=? WHERE member_uuid=?", (a, self.member)),
            ("INSERT INTO security_generations_v1 VALUES(?,randomblob(32))", (self.goose,)),
        ):
            with self.assertRaises(sqlite3.IntegrityError):
                with self.m.transaction():
                    self.m.db.execute(sql, params)
        self.assertEqual(self.g.current(self.member), a)

    def test_dependency_damage_after_initialization(self):
        self.initialize()
        with self.m.transaction():
            self.m.db.execute("DROP TRIGGER credential_immutable_v1")
        self.assertIsNone(self.g.current(self.member))

    def test_disabled_foreign_keys_fail_closed(self):
        self.initialize()
        self.m.db.execute("PRAGMA foreign_keys=OFF")
        self.assertIsNone(self.g.current(self.member))

    def test_disabled_check_constraints_fail_closed(self):
        self.initialize()
        self.m.db.execute("PRAGMA ignore_check_constraints=ON")
        self.assertIsNone(self.g.current(self.member))

    def test_changed_station_metadata_fails_closed(self):
        self.initialize()
        with self.m.transaction():
            self.m.db.execute("UPDATE registry_metadata SET station_uuid=?", (str(uuid.uuid4()),))
        self.assertIsNone(self.g.current(self.member))
