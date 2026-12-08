"""Cross-component local membership lifecycle tests; disposable registries only."""
import sqlite3
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from radnet.members import Members, MemberError
from radnet.credentials import Credentials, derive


class MembershipLifecycleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "members.db"
        self.station = str(uuid.uuid4())
        self.m = Members.initialize(self.path, self.station)
        self.addCleanup(lambda: self.m.close())
        self.founder = self.m.provision_sysop("founder", "Founder")
        self.c = Credentials(self.m)
        self.c.initialize()
        self.member = self.m.allocate("member", "Member")
        self.password = "local test passphrase only"

    def reopen(self):
        self.m.close()
        self.m = Members(self.path, self.station)
        self.c = Credentials(self.m)

    def credential(self, member):
        return self.m.db.execute(
            "SELECT * FROM credentials_v1 WHERE member_uuid=?", (member,)
        ).fetchone()

    def test_restart_preserves_identity_and_usable_credential(self):
        self.c.enroll(self.member, self.password)
        identity = self.m.get(self.member)
        self.reopen()
        self.c.initialize()
        self.assertEqual(self.m.by_number(1), identity)
        self.assertTrue(self.c.verify(self.member, self.password))
        self.assertEqual(self.m.by_number(0)["member_uuid"], self.founder)
        self.assertEqual(self.m.get(self.m.allocate("next", "Next"))["member_number"], 2)

    def test_independent_lock_and_suspension_across_restart(self):
        self.c.enroll(self.member, self.password)
        record = tuple(self.credential(self.member))
        self.m.lock(self.member)
        self.m.suspend(self.member)
        self.reopen()
        self.m.lock(self.member, False)
        self.assertFalse(self.c.verify(self.member, self.password))
        self.m.lock(self.member)
        self.m.suspend(self.member, False)
        self.assertFalse(self.c.verify(self.member, self.password))
        self.m.lock(self.member, False)
        self.assertTrue(self.c.verify(self.member, self.password))
        self.assertEqual(tuple(self.credential(self.member)), record)

    def test_revocation_and_obscuration_survive_restart(self):
        self.c.enroll(self.member, self.password)
        self.m.revoke(self.member)
        self.m.obscure(self.member)
        self.reopen()
        row = self.m.by_number(1)
        self.assertEqual(row["member_uuid"], self.member)
        self.assertEqual(row["account_status"], "revoked")
        self.assertIsNone(row["display_name"])
        self.assertIsNone(self.credential(self.member))
        self.assertFalse(self.c.verify(self.member, self.password))
        with self.assertRaises(sqlite3.IntegrityError):
            self.m.allocate("MEMBER", "Reused")
        self.assertEqual(self.m.get(self.m.allocate("next", "Next"))["member_number"], 2)

    def test_failed_revocation_preserves_identity_and_credential(self):
        self.c.enroll(self.member, self.password)
        before = self.m.get(self.member)
        record = tuple(self.credential(self.member))
        with self.m.transaction():
            self.m.db.execute("""CREATE TRIGGER reject_credential_delete
                BEFORE DELETE ON credentials_v1
                BEGIN SELECT RAISE(ABORT,'test failure'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.m.revoke(self.member)
        self.reopen()
        self.assertEqual(self.m.get(self.member), before)
        self.assertEqual(tuple(self.credential(self.member)), record)
        self.assertTrue(self.c.verify(self.member, self.password))

    def test_revocation_during_enrollment_does_not_create_credential(self):
        other = Members(self.path, self.station)
        self.addCleanup(other.close)

        def changed(password, salt):
            digest = derive(password, salt)
            other.revoke(self.member)
            return digest

        with patch("radnet.credentials.derive", side_effect=changed):
            with self.assertRaises(MemberError):
                self.c.enroll(self.member, self.password)
        self.reopen()
        self.assertEqual(self.m.get(self.member)["account_status"], "revoked")
        self.assertIsNone(self.credential(self.member))

    def test_revocation_during_verification_fails_closed(self):
        self.c.enroll(self.member, self.password)
        other = Members(self.path, self.station)
        self.addCleanup(other.close)

        def changed(password, salt):
            digest = derive(password, salt)
            other.revoke(self.member)
            return digest

        with patch("radnet.credentials.derive", side_effect=changed):
            self.assertFalse(self.c.verify(self.member, self.password))
        self.assertIsNone(self.credential(self.member))
        self.assertEqual(self.m.get(self.member)["account_status"], "revoked")

    def test_founder_and_system_identity_boundaries_after_restart(self):
        goose = self.m.register_system(-1, "Goose")
        self.c.enroll(self.founder, self.password)
        self.reopen()
        with self.assertRaises(MemberError):
            self.m.suspend(self.founder)
        with self.assertRaises(MemberError):
            self.m.revoke(self.founder)
        with self.assertRaises(MemberError):
            self.c.enroll(goose, self.password)
        self.assertFalse(self.c.verify(goose, self.password))
        self.assertIsNone(self.credential(goose))
        self.assertEqual(self.m.by_number(-1)["member_uuid"], goose)
        self.assertTrue(self.c.verify(self.founder, self.password))
