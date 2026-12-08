"""Independent-process recovery races; disposable registries, real scrypt."""
import multiprocessing
import tempfile
import time
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from radnet.credentials import Credentials, derive
from radnet.members import Members
from radnet.recovery import Recovery


def attempt(path, station, member, code, password, barrier, output):
    m = None
    reached = False
    try:
        m = Members(path, station)

        def rendezvous(value, salt):
            nonlocal reached
            result = derive(value, salt)
            barrier.wait(timeout=30)
            reached = True
            return result

        with patch("radnet.recovery.derive", side_effect=rendezvous):
            result = Recovery(m).recover(member, code, password)
        output.send(("ok", reached, result))
    except Exception as exc:
        output.send(("error", reached, type(exc).__name__))
    finally:
        if m is not None:
            m.close()
        output.close()


class RecoveryProcessTests(unittest.TestCase):
    def race(self, same_key):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "members.db"
            station = str(uuid.uuid4())
            original = "original test passphrase"
            passwords = ("replacement test phrase A", "replacement test phrase B")
            m = Members.initialize(path, station)
            try:
                m.provision_sysop("founder", "Founder")
                member = m.allocate("member", "Member")
                identity = m.get(member)
                c = Credentials(m)
                c.initialize()
                c.enroll(member, original)
                r = Recovery(m)
                r.initialize()
                codes = r.issue(member, original)
                self.assertIsNotNone(codes)
            finally:
                m.close()

            ctx = multiprocessing.get_context("spawn")
            barrier = ctx.Barrier(2)
            children = []
            receivers = []
            try:
                for i in range(2):
                    receiver, sender = ctx.Pipe(duplex=False)
                    receivers.append(receiver)
                    process = ctx.Process(target=attempt, args=(
                        path, station, member, codes[0 if same_key else i],
                        passwords[i], barrier, sender))
                    try:
                        process.start()
                        children.append(process)
                    finally:
                        sender.close()
                deadline = time.monotonic() + 60
                reports = []
                for receiver in receivers:
                    self.assertTrue(receiver.poll(max(0, deadline-time.monotonic())),
                                    "Recovery worker timed out")
                    reports.append(receiver.recv())
                for process in children:
                    process.join(max(0, deadline-time.monotonic()))
                    self.assertEqual(process.exitcode, 0)
                self.assertTrue(all(report[:2] == ("ok", True) for report in reports),
                                "Both workers must finish real derivation and rendezvous")
                results = [report[2] for report in reports]
                self.assertEqual(results.count(True), 1)
                self.assertEqual(results.count(False), 1)
            finally:
                for process in children:
                    if process.is_alive():
                        process.terminate()
                    process.join(5)
                    if process.is_alive():
                        process.kill()
                        process.join(5)
                    process.close()
                for receiver in receivers:
                    receiver.close()

            m = Members(path, station)
            try:
                c = Credentials(m)
                self.assertEqual(m.get(member), identity)
                self.assertFalse(c.verify(member, original))
                for i, password in enumerate(passwords):
                    self.assertEqual(c.verify(member, password), results[i])
                self.assertEqual(m.db.execute(
                    "SELECT count(*) FROM recovery_codes_v1").fetchone()[0], 0)
                self.assertEqual([row[0] for row in m.db.execute(
                    "SELECT action FROM recovery_audit_v1 ORDER BY event_id")],
                    ["issued", "recovered"])
                self.assertEqual(m.db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            finally:
                m.close()

    def test_same_key_independent_processes(self):
        self.race(same_key=True)

    def test_different_keys_independent_processes(self):
        self.race(same_key=False)
