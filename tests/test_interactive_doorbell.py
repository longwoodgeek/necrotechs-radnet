"""Tests for isolated interactive loopback preview."""
import socket
import tempfile
import threading
import unittest
from pathlib import Path

from radnet.interactive_doorbell import serve, HOST


class InteractiveDoorbellTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / "absent.sqlite3")
        self.stop = threading.Event()
        ready = threading.Event()
        self.port = None

        def announce(port):
            self.port = port
            ready.set()

        self.thread = threading.Thread(target=serve, args=(self.db,),
                                       kwargs={"ready": announce, "stop": self.stop}, daemon=True)
        self.thread.start()
        self.addCleanup(self.stop.set)
        self.addCleanup(self.thread.join, 2)
        self.assertTrue(ready.wait(2))

    def connect(self):
        s = socket.create_connection((HOST, self.port), timeout=2)
        s.settimeout(2)
        self.addCleanup(s.close)
        self.welcome = s.recv(4096); self.assertIn(b"READ ONLY", self.welcome)
        return s

    def receive_all(self, s):
        chunks = []
        while True:
            chunk = s.recv(4096)
            if not chunk:
                break
            chunks.append(chunk)
        return b"".join(chunks).decode()

    def test_multiple_selections_same_connection(self):
        s = self.connect()
        s.sendall(b"2\n7\n0\n0\n")
        s.shutdown(socket.SHUT_WR)
        text = self.receive_all(s)
        self.assertIn("STATION STATUS", text)
        self.assertIn("CAPABILITY REGISTRY", text)
        self.assertIn("Disconnected.", text)
        self.assertFalse(Path(self.db).exists())

    def test_remote_capability_output_uses_compact_width(self):
        s = self.connect()
        s.sendall(b"7\n0\n0\n")
        s.shutdown(socket.SHUT_WR)
        text = self.receive_all(s)
        self.assertIn("CAPABILITY REGISTRY", text)
        self.assertTrue(all(len(line) <= 36 for line in text.splitlines()))
        self.assertIn("NOT LIVE-VERIFIED", text)

    def test_read_only_board_post_navigation(self):
        from radnet.boards import Boards
        service = Boards(self.db)
        board_id = service.create_board("General", "SysOp")
        service.post(board_id, "Longwood", "First Transmission", "The network remembers")
        s = self.connect()
        s.sendall(b"1\n1\n1\n0\n0\n0\n0\n")
        s.shutdown(socket.SHUT_WR)
        text = self.receive_all(s)
        self.assertIn("MESSAGE BOARDS // LOCAL", text)
        self.assertIn("BOARD: General", text)
        self.assertIn("First Transmission", text)
        self.assertIn("The network remembers", text)
        self.assertIn("Returned to main menu.", text)
        self.assertIn("Disconnected.", text)
        self.assertTrue(all(len(line) <= 36 for line in text.splitlines()))
        self.assertEqual(len(service.messages(board_id)), 1)

    def test_nested_evidence_and_back_navigation(self):
        s = self.connect()
        s.sendall(b"7\n1\n0\n0\n0\n")
        s.shutdown(socket.SHUT_WR)
        text = self.receive_all(s)
        self.assertIn("CAPABILITY EVIDENCE", text)
        self.assertIn("No evidence recorded.", text)
        self.assertGreaterEqual(text.count("CAPABILITY REGISTRY"), 2)
        self.assertIn("Returned to main menu.", text)
        self.assertIn("Disconnected.", text)

    def test_nested_navigation_has_single_prompt_per_screen(self):
        s = self.connect()
        s.sendall(b"7\n1\n0\n0\n0\n")
        s.shutdown(socket.SHUT_WR)
        text = self.receive_all(s)
        self.assertNotIn("[1] VIEW CAPABILITY EVIDENCE", text)
        self.assertEqual(text.count("[1] EVIDENCE  [0] RETURN"), 2)
        self.assertEqual(text.count("[0] RETURN TO REGISTRY"), 1)
        self.assertNotIn("> > ", text)
        self.assertIn("Disconnected.", text)

    def test_registry_zero_returns_not_disconnects(self):
        s = self.connect()
        s.sendall(b"7\n0\n2\n0\n")
        s.shutdown(socket.SHUT_WR)
        text = self.receive_all(s)
        self.assertIn("Returned to main menu.", text)
        self.assertIn("STATION STATUS", text)
        self.assertIn("Disconnected.", text)

    def test_main_menu_prompt_not_duplicated(self):
        s = self.connect()
        s.sendall(b"0\n")
        s.shutdown(socket.SHUT_WR)
        text = self.receive_all(s)
        self.assertEqual((self.welcome.decode() + text).count("[0] DISCONNECT"), 1)
        self.assertIn("Disconnected.", text)

    def test_interactive_timeout_is_independent(self):
        from radnet.doorbell import TIMEOUT
        from radnet.interactive_doorbell import INTERACTIVE_TIMEOUT
        self.assertEqual(TIMEOUT, 15.0)
        self.assertEqual(INTERACTIVE_TIMEOUT, 300.0)

    def test_shell_looking_input_is_data(self):
        s = self.connect()
        s.sendall(b"$(id)\n0\n")
        s.shutdown(socket.SHUT_WR)
        self.assertIn("No commands executed", self.receive_all(s))

    def test_oversized_selection_disconnects(self):
        s = self.connect()
        s.sendall(b"X" * 100 + b"\n")
        s.shutdown(socket.SHUT_WR)
        self.assertIn("Input too long", self.receive_all(s))

    def test_eof_ends_session(self):
        s = self.connect()
        s.shutdown(socket.SHUT_WR)
        self.assertEqual(self.receive_all(s), "")


if __name__ == "__main__":
    unittest.main()
