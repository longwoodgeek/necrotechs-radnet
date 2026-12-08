"""Independent-process stale authentication proof qualification."""
import multiprocessing
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from radnet.authentication import Authentication
from radnet.credentials import Credentials, derive
from radnet.members import Members
from radnet.security_generation import SecurityGenerations


def proof_worker(path, station, member, password, channel):
    m = None
    try:
        m = Members(path, station)
        def rendezvous(value, salt):
            result = derive(value, salt)
            channel.send(("hashed", not m.db.in_transaction))
            if not channel.poll(30) or channel.recv() != "continue":
                raise RuntimeError("missing continuation")
            return result
        with patch("radnet.authentication.derive", side_effect=rendezvous):
            proof = Authentication(m).prove(member, password)
        channel.send(("result", proof is not None))
    except Exception as exc:
        channel.send(("error", type(exc).__name__))
    finally:
        if m is not None:
            m.close()
        channel.close()


class AuthenticationProcessTests(unittest.TestCase):
    def race(self, change):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "members.db"
            station = str(uuid.uuid4())
            password = "original test passphrase"
            m = Members.initialize(path, station)
            try:
                m.provision_sysop("founder", "Founder")
                member = m.allocate("member", "Member")
                c = Credentials(m)
                c.initialize()
                c.enroll(member, password)
                g = SecurityGenerations(m)
                g.initialize()
                before = g.current(member)
                ctx = multiprocessing.get_context("spawn")
                parent, child = ctx.Pipe()
                process = ctx.Process(target=proof_worker,
                    args=(path, station, member, password, child))
                started = False
                try:
                    process.start()
                    started = True
                    child.close()
                    self.assertTrue(parent.poll(30))
                    self.assertEqual(parent.recv(), ("hashed", True))
                    if change:
                        m.lock(member)
                        m.lock(member, False)
                        self.assertNotEqual(g.current(member), before)
                    else:
                        try:
                            with m.transaction():
                                m.db.execute("UPDATE identities SET security_locked=1 WHERE member_uuid=?", (member,))
                                raise ValueError("synthetic rollback")
                        except ValueError:
                            pass
                        self.assertEqual(g.current(member), before)
                    parent.send("continue")
                    self.assertTrue(parent.poll(30))
                    self.assertEqual(parent.recv(), ("result", not change))
                    process.join(10)
                    self.assertEqual(process.exitcode, 0)
                    self.assertIsNotNone(Authentication(m).prove(member, password))
                    self.assertEqual(m.db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                finally:
                    if started:
                        if process.is_alive():
                            process.terminate()
                        process.join(5)
                        if process.is_alive():
                            process.kill()
                            process.join(5)
                    process.close()
                    parent.close()
                    child.close()
            finally:
                m.close()

    def test_cross_process_lock_unlock_rejects_stale_proof(self):
        self.race(True)

    def test_cross_process_rollback_preserves_valid_proof(self):
        self.race(False)
