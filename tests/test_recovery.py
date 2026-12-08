"""Recovery qualification using only disposable local membership databases."""
import hashlib
import sqlite3
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from radnet.members import Members
from radnet.credentials import Credentials, derive
from radnet.recovery import Recovery


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "members.db"
        self.station = str(uuid.uuid4())
        self.m = Members.initialize(self.path, self.station)
        self.addCleanup(lambda: self.m.close())
        self.founder = self.m.provision_sysop("founder", "Founder")
        self.member = self.m.allocate("member", "Member")
        self.p = "original test passphrase"
        self.new = "replacement test passphrase"
        self.c = Credentials(self.m)
        self.c.initialize()
        self.c.enroll(self.member, self.p)
        self.r = Recovery(self.m)
        self.r.initialize()

    def issue(self):
        codes = self.r.issue(self.member, self.p)
        self.assertIsNotNone(codes)
        self.assertEqual(len(codes), 8)
        return codes

    def rows(self):
        return [tuple(row) for row in self.m.db.execute(
            "SELECT member_uuid,digest FROM recovery_codes_v1 ORDER BY digest")]

    def audit(self):
        return [tuple(row) for row in self.m.db.execute(
            "SELECT member_uuid,action,occurred_at FROM recovery_audit_v1 ORDER BY event_id")]

    def credential(self):
        return tuple(self.m.db.execute(
            "SELECT * FROM credentials_v1 WHERE member_uuid=?", (self.member,)).fetchone())

    def other(self):
        m = Members(self.path, self.station)
        self.addCleanup(m.close)
        return m, Recovery(m)

    def test_issue_digest_only(self):
        codes = self.issue()
        self.assertEqual(len(set(codes)), 8)
        self.assertTrue(all(len(bytes.fromhex(code)) == 32 for code in codes))
        self.assertEqual(set(self.rows()), {
            (self.member, hashlib.sha256(bytes.fromhex(code)).digest()) for code in codes})
        self.assertEqual([(row[0], row[1]) for row in self.audit()],
                         [(self.member, "issued")])
        for code in codes:
            self.assertNotIn(code, repr(self.rows()) + repr(self.audit()))

    def test_wrong_password_cannot_replace_batch(self):
        self.issue()
        before = self.rows(), self.audit(), self.credential()
        self.assertIsNone(self.r.issue(self.member, self.p + " wrong"))
        self.assertEqual((self.rows(), self.audit(), self.credential()), before)

    def test_recovery_preserves_identity_and_awards(self):
        self.m.recognize(self.member, "service", "Pioneer", "Thanks", self.founder)
        identity = self.m.get(self.member)
        awards = self.m.recognitions(self.member)
        codes = self.issue()
        self.assertTrue(self.r.recover(self.member, codes[0], self.new))
        self.assertFalse(self.c.verify(self.member, self.p))
        self.assertTrue(self.c.verify(self.member, self.new))
        self.assertEqual(self.rows(), [])
        self.assertEqual(self.m.get(self.member), identity)
        self.assertEqual(self.m.recognitions(self.member), awards)
        self.assertEqual([row[1] for row in self.audit()], ["issued", "recovered"])

    def test_same_code_replay(self):
        code = self.issue()[0]
        self.assertTrue(self.r.recover(self.member, code, self.new))
        self.assertFalse(self.r.recover(self.member, code, self.p))
        self.assertTrue(self.c.verify(self.member, self.new))

    def test_different_code_replay(self):
        codes = self.issue()
        self.assertTrue(self.r.recover(self.member, codes[0], self.new))
        for code in codes[1:]:
            self.assertFalse(self.r.recover(self.member, code, self.p))
        self.assertTrue(self.c.verify(self.member, self.new))

    def test_different_keys_overlapping(self):
        codes = self.issue()
        other, recovery = self.other()
        winner = []

        def overlap(password, salt):
            result = derive(password, salt)
            if password == self.new:
                winner.append(recovery.recover(self.member, codes[1], self.p + " winner"))
            return result

        with patch("radnet.recovery.derive", side_effect=overlap):
            self.assertFalse(self.r.recover(self.member, codes[0], self.new))
        self.assertEqual(winner, [True])
        self.assertTrue(self.c.verify(self.member, self.p + " winner"))
        self.assertFalse(self.c.verify(self.member, self.new))
        self.assertEqual(self.rows(), [])
        self.assertEqual([row[1] for row in self.audit()], ["issued", "recovered"])

    def test_wrong_account_and_malformed_codes(self):
        code = self.issue()[0]
        self.c.enroll(self.founder, self.p)
        before = self.rows(), self.audit(), self.credential()
        self.assertFalse(self.r.recover(self.founder, code, self.new))
        for invalid in (None, "", "x" * 64, "a" * 65, "0" * 64):
            self.assertFalse(self.r.recover(self.member, invalid, self.new))
        self.assertEqual((self.rows(), self.audit(), self.credential()), before)

    def test_reissue_invalidates_previous_batch(self):
        old = self.issue()
        new = self.issue()
        self.assertTrue(set(old).isdisjoint(new))
        self.assertFalse(self.r.recover(self.member, old[0], self.new))
        self.assertTrue(self.r.recover(self.member, new[0], self.new))

    def test_normal_password_rotation_invalidates_codes(self):
        code = self.issue()[0]
        self.assertTrue(self.c.replace_password(self.member, self.p, self.new))
        self.assertEqual(self.rows(), [])
        self.assertFalse(self.r.recover(self.member, code, self.p))

    def test_rotation_during_recovery(self):
        code = self.issue()[0]
        other, recovery = self.other()
        changed = []

        def overlap(password, salt):
            result = derive(password, salt)
            changed.append(Credentials(other).replace_password(self.member, self.p, self.p + " rotated"))
            return result

        with patch("radnet.recovery.derive", side_effect=overlap):
            self.assertFalse(self.r.recover(self.member, code, self.new))
        self.assertEqual(changed, [True])
        self.assertTrue(self.c.verify(self.member, self.p + " rotated"))
        self.assertEqual(self.rows(), [])

    def test_recovery_audit_failure_rolls_back_everything(self):
        code = self.issue()[0]
        before = self.rows(), self.audit(), self.credential()
        with self.m.transaction():
            self.m.db.execute("""CREATE TRIGGER reject_audit BEFORE INSERT ON recovery_audit_v1
                WHEN NEW.action='recovered' BEGIN SELECT RAISE(ABORT,'test failure'); END""")
        self.assertFalse(self.r.recover(self.member, code, self.new))
        self.assertEqual((self.rows(), self.audit(), self.credential()), before)
        self.assertTrue(self.c.verify(self.member, self.p))
        with self.m.transaction():
            self.m.db.execute("DROP TRIGGER reject_audit")
        self.assertTrue(self.r.recover(self.member, code, self.new))

    def test_issuance_failure_preserves_previous_batch(self):
        self.issue()
        before = self.rows(), self.audit(), self.credential()
        with self.m.transaction():
            self.m.db.execute("""CREATE TRIGGER reject_issue BEFORE INSERT ON recovery_audit_v1
                BEGIN SELECT RAISE(ABORT,'test failure'); END""")
        self.assertIsNone(self.r.issue(self.member, self.p))
        self.assertEqual((self.rows(), self.audit(), self.credential()), before)

    def test_revocation_during_recovery(self):
        code = self.issue()[0]
        other, recovery = self.other()

        def overlap(password, salt):
            result = derive(password, salt)
            other.revoke(self.member)
            return result

        with patch("radnet.recovery.derive", side_effect=overlap):
            self.assertFalse(self.r.recover(self.member, code, self.new))
        self.assertEqual(self.rows(), [])
        self.assertEqual(self.m.get(self.member)["account_status"], "revoked")
        self.assertFalse(self.c.verify(self.member, self.new))

    def test_lock_and_suspension_reject_recovery(self):
        code = self.issue()[0]
        self.m.lock(self.member)
        self.assertIsNone(self.r.issue(self.member, self.p))
        self.assertFalse(self.r.recover(self.member, code, self.new))
        self.m.suspend(self.member)
        self.m.lock(self.member, False)
        self.assertFalse(self.r.recover(self.member, code, self.new))
        self.assertIsNone(self.r.issue(self.member, self.p))
        self.assertEqual(self.m.get(self.member)["account_status"], "suspended")

    def test_system_and_missing_credential_rejected(self):
        goose = self.m.register_system(-1, "Goose")
        code = self.issue()[0]
        for member in (goose, self.founder, str(uuid.uuid4())):
            self.assertIsNone(self.r.issue(member, self.p))
            self.assertFalse(self.r.recover(member, code, self.new))

    def test_persistence_and_idempotent_schema(self):
        code = self.issue()[0]
        before = self.rows(), self.audit(), self.credential()
        self.m.close()
        self.m = Members(self.path, self.station)
        self.c = Credentials(self.m)
        self.r = Recovery(self.m)
        self.r.initialize()
        self.assertEqual((self.rows(), self.audit(), self.credential()), before)
        self.assertTrue(self.r.recover(self.member, code, self.new))
        self.assertTrue(self.c.verify(self.member, self.new))
        self.assertEqual(self.m.db.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_invalid_replacement_does_not_consume_code(self):
        code = self.issue()[0]
        before = self.rows(), self.audit(), self.credential()
        self.assertFalse(self.r.recover(self.member, code, "HONK"))
        self.assertEqual((self.rows(), self.audit(), self.credential()), before)

    def test_reissue_during_recovery_rejects_stale_code(self):
        code = self.issue()[0]
        other, recovery = self.other()
        batches = []

        def overlap(password, salt):
            result = derive(password, salt)
            if password == self.new:
                batches.append(recovery.issue(self.member, self.p))
            return result

        with patch("radnet.recovery.derive", side_effect=overlap):
            self.assertFalse(self.r.recover(self.member, code, self.new))
        self.assertEqual(len(batches), 1)
        self.assertIsNotNone(batches[0])
        self.assertTrue(self.r.recover(self.member, batches[0][0], self.new))
