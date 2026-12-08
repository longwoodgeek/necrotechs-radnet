"""Integrated security invariants; isolated socket pairs and disposable archives."""
import socket
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch

from radnet.admission import AdmissionBudget
from radnet.boards import Boards
from radnet.core import EventStore
from radnet.captains_log import CaptainsLog
from radnet.doorbell import handle_client
from radnet.interactive_doorbell import handle_session
from radnet.telnet import RadnetServer, SessionHandler
from radnet.terminal import SessionPolicy


class SecurityIntegrationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "journal.sqlite3"
        self.board = Boards(self.path).create_board("General", "SysOp")
        Boards(self.path).post(self.board, "SysOp", "Reference", "Preserve me")
        CaptainsLog(self.path).create("SysOp", "Log", "Original")
        store = EventStore(self.path)
        try:
            store.append("message.create", "SysOp", "Legacy recovery reference")
        finally:
            store.close()
        self.before = self.path.read_bytes()

    def exchange(self, handler, command):
        client, server = socket.socketpair()
        with client, server:
            client.settimeout(2)
            client.sendall(command)
            client.shutdown(socket.SHUT_WR)
            handler(server, self.path)
            server.shutdown(socket.SHUT_WR)
            chunks = []
            while chunk := client.recv(8192):
                chunks.append(chunk)
            return b"".join(chunks).decode("utf-8", errors="replace")

    def telnet(self, command, **options):
        with RadnetServer(("127.0.0.1", 0), self.path, settle=0,
                          ansi=False, log=lambda _: None, **options) as config:
            return self.exchange(lambda sock, _: SessionHandler(
                sock, ("127.0.0.1", 1), config), command)

    def assert_preserved(self):
        self.assertEqual(self.path.read_bytes(), self.before)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM events").fetchone(), (4,))
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))

    def test_one_shot_budget_failure_then_recovery(self):
        with patch("radnet.sqlite_read.MAX_REMOTE_RESULT_BYTES", 1):
            self.assertIn("unavailable", self.exchange(handle_client, b"1\n").lower())
        response = self.exchange(handle_client, b"1\n")
        self.assertIn("RECENT LOCAL EVENTS", response)
        self.assertIn("Legacy recovery reference", response)
        self.assert_preserved()

    def test_interactive_budget_failure_then_recovery(self):
        with patch("radnet.sqlite_read.MAX_REMOTE_ROWS", 0):
            response = self.exchange(handle_session, b"1\n0\n0\n")
            self.assertIn("unavailable", response.lower())
            self.assertNotIn("Reference", response)
        self.assertIn("Reference", self.exchange(handle_session, b"1\n1\n0\n0\n0\n"))
        self.assert_preserved()

    def test_telnet_budget_failure_then_recovery(self):
        with patch("radnet.sqlite_read.MAX_REMOTE_RESULT_BYTES", 1):
            response = self.telnet(b"1\n0\n")
            self.assertIn("Board operation rejected", response)
        self.assertIn("Reference", self.telnet(b"1\n1\n0\n0\n0\n"))
        self.assert_preserved()

    def test_compound_metadata_and_journal_failure(self):
        identity = self.path.parent / "radnet-station.json"
        identity.write_bytes(b"x" * 8193)
        with patch("radnet.sqlite_read.MAX_REMOTE_ROWS", 0):
            for handler, command in ((handle_client, b"2\n"), (handle_session, b"2\n0\n")):
                result = self.exchange(handler, command)
                self.assertIn("unavailable", result.lower())
                self.assertIn("INVALID / UNREADABLE", result.replace("\n", " "))
                self.assertNotIn("checks passed", result)
        self.assertEqual(identity.read_bytes(), b"x" * 8193)
        self.assert_preserved()

    def test_one_shot_rejects_nonmenu_input(self):
        self.assertIn("No commands executed", self.exchange(handle_client, b"new post\n"))
        self.assert_preserved()

    def test_interactive_rejects_write_selection(self):
        response = self.exchange(handle_session, b"1\nn\n0\n0\n")
        self.assertIn("No commands executed", response.replace("\n", " "))
        self.assert_preserved()

    def test_telnet_board_write_denied(self):
        response = self.telnet(b"1\nn\n1\nn\n0\n0\n0\n")
        self.assertEqual(response.count("Posting is disabled"), 2)
        self.assert_preserved()

    def test_telnet_log_write_export_denied(self):
        response = self.telnet(b"3\n2\n6\n5\n0\n0\n")
        self.assertEqual(response.count("Posting is disabled"), 2)
        self.assertIn("Export is disabled", response)
        self.assert_preserved()

    def test_remote_policy_cannot_enable_write_or_export(self):
        policy = SessionPolicy(remote=True, allow_posting=True, allow_export=True)
        self.assertFalse(policy.can_post)
        self.assertFalse(policy.can_export)

    def test_combined_admission_and_capacity_recovery(self):
        import socketserver
        now = [0.0]
        with RadnetServer(("127.0.0.1", 0), self.path, max_sessions=1,
                          log=Mock()) as server:
            server.admission = AdmissionBudget(1, 1, clock=lambda: now[0])
            peer = ("127.0.0.1", 1)
            with patch.object(socketserver.ThreadingMixIn, "process_request") as spawn, patch.object(server, "shutdown_request"):
                self.assertTrue(server.slots.acquire(blocking=False))
                try:
                    server.process_request(Mock(), peer)
                    server.process_request(Mock(), peer)
                    spawn.assert_not_called()
                    self.assertEqual((server.refusals.busy, server.refusals.rate), (1, 1))
                finally:
                    server.slots.release()
                server.process_request(Mock(), peer)
                spawn.assert_not_called()
                now[0] = 1.0
                server.process_request(Mock(), peer)
                spawn.assert_called_once()
                server.slots.release()
        self.assert_preserved()

    def test_malformed_input_cannot_dispatch_during_budget_failure(self):
        with patch("radnet.sqlite_read.MAX_REMOTE_ROWS", 0):
            for handler in (handle_client, handle_session):
                with patch(handler.__module__ + ".page") as page:
                    self.exchange(handler, b"2\xff\n")
                    page.assert_not_called()
        self.assert_preserved()

    def test_readonly_connection_rejects_write_under_budget(self):
        from radnet.sqlite_read import read_connection
        with patch("radnet.sqlite_read.MAX_REMOTE_ROWS", 0):
            with read_connection(self.path, remote=True) as db:
                with self.assertRaises(sqlite3.Error):
                    db.execute("DELETE FROM events")
        self.assert_preserved()

    def test_connection_start_failure_then_admission_recovery(self):
        import socketserver
        now = [0.0]
        with RadnetServer(("127.0.0.1", 0), self.path, max_sessions=1,
                          log=Mock()) as server:
            server.admission = AdmissionBudget(1, 1, clock=lambda: now[0])
            peer = ("127.0.0.1", 1)
            with patch.object(socketserver.ThreadingMixIn, "process_request", side_effect=RuntimeError("test failure")):
                with self.assertRaises(RuntimeError):
                    server.process_request(Mock(), peer)
            now[0] = 1.0
            with patch.object(socketserver.ThreadingMixIn, "process_request") as spawn:
                server.process_request(Mock(), peer)
                spawn.assert_called_once()
                server.slots.release()
        self.assert_preserved()
