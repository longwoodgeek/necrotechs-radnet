"""REC-010/011: normalize bounded fields and preserve legitimate glyphs."""
import tempfile
import unittest
from pathlib import Path
from radnet.boards import Boards, BoardError
from radnet.captains_log import CaptainsLog, LogError
from radnet.terminal import safe_text
from radnet.presentation import render_remote
from radnet.colors import severity


class TextPolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "journal.sqlite3"
        self.boards = Boards(self.path)
        self.log = CaptainsLog(self.path)

    def test_normalize_before_field_length(self):
        title = "x" * 100
        board = self.boards.create_board(" " + title + " ", "op")
        root = self.log.create("op", " " + title + " ", "body")
        self.assertEqual(self.boards.boards()[0]["title"], title)
        self.assertEqual(self.log.history(root)[0]["data"]["title"], title)

    def test_boundary_controls_rejected_not_stripped(self):
        for bad in ("\rtitle", "title\x85", "title\x1f", "title\u202e", "title\ud800"):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(BoardError):
                    self.boards.create_board(bad, "op")
                with self.assertRaises(LogError):
                    self.log.create("op", bad, "body")
        self.assertFalse(self.path.exists())

    def test_raw_whitespace_input_bounded(self):
        bad = " " * 16384 + "title"
        with self.assertRaises(BoardError):
            self.boards.create_board(bad, "op")
        with self.assertRaises(LogError):
            self.log.create("op", bad, "body")
        self.assertFalse(self.path.exists())

    def test_unicode_preserved_in_storage_and_presentation(self):
        title = "日本語 café e\u0301 \ue000 \U0010fffd"
        self.boards.create_board(title, "op")
        root = self.log.create("op", title, "body")
        self.assertEqual(self.boards.boards()[0]["title"], title)
        self.assertEqual(self.log.history(root)[0]["data"]["title"], title)
        self.assertEqual(safe_text(title), title)
        self.assertEqual(render_remote(title, 80), title + "\n")

    def test_control_neutralization_consistent(self):
        value = "a\x1b\x9b\u202e\ud800b"
        self.assertEqual(safe_text(value), "a    b")
        self.assertEqual(severity("WARN", value), "[WARN] a    b")
