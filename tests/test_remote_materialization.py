"""Remote materialization limits: real SQLite and archive preservation."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from contextlib import closing
from unittest.mock import patch

from radnet.sqlite_read import read_connection
from radnet.boards import Boards, BoardError
from radnet.captains_log import CaptainsLog, LogError
from radnet.terminal import read_events, station_status, SessionPolicy


class MaterializationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "journal.sqlite3"
        self.board = Boards(self.path).create_board("General", "SysOp")
        self.log = CaptainsLog(self.path).create("SysOp", "Log", "Body")

    def test_row_count_exact_boundary_and_rejection(self):
        with patch("radnet.sqlite_read.MAX_REMOTE_ROWS", 2):
            with read_connection(self.path, remote=True) as db:
                self.assertEqual(len(db.execute("SELECT id FROM events").fetchall()), 2)
                with self.assertRaises(sqlite3.OperationalError):
                    db.execute("SELECT 1").fetchone()

    def test_byte_count_cumulative_across_statements(self):
        with patch("radnet.sqlite_read.MAX_REMOTE_RESULT_BYTES", 6):
            with read_connection(self.path, remote=True) as db:
                self.assertEqual(db.execute("SELECT 'abc'").fetchone(), ("abc",))
                self.assertEqual(db.execute("SELECT 'def'").fetchone(), ("def",))
                with self.assertRaises(sqlite3.OperationalError):
                    db.execute("SELECT 'g'").fetchone()

    def test_unicode_counts_utf8_bytes(self):
        with patch("radnet.sqlite_read.MAX_REMOTE_RESULT_BYTES", 3):
            with read_connection(self.path, remote=True) as db:
                self.assertEqual(db.execute("SELECT 'é'").fetchone(), ("é",))
                with self.assertRaises(sqlite3.OperationalError):
                    db.execute("SELECT 'é'").fetchone()

    def test_native_length_limit_rejects_large_blob(self):
        with patch("radnet.sqlite_read.MAX_REMOTE_ROW_BYTES", 4096):
            with read_connection(self.path, remote=True) as db:
                with self.assertRaises(sqlite3.Error):
                    db.execute("SELECT zeroblob(4097)").fetchone()

    def test_fetchall_rejection_closes_connection(self):
        with patch("radnet.sqlite_read.MAX_REMOTE_ROWS", 1):
            with self.assertRaises(sqlite3.OperationalError):
                with read_connection(self.path, remote=True) as db:
                    db.execute("SELECT id FROM events").fetchall()
        with self.assertRaises(sqlite3.ProgrammingError):
            db.execute("SELECT 1")

    def test_remote_services_fail_closed_and_preserve_journal(self):
        before = self.path.read_bytes()
        with patch("radnet.sqlite_read.MAX_REMOTE_RESULT_BYTES", 1):
            with self.assertRaises(BoardError):
                Boards(self.path, remote=True).boards()
            with self.assertRaises(LogError):
                CaptainsLog(self.path, remote=True).browse()
            events, error = read_events(self.path, remote=True)
            self.assertEqual(events, [])
            self.assertIn("unavailable", error.lower())
            status = station_status(self.path, SessionPolicy(remote=True))
            self.assertIn("unavailable", status.lower())
            self.assertNotIn("checks passed", status)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(len(Boards(self.path, remote=True).boards()), 1)
        self.assertEqual(len(CaptainsLog(self.path, remote=True).browse()), 1)

    def test_local_read_ignores_remote_limits(self):
        with patch("radnet.sqlite_read.MAX_REMOTE_ROWS", 0), patch("radnet.sqlite_read.MAX_REMOTE_RESULT_BYTES", 0):
            self.assertEqual(len(Boards(self.path).boards()), 1)
            self.assertEqual(len(CaptainsLog(self.path).browse()), 1)
            self.assertEqual(len(read_events(self.path)[0]), 2)
            self.assertIn("checks passed", station_status(self.path))

    def test_large_stored_envelope_rejected_without_mutation(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO events VALUES(?,?,?)", ("large", "x" * 300000, 3))
        before = self.path.read_bytes()
        events, error = read_events(self.path, remote=True)
        self.assertEqual(events, [])
        self.assertIn("unavailable", error.lower())
        self.assertEqual(self.path.read_bytes(), before)
