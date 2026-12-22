"""A2 internal session boundary tests; no protected mutation or authority."""
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch
from radnet.members import Members
from radnet.credentials import Credentials
from radnet.security_generation import SecurityGenerations
from radnet.sessions import Sessions

class SessionBoundaryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"registry.db"
        self.station = str(uuid4())
        self.m = Members.initialize(self.path,self.station)
        self.addCleanup(self.m.close)
        self.member = self.m.provision_sysop("founder","Founder")
        c = Credentials(self.m)
        c.initialize()
        c.enroll(self.member,"boundary test passphrase")
        SecurityGenerations(self.m).initialize()
        self.now = 100.
        self.s = Sessions(self.path,self.station,clock=lambda:self.now)
        self.addCleanup(self.s.close)
        self.context = self.s.connection()
        self.handle = self.s.login(self.context,self.member,"boundary test passphrase")
        self.assertIsNotNone(self.handle)
        self.captured = self.s._capture(self.context,self.handle)
        self.assertIsNotNone(self.captured)

    def check(self, members=None, context=None, captured=None):
        m = self.m if members is None else members
        with m.transaction():
            with self.s._lock:
                return self.s._revalidate_locked(m,
                    self.context if context is None else context,self.handle,
                    self.captured if captured is None else captured)

    def test_current_session(self):
        self.assertEqual(self.check(),self.member)

    def test_unexpected_attachment_denied(self):
        self.m.db.execute("ATTACH DATABASE ':memory:' AS extra")
        self.assertIsNone(self.check())

    def test_wrong_connection(self):
        self.assertIsNone(self.check(context=self.s.connection()))

    def test_no_transaction(self):
        with self.s._lock:
            self.assertIsNone(self.s._revalidate_locked(self.m,self.context,self.handle,self.captured))

    def test_logout_before_admission(self):
        self.s.logout(self.context,self.handle)
        self.assertIsNone(self.check())

    def test_disconnect_before_admission(self):
        self.s.disconnect(self.context)
        self.assertIsNone(self.check())

    def test_generation_changed(self):
        self.m.lock(self.member)
        self.m.lock(self.member,False)
        self.assertIsNone(self.check())

    def test_exact_idle_expiry(self):
        self.now += 900
        self.assertIsNone(self.check())

    def test_renewal_preserves_incarnation(self):
        self.now += 800
        self.assertEqual(self.s.validate(self.context,self.handle,activity=True),self.member)
        self.now += 101
        self.assertEqual(self.check(),self.member)

    def test_reused_handle_rejects_captured_incarnation(self):
        self.s.logout(self.context,self.handle)
        with patch("radnet.sessions.secrets.token_bytes",return_value=self.handle):
            self.assertEqual(self.s.login(self.context,self.member,"boundary test passphrase"),self.handle)
        self.assertIsNone(self.check())
        self.assertEqual(self.check(captured=self.s._capture(self.context,self.handle)),self.member)

    def test_clock_rollback_invalidates(self):
        self.now -= 1
        with self.assertRaises(ValueError):
            self.check()
        self.now += 2
        self.assertIsNone(self.check())

    def test_wrong_database_same_station(self):
        other = Members.initialize(self.path.with_name("other.db"),self.station)
        try:
            self.assertIsNone(self.check(members=other))
        finally:
            other.close()

    def test_expiry_during_snapshot(self):
        from radnet.authentication import Authentication
        original = Authentication._snapshot
        def advance(auth,member):
            result = original(auth,member)
            self.now += 900
            return result
        with patch.object(Authentication,"_snapshot",advance):
            self.assertIsNone(self.check())

    def test_legacy_validation_rejects_replacement(self):
        original = self.s._generation
        def replace(member):
            value = original(member)
            self.s.logout(self.context,self.handle)
            with patch("radnet.sessions.secrets.token_bytes",return_value=self.handle):
                self.assertEqual(self.s.login(self.context,member,"boundary test passphrase"),self.handle)
            return value
        with patch.object(self.s,"_generation",replace):
            self.assertIsNone(self.s.validate(self.context,self.handle))
        self.assertEqual(self.s.validate(self.context,self.handle),self.member)
