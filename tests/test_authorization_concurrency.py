"""A2.13.4 NASCAR: deterministic interleavings and commit fault injection."""
import sqlite3
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import test_authorization_execution as fixtures
from radnet.members import Members
from radnet import authorization_execution as engine

# Reuse fixture setup and helpers, not its test methods.
class ConcurrencyTests(unittest.TestCase):
    setUp = fixtures.ExecutionTests.setUp
    grant = fixtures.ExecutionTests.grant
    run_op = fixtures.ExecutionTests.run_op
    state = fixtures.ExecutionTests.state
    denied = fixtures.ExecutionTests.denied

    def wait(self, event):
        self.assertTrue(event.wait(15), "synchronization deadline exceeded")

    def pause_after_capture(self, competing):
        reached, release = threading.Event(), threading.Event()
        original = self.s._capture
        def capture(*args):
            result = original(*args)
            reached.set()
            self.wait(release)
            return result
        with ThreadPoolExecutor(max_workers=1) as pool:
            with patch.object(self.s, "_capture", side_effect=capture):
                future = pool.submit(self.run_op)
                try:
                    self.wait(reached)
                    competing()
                finally:
                    release.set()
                return future.result(timeout=15)

    def revoke_grant(self):
        with self.m.transaction():
            self.m.db.execute("DELETE FROM a2_permissions_v1 WHERE member_uuid=?", (self.member,))

    def test_revoke_before_transaction(self):
        self.grant()
        self.assertEqual(self.pause_after_capture(self.revoke_grant).status,"denied")
        self.state()

    def test_deny_before_transaction(self):
        self.grant()
        self.assertEqual(self.pause_after_capture(lambda:self.grant("deny")).status,"denied")
        self.state()

    def test_disconnect_before_transaction(self):
        self.grant()
        self.assertEqual(self.pause_after_capture(lambda:self.s.disconnect(self.context)).status,"denied")
        self.state()

    def test_lock_before_transaction(self):
        self.grant()
        self.assertEqual(self.pause_after_capture(lambda:self.m.lock(self.member)).status,"denied")
        self.state()

    def test_expiry_before_transaction(self):
        self.grant()
        def expire():
            self.now += 900
        self.assertEqual(self.pause_after_capture(expire).status,"denied")
        self.state()

    def test_replacement_before_transaction(self):
        self.grant()
        def replace():
            self.assertTrue(self.s.logout(self.context,self.handle))
            with patch("radnet.sessions.secrets.token_bytes",return_value=self.handle):
                self.assertEqual(self.s.login(self.context,self.member,self.password),self.handle)
        self.assertEqual(self.pause_after_capture(replace).status,"denied")
        self.state()
        self.assertEqual(self.run_op().status,"committed")

    def test_concurrent_duplicate_id(self):
        self.grant()
        barrier = threading.Barrier(2, timeout=15)
        original = self.s._capture
        def capture(*args):
            result = original(*args)
            barrier.wait()
            return result
        with patch.object(self.s,"_capture",side_effect=capture):
            with ThreadPoolExecutor(max_workers=2) as pool:
                a = pool.submit(self.run_op,value=41)
                b = pool.submit(self.run_op,value=42)
                results = [a.result(timeout=20),b.result(timeout=20)]
        self.assertEqual(sorted(r.status for r in results),["committed","duplicate"])
        value = 41 if results[0].status == "committed" else 42
        self.state(value,1)
        self.assertEqual(self.m.db.execute("SELECT value FROM aegis_audit_v1").fetchone()[0],value)

    def test_concurrent_distinct_operations(self):
        self.grant()
        barrier = threading.Barrier(2, timeout=15)
        original = self.s._capture
        def capture(*args):
            result = original(*args)
            barrier.wait()
            return result
        with patch.object(self.s,"_capture",side_effect=capture):
            with ThreadPoolExecutor(max_workers=2) as pool:
                a = pool.submit(self.run_op,value=41)
                b = pool.submit(self.run_op,operation=fixtures.uid(),value=42)
                self.assertEqual(a.result(timeout=20).status,"committed")
                self.assertEqual(b.result(timeout=20).status,"committed")
        rows = self.m.db.execute("SELECT value FROM aegis_audit_v1 ORDER BY rowid").fetchall()
        self.assertEqual(sorted(r[0] for r in rows),[41,42])
        self.state(rows[-1][0],2)

    def test_revocation_after_admission(self):
        self.grant()
        reached, release, competing = (threading.Event() for _ in range(3))
        original = engine._commit
        def commit(db):
            reached.set()
            self.wait(release)
            original(db)
        def revoke():
            m = Members(self.path,self.station)
            try:
                def trace(sql):
                    if sql == "BEGIN IMMEDIATE":
                        competing.set()
                m.db.set_trace_callback(trace)
                with m.transaction():
                    m.db.execute("DELETE FROM a2_permissions_v1 WHERE member_uuid=?",(self.member,))
            finally:
                m.close()
        with patch.object(engine,"_commit",side_effect=commit):
            with ThreadPoolExecutor(max_workers=2) as pool:
                a = pool.submit(self.run_op)
                try:
                    self.wait(reached)
                    b = pool.submit(revoke)
                    self.wait(competing)
                    self.assertFalse(b.done())
                finally:
                    release.set()
                self.assertEqual(a.result(timeout=20).status,"committed")
                b.result(timeout=20)
        self.state(42,1)
        self.assertEqual(self.run_op(operation=fixtures.uid()).status,"denied")

    def test_disconnect_after_admission(self):
        self.grant()
        reached, release, competing = (threading.Event() for _ in range(3))
        original = engine._commit
        def commit(db):
            reached.set()
            self.wait(release)
            original(db)
        def disconnect():
            competing.set()
            return self.s.disconnect(self.context)
        with patch.object(engine,"_commit",side_effect=commit):
            with ThreadPoolExecutor(max_workers=2) as pool:
                a = pool.submit(self.run_op)
                try:
                    self.wait(reached)
                    b = pool.submit(disconnect)
                    self.wait(competing)
                    self.assertFalse(b.done())
                finally:
                    release.set()
                self.assertEqual(a.result(timeout=20).status,"committed")
                self.assertTrue(b.result(timeout=20))
        self.state(42,1)
        self.assertEqual(self.run_op(operation=fixtures.uid()).status,"denied")

    def test_busy_database_fails_closed(self):
        self.grant()
        original = Members.__init__
        def short_timeout(m,*args,**kwargs):
            original(m,*args,**kwargs)
            m.db.execute("PRAGMA busy_timeout=0")
        with self.m.transaction():
            with patch.object(Members,"__init__",short_timeout):
                with ThreadPoolExecutor(max_workers=1) as pool:
                    self.assertEqual(pool.submit(self.run_op).result(timeout=15).status,"denied")
        self.state()

    def test_commit_fault_before_commit(self):
        self.grant()
        with patch.object(engine,"_commit",side_effect=sqlite3.OperationalError("injected")):
            self.assertEqual(self.run_op().status,"uncertain")
        self.state()
        # Trusted offline inspection shows no recorded effect in this controlled case.
        self.assertIsNone(self.m.db.execute("SELECT 1 FROM aegis_audit_v1 WHERE operation_uuid=?",(self.operation,)).fetchone())

    def test_commit_fault_after_commit(self):
        self.grant()
        original = engine._commit
        def lost_ack(db):
            original(db)
            raise sqlite3.OperationalError("injected lost acknowledgement")
        with patch.object(engine,"_commit",side_effect=lost_ack):
            self.assertEqual(self.run_op().status,"uncertain")
        self.state(42,1)
        row = self.m.db.execute("SELECT actor_uuid,resource_uuid,value FROM aegis_audit_v1 WHERE operation_uuid=?",(self.operation,)).fetchone()
        self.assertEqual(tuple(row),(self.member,self.resource,42))
        self.assertEqual(self.run_op(value=99).status,"duplicate")
        self.state(42,1)

    def test_silently_skipped_audit_rolls_back(self):
        self.grant()
        # Inject after schema checks to exercise the audit rollback itself.
        from radnet import authorization_execution as execution
        validate = execution._validate
        def inject(db):
            validate(db)
            db.execute("CREATE TRIGGER injected_fault BEFORE INSERT ON aegis_audit_v1 "
                       "BEGIN SELECT RAISE(IGNORE); END")
        with patch.object(execution, "_validate", side_effect=inject) as check:
            self.denied()
            check.assert_called_once()
