"""REC-014: navigate by committed event ID, including intervening posts."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from radnet.boards import Boards, BoardError
from radnet.terminal import interactive_boards


class PostNavigationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "journal.sqlite3"
        self.boards = Boards(self.path)
        self.board = self.boards.create_board("General", "operator")

    def fill(self, count):
        for n in range(count):
            self.boards.post(self.board, "operator", f"Existing {n}", "body")

    def test_page_for_event_after_intervening_post(self):
        self.fill(9)
        eid = self.boards.post(self.board, "operator", "Target", "body")
        self.boards.post(self.board, "other", "Later", "body")
        self.assertEqual(self.boards.pages(self.board), 2)
        self.assertEqual(self.boards.page_for_event(self.board, eid), 1)

    def test_missing_and_cross_board_event(self):
        other = self.boards.create_board("Other", "operator")
        eid = self.boards.post(other, "operator", "Other post", "body")
        for target in (eid, "0" * 64):
            with self.assertRaisesRegex(BoardError, "Post not found"):
                self.boards.page_for_event(self.board, target)

    def test_terminal_post_with_intervening_writer(self):
        self.fill(9)
        original = Boards.post

        def post_and_interleave(service, *args, **kwargs):
            eid = original(service, *args, **kwargs)
            original(Boards(self.path), self.board, "other", "Later", "body")
            return eid

        output = []
        answers = iter(["1", "n", "operator", "Target", "body", "0", "0"])
        with patch.object(Boards, "post", post_and_interleave):
            interactive_boards(self.path, lambda prompt: next(answers), output.append)
        after_save = output[next(i for i, line in enumerate(output)
                                 if line.startswith("Posted locally:")):]
        self.assertIn("General // PAGE 1", "\n".join(after_save))
        self.assertIn("[10] Target", "\n".join(after_save))
        self.assertNotIn("General // PAGE 2", "\n".join(after_save))

    def test_reply_navigates_to_saved_event(self):
        self.fill(10)
        output = []
        answers = iter(["1", "1", "y", "operator", "reply", "0", "0"])
        interactive_boards(self.path, lambda prompt: next(answers), output.append)
        after_save = output[output.index("Reply saved locally."):]
        self.assertIn("General // PAGE 2", "\n".join(after_save))
        self.assertIn("[1] Re: Existing 0", "\n".join(after_save))

    def test_navigation_failure_does_not_claim_write_failure(self):
        output = []
        answers = iter(["1", "n", "operator", "Saved", "body", "0", "0"])
        with patch.object(Boards, "page_for_event", side_effect=BoardError("unavailable")):
            interactive_boards(self.path, lambda prompt: next(answers), output.append)
        self.assertIn("Post saved; navigation unavailable", "\n".join(output))
        self.assertNotIn("Board operation rejected", "\n".join(output))
        self.assertEqual(self.boards.messages(self.board)[0]["title"], "Saved")
