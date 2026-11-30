"""Imported records keep their origin label in the loopback Doorbell views and over its socket."""
import socket
import tempfile
import threading
import unittest
from pathlib import Path

from radnet.boards import Boards
from radnet.interactive_doorbell import HOST, serve
from radnet.remote_boards import board_list, post_list, post_detail


class RemoteOrigin(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "journal.sqlite3"
        boards = Boards(self.db)
        self.board = boards.create_board("Net", "Bridge", origin="axis:net:1")
        boards.post(self.board, "Caller", "Imported", "hello", origin="axis:board:7",
                    parent_origin="axis:board:6")
        boards.post(self.board, "Local", "Written here", "hi")

    def test_list_and_detail_label_imported_records_only(self):
        listing, boards = board_list(self.db)
        self.assertIn("[1] Net [via AXIS, unverified]", listing)
        text, posts = post_list(self.db, boards[0])
        self.assertIn("BOARD: Net [via AXIS, unverified]", text)
        self.assertIn("By Caller [via AXIS, unverified]", text)
        self.assertNotIn("By Local [via", text)
        imported = post_detail(posts[0])
        self.assertIn("POST // IMPORTED COPY", imported)
        self.assertIn("[UNVERIFIED] [via AXIS, unverified]", imported)
        self.assertIn("Reply to: a post not in this journal", imported)
        self.assertNotIn("LOCAL ARCHIVE", imported)
        local = post_detail(posts[1])
        self.assertIn("POST // LOCAL ARCHIVE", local)
        self.assertNotIn("via", local)
        self.assertIn("Reply to: none", local)

    def test_hostile_origin_is_sanitized(self):
        post = {"title": "t", "author": "a", "id": "e", "parent": None, "body": "b",
                "origin": "\x1b[31max‮is:1:2"}
        text = post_detail(post)
        self.assertNotIn("\x1b", text)
        self.assertNotIn("‮", text)

    def test_label_reaches_a_socket_client(self):
        stop, ready, port = threading.Event(), threading.Event(), []
        thread = threading.Thread(target=serve, args=(self.db,), kwargs={
            "ready": lambda n: (port.append(n), ready.set()), "stop": stop, "width": 80})
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(stop.set)
        self.assertTrue(ready.wait(5))
        with socket.create_connection((HOST, port[0]), timeout=5) as conn:
            conn.sendall(b"1\n1\n1\n0\n0\n0\n0\n")
            data = b""
            while chunk := conn.recv(4096):
                data += chunk
        text = data.decode("utf-8")
        self.assertIn("POST // IMPORTED COPY", text)
        self.assertIn("via AXIS, unverified", text)


if __name__ == "__main__":
    unittest.main()
