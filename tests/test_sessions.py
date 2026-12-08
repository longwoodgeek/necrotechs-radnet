"""A1.3 local registry qualification; disposable databases and real scrypt."""
import tempfile
import sqlite3
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch
from radnet.members import Members, MemberError
from radnet.credentials import Credentials
from radnet.security_generation import SecurityGenerations
from radnet.authentication import Authentication
from radnet.sessions import Sessions
from radnet.recovery import Recovery

class SessionsTests(unittest.TestCase):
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
        self.password = "original test passphrase"
        self.c = Credentials(self.m)
        self.c.initialize()
        self.c.enroll(self.member, self.password)
        self.g = SecurityGenerations(self.m)
        self.g.initialize()
        self.now = 100.0
        self.s = Sessions(self.path, self.station, clock=lambda: self.now)
        self.addCleanup(self.s.close)

    def login(self, member=None):
        context = self.s.connection()
        handle = self.s.login(context, member or self.member, self.password)
        self.assertIsInstance(handle, bytes)
        self.assertEqual(len(handle), 32)
        return context, handle

    def test_four_sessions_fifth_denied(self):
        entries = [self.login() for _ in range(4)]
        self.assertEqual(len({h for c,h in entries}), 4)
        self.assertIsNone(self.s.login(self.s.connection(), self.member, self.password))
        for c,h in entries:
            self.assertEqual(self.s.validate(c,h), self.member)

    def test_logout_releases_only_one_slot(self):
        a,b = self.login(),self.login()
        self.assertTrue(self.s.logout(*a))
        self.assertIsNone(self.s.validate(*a))
        self.assertEqual(self.s.validate(*b), self.member)
        self.login()

    def test_wrong_context_cannot_use_or_logout(self):
        a,b = self.login(),self.login()
        self.assertIsNone(self.s.validate(b[0],a[1]))
        self.assertFalse(self.s.logout(b[0],a[1]))
        self.assertEqual(self.s.validate(*a),self.member)

    def test_duplicate_context_rejected(self):
        c,h = self.login()
        self.assertIsNone(self.s.login(c,self.member,self.password))
        self.assertEqual(self.s.validate(c,h),self.member)

    def test_disconnect_terminates_context(self):
        c,h = self.login()
        self.assertTrue(self.s.disconnect(c))
        self.assertIsNone(self.s.validate(c,h))
        self.assertIsNone(self.s.login(c,self.member,self.password))

    def test_idle_exact_boundary(self):
        c,h = self.login()
        self.now += 899
        self.assertEqual(self.s.validate(c,h),self.member)
        self.now += 1
        self.assertIsNone(self.s.validate(c,h))

    def test_activity_renews_only_to_absolute_boundary(self):
        c,h = self.login()
        for _ in range(4):
            self.now += 800
            self.assertEqual(self.s.validate(c,h,activity=True),self.member)
        self.now += 400
        self.assertIsNone(self.s.validate(c,h,activity=True))

    def test_wrong_context_activity_does_not_renew(self):
        c,h = self.login()
        self.now += 899
        self.assertIsNone(self.s.validate(self.s.connection(),h,activity=True))
        self.now += 1
        self.assertIsNone(self.s.validate(c,h))

    def test_lock_unlock_invalidates_all_four(self):
        entries = [self.login() for _ in range(4)]
        self.m.lock(self.member)
        self.m.lock(self.member,False)
        for c,h in entries:
            self.assertIsNone(self.s.validate(c,h))
        self.login()

    def test_password_rotation_invalidates(self):
        c,h = self.login()
        self.assertTrue(self.c.replace_password(self.member,self.password,"replacement passphrase"))
        self.assertIsNone(self.s.validate(c,h))

    def test_prune_releases_invalidated_slots(self):
        entries = [self.login() for _ in range(4)]
        self.m.lock(self.member)
        self.m.lock(self.member,False)
        self.s.prune()
        self.login()
        for c,h in entries:
            self.assertIsNone(self.s.validate(c,h))

    def test_failed_login_releases_reservation(self):
        c = self.s.connection()
        self.assertIsNone(self.s.login(c,self.member,"incorrect passphrase"))
        self.assertIsNotNone(self.s.login(c,self.member,self.password))

    def test_system_cannot_login(self):
        self.assertIsNone(self.s.login(self.s.connection(),self.goose,self.password))

    def test_stale_proof_between_proof_and_admission(self):
        original = Authentication.prove
        def change(auth,member,password):
            result = original(auth,member,password)
            self.assertIsNotNone(result)
            self.m.lock(member)
            self.m.lock(member,False)
            return result
        c = self.s.connection()
        with patch.object(Authentication,"prove",change):
            self.assertIsNone(self.s.login(c,self.member,self.password))
        self.assertIsNotNone(self.s.login(c,self.member,self.password))

    def test_disconnect_during_proof(self):
        original = Authentication.prove
        c = self.s.connection()
        def change(auth,member,password):
            result = original(auth,member,password)
            self.assertTrue(self.s.disconnect(c))
            return result
        with patch.object(Authentication,"prove",change):
            self.assertIsNone(self.s.login(c,self.member,self.password))
        self.login()

    def test_database_failure_fails_closed(self):
        c,h = self.login()
        with self.m.transaction():
            self.m.db.execute("DROP TRIGGER credential_immutable_v1")
        self.assertIsNone(self.s.validate(c,h))
        self.assertIsNone(self.s.login(self.s.connection(),self.member,self.password))

    def test_restart_does_not_restore_session(self):
        c,h = self.login()
        self.s.close()
        other = Sessions(self.path,self.station)
        self.addCleanup(other.close)
        self.assertIsNone(other.validate(c,h))
        self.assertIsNone(other.validate(other.connection(),h))

    def test_duplicate_registry_denied(self):
        with self.assertRaises(MemberError):
            Sessions(self.path,self.station)

    def test_reduced_process_capacity(self):
        self.s.close()
        self.s = Sessions(self.path,self.station,per_member=2,capacity=2)
        self.addCleanup(self.s.close)
        self.login()
        self.login()
        self.c.enroll(self.founder,self.password)
        self.assertIsNone(self.s.login(self.s.connection(),self.founder,self.password))

    def test_invalid_capacity_configuration(self):
        for values in ({"per_member":0},{"capacity":33},{"per_member":5,"capacity":4},{"idle":0},{"lifetime":3601}):
            with self.assertRaises(ValueError):
                Sessions(self.path,self.station,**values)

    def test_recovery_invalidates_all_sessions(self):
        entries = [self.login() for _ in range(4)]
        recovery = Recovery(self.m)
        recovery.initialize()
        codes = recovery.issue(self.member,self.password)
        self.assertIsNotNone(codes)
        self.assertTrue(recovery.recover(self.member,codes[0],"replacement passphrase"))
        for entry in entries:
            self.assertIsNone(self.s.validate(*entry))
        self.assertIsNone(self.s.login(self.s.connection(),self.member,self.password))
        context = self.s.connection()
        handle = self.s.login(context,self.member,"replacement passphrase")
        self.assertIsNotNone(handle)
        self.assertEqual(self.s.validate(context,handle),self.member)

    def test_suspension_reinstatement_invalidates_sessions(self):
        entries = [self.login() for _ in range(2)]
        self.m.suspend(self.member)
        self.assertIsNone(self.s.validate(*entries[0]))
        self.m.suspend(self.member,False)
        self.assertIsNone(self.s.validate(*entries[1]))
        self.login()

    def test_revocation_invalidates_and_prevents_login(self):
        entry = self.login()
        self.m.revoke(self.member)
        self.assertIsNone(self.s.validate(*entry))
        self.assertIsNone(self.s.login(self.s.connection(),self.member,self.password))

    def test_expired_sessions_release_capacity(self):
        entries = [self.login() for _ in range(4)]
        self.now += 900
        self.login()
        for entry in entries:
            self.assertIsNone(self.s.validate(*entry))

    def test_reauthentication_never_accepts_old_handle(self):
        context,old = self.login()
        self.assertTrue(self.s.logout(context,old))
        new = self.s.login(context,self.member,self.password)
        self.assertIsNotNone(new)
        self.assertNotEqual(new,old)
        self.assertIsNone(self.s.validate(context,old))
        self.assertEqual(self.s.validate(context,new),self.member)

    def test_database_failure_during_admission_releases_slot(self):
        entries = [self.login() for _ in range(3)]
        context = self.s.connection()
        with patch("radnet.sessions.Members",side_effect=sqlite3.OperationalError("synthetic")):
            self.assertIsNone(self.s.login(context,self.member,self.password))
        handle = self.s.login(context,self.member,self.password)
        self.assertIsNotNone(handle)
        for entry in entries:
            self.assertEqual(self.s.validate(*entry),self.member)

    def test_handle_collision_preserves_existing_session(self):
        context,handle = self.login()
        other = self.s.connection()
        with patch("radnet.sessions.secrets.token_bytes",return_value=handle):
            self.assertIsNone(self.s.login(other,self.member,self.password))
        self.assertEqual(self.s.validate(context,handle),self.member)
        self.assertIsNone(self.s.validate(other,handle))
        self.assertIsNotNone(self.s.login(other,self.member,self.password))

    def test_expiration_during_validation(self):
        context,handle = self.login()
        self.now += 899
        original = self.s._generation
        def advance(member):
            value = original(member)
            self.now += 1
            return value
        with patch.object(self.s,"_generation",side_effect=advance):
            self.assertIsNone(self.s.validate(context,handle,activity=True))
        self.assertIsNone(self.s.validate(context,handle))

    def test_other_account_session_survives_invalidation(self):
        self.c.enroll(self.founder,self.password)
        a,b = self.login(),self.login(self.founder)
        self.m.lock(self.member)
        self.assertIsNone(self.s.validate(*a))
        self.assertEqual(self.s.validate(*b),self.founder)
