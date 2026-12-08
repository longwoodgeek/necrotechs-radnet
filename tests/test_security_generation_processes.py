"""Independent-process security generation visibility and rollback qualification."""
import multiprocessing
import tempfile
import unittest
import uuid
from pathlib import Path

from radnet.members import Members
from radnet.credentials import Credentials
from radnet.security_generation import SecurityGenerations


def worker(path, station, member, channel):
    m = None
    try:
        m = Members(path, station)
        g = SecurityGenerations(m)
        channel.send(("ready", g.current(member)))
        if not channel.poll(15) or channel.recv() != "change":
            raise RuntimeError("missing change command")
        m.lock(member)
        channel.send(("locked", g.current(member)))
        if not channel.poll(15) or channel.recv() != "unlock":
            raise RuntimeError("missing unlock command")
        m.lock(member, False)
        channel.send(("unlocked", g.current(member)))
        if not channel.poll(15) or channel.recv() != "rollback":
            raise RuntimeError("missing rollback command")
        try:
            with m.transaction():
                m.db.execute("UPDATE identities SET security_locked=1 WHERE member_uuid=?", (member,))
                channel.send(("uncommitted", g.current(member)))
                if not channel.poll(15) or channel.recv() != "abort":
                    raise RuntimeError("missing abort command")
                raise ValueError("deliberate rollback")
        except ValueError:
            pass
        channel.send(("rolled_back", g.current(member)))
    except Exception as exc:
        channel.send(("error", type(exc).__name__))
    finally:
        if m is not None:
            m.close()
        channel.close()


class SecurityGenerationProcessTests(unittest.TestCase):
    def test_cross_process_visibility_and_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "members.db"
            station = str(uuid.uuid4())
            m = Members.initialize(path, station)
            self.addCleanup(m.close)
            m.provision_sysop("founder", "Founder")
            member = m.allocate("member", "Member")
            Credentials(m).initialize()
            g = SecurityGenerations(m)
            g.initialize()
            original = g.current(member)
            ctx = multiprocessing.get_context("spawn")
            parent, child = ctx.Pipe()
            proc = ctx.Process(target=worker, args=(path, station, member, child))
            started = False
            def report(expected):
                self.assertTrue(parent.poll(20), "worker timed out")
                phase, value = parent.recv()
                self.assertEqual(phase, expected)
                self.assertIsInstance(value, bytes)
                self.assertEqual(len(value), 32)
                return value
            try:
                proc.start()
                started = True
                child.close()
                self.assertEqual(report("ready"), original)
                parent.send("change")
                locked = report("locked")
                self.assertNotEqual(locked, original)
                self.assertEqual(g.current(member), locked)
                parent.send("unlock")
                unlocked = report("unlocked")
                self.assertNotIn(unlocked, (original, locked))
                self.assertEqual(g.current(member), unlocked)
                parent.send("rollback")
                tentative = report("uncommitted")
                self.assertNotEqual(tentative, unlocked)
                self.assertEqual(g.current(member), unlocked)
                parent.send("abort")
                self.assertEqual(report("rolled_back"), unlocked)
                self.assertEqual(g.current(member), unlocked)
                self.assertEqual(m.get(member)["security_locked"], 0)
                proc.join(20)
                self.assertEqual(proc.exitcode, 0)
                self.assertEqual(m.db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            finally:
                if started:
                    if proc.is_alive():
                        proc.terminate()
                    proc.join(5)
                    if proc.is_alive():
                        proc.kill()
                        proc.join(5)
                proc.close()
                parent.close()
                child.close()
                m.close()
