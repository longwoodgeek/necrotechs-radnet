"""A1.2 local proof qualification using real scrypt and disposable registries."""
import sqlite3
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from radnet.authentication import Authentication
from radnet.credentials import Credentials, derive
from radnet.members import Members
from radnet.recovery import Recovery
from radnet.security_generation import SecurityGenerations


class AuthenticationTests(unittest.TestCase):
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
        self.password = "original test passphrase"
        self.new = "replacement test passphrase"
        self.c.enroll(self.member, self.password)
        self.g = SecurityGenerations(self.m)
        self.g.initialize()
        self.a = Authentication(self.m)

    def other(self):
        m = Members(self.path, self.station)
        self.addCleanup(m.close)
        return m

    def interleave(self, action):
        called = []
        def after_hash(password, salt):
            self.assertFalse(self.m.db.in_transaction)
            result = derive(password, salt)
            action()
            called.append(True)
            return result
        with patch("radnet.authentication.derive", side_effect=after_hash):
            proof = self.a.prove(self.member, self.password)
        self.assertEqual(called, [True])
        return proof

    def test_valid_proof_identity_and_no_secret_repr(self):
        p = self.a.prove(self.member, self.password)
        self.assertIsNotNone(p)
        self.assertEqual(p.station_uuid, self.station)
        self.assertEqual(p.member_uuid, self.member)
        self.assertEqual(p.generation, self.g.current(self.member))
        self.assertNotIn(repr(p.generation), repr(p))
        self.assertNotIn(self.password, repr(p))
        self.assertFalse(self.m.db.in_transaction)

    def test_invalid_password_and_identity(self):
        self.assertIsNone(self.a.prove(self.member, self.new))
        self.assertIsNone(self.a.prove(self.member, "short"))
        self.assertIsNone(self.a.prove("not-a-uuid", self.password))
        self.assertIsNone(self.a.prove(str(uuid.uuid4()), self.password))
        self.assertIsNone(self.a.prove(self.founder, self.password))
        self.assertIsNone(self.a.prove(self.goose, self.password))

    def test_ineligible_accounts(self):
        self.m.lock(self.member)
        self.assertIsNone(self.a.prove(self.member, self.password))
        self.m.lock(self.member, False)
        self.m.suspend(self.member)
        self.assertIsNone(self.a.prove(self.member, self.password))
        self.m.suspend(self.member, False)
        self.m.revoke(self.member)
        self.assertIsNone(self.a.prove(self.member, self.password))

    def test_lock_unlock_during_derivation(self):
        m = self.other()
        def change():
            m.lock(self.member)
            m.lock(self.member, False)
        self.assertIsNone(self.interleave(change))
        self.assertIsNotNone(self.a.prove(self.member, self.password))

    def test_suspend_resume_during_derivation(self):
        m = self.other()
        def change():
            m.suspend(self.member)
            m.suspend(self.member, False)
        self.assertIsNone(self.interleave(change))
        self.assertIsNotNone(self.a.prove(self.member, self.password))

    def test_rotation_during_derivation(self):
        m = self.other()
        def change():
            self.assertTrue(Credentials(m).replace_password(self.member, self.password, self.new))
        self.assertIsNone(self.interleave(change))
        self.assertIsNone(self.a.prove(self.member, self.password))
        self.assertIsNotNone(self.a.prove(self.member, self.new))

    def test_recovery_during_derivation(self):
        recovery = Recovery(self.m)
        recovery.initialize()
        codes = recovery.issue(self.member, self.password)
        self.assertIsNotNone(codes)
        m = self.other()
        def change():
            self.assertTrue(Recovery(m).recover(self.member, codes[0], self.new))
        self.assertIsNone(self.interleave(change))
        self.assertIsNone(self.a.prove(self.member, self.password))
        self.assertIsNotNone(self.a.prove(self.member, self.new))

    def test_revocation_during_derivation(self):
        m = self.other()
        self.assertIsNone(self.interleave(lambda: m.revoke(self.member)))

    def test_unrelated_change_does_not_reject(self):
        m = self.other()
        self.assertIsNotNone(self.interleave(lambda: m.lock(self.founder)))

    def test_rollback_does_not_reject(self):
        m = self.other()
        def change():
            try:
                with m.transaction():
                    m.db.execute("UPDATE identities SET security_locked=1 WHERE member_uuid=?", (self.member,))
                    raise RuntimeError("rollback")
            except RuntimeError:
                pass
        self.assertIsNotNone(self.interleave(change))

    def test_schema_damage_during_derivation(self):
        m = self.other()
        def change():
            with m.transaction():
                m.db.execute("DROP TRIGGER credential_immutable_v1")
        self.assertIsNone(self.interleave(change))

    def test_missing_extension_rejects_without_hash(self):
        with self.m.transaction():
            self.m.db.execute("DROP TRIGGER security_generation_account_v1")
        with patch("radnet.authentication.derive") as hash_password:
            self.assertIsNone(self.a.prove(self.member, self.password))
            hash_password.assert_not_called()

    def test_outer_transaction_is_not_committed_or_rolled_back(self):
        with self.m.transaction():
            self.assertIsNone(self.a.prove(self.member, self.password))
            self.assertTrue(self.m.db.in_transaction)

    def test_database_error_fails_closed(self):
        with patch.object(self.a, "_snapshot", side_effect=sqlite3.OperationalError("synthetic")):
            self.assertIsNone(self.a.prove(self.member, self.password))
        self.assertFalse(self.m.db.in_transaction)
