"""Small limits exercise the same read paths as a full journal."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from radnet import bridge, core, remote_log, sqlite_read, station, terminal
from radnet.captains_log import CaptainsLog, LogError
from radnet.interactive_doorbell import handle_session
from radnet.telnet import TelnetSession


class BedrockTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "journal.db"
        self.log = CaptainsLog(self.path)

    def test_incomplete_is_distinct_from_damage(self):
        self.log.create("A", "Title", "Body")
        with patch.object(sqlite_read, "MAX_REMOTE_ROWS", 0):
            status = terminal.station_status(self.path, remote_read=True)
            self.assertIn("Integrity unverified", status)
            self.assertNotIn("checks passed", status)
            self.assertNotIn("degraded", status)
            message, records = remote_log.entries(self.path)
            self.assertIn("read limit reached", message)
            self.assertEqual(records, [])
        self.assertIn("checks passed", terminal.station_status(self.path))
        self.assertEqual(len(self.log.browse()), 1)

    def test_single_scan_and_stale_correction(self):
        root = self.log.create("A", "Title", "Body")
        with patch.object(core, "event_id", wraps=core.event_id) as digest, \
                patch.object(self.log, "_snapshot", side_effect=AssertionError):
            self.log.correct(root, root, "A", "New", "Body", "Typo")
            self.assertEqual(digest.call_count, 2)
        with self.assertRaises(LogError):
            self.log.correct(root, root, "A", "Stale", "Body", "Typo")
        self.assertEqual(len(self.log.history(root)), 2)

    def test_crlf_one_selection(self):
        sock = Mock()
        sock.recv.side_effect = [bytes([b]) for b in b"2\r\n2\r0\n"]
        handle_session(sock, self.path)
        output = b"".join(call.args[0] for call in sock.sendall.call_args_list)
        self.assertNotIn(b"Unknown selection", output)
        self.assertEqual(output.count(b"STATION STATUS"), 2)

    def test_backspace_and_delete(self):
        for char in ("x", "é", "—", "🪿"):
            for key in (b"\x08", b"\x7f"):
                session = TelnetSession(Mock())
                session._queue(b"A"+char.encode()+key+b"B\r\n")
                self.assertEqual(session.readline(), "AB")

    def test_export_sync_error_leaves_no_partial_file(self):
        station.initialize(self.path.parent / "radnet-station.json", "Test")
        self.log.create("A", "Title", "Body")
        target = self.path.with_suffix(".jsonl")
        with patch.object(bridge.os, "fsync", side_effect=OSError("sync failed")):
            with self.assertRaisesRegex(OSError, "sync failed"):
                bridge.export_bundle(self.path, target)
        self.assertFalse(target.exists())
