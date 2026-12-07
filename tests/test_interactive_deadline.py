"""Exercise failure paths without wall-clock sleeps."""
import unittest
from unittest.mock import Mock, patch
from radnet.session_guard import SessionGuard
from radnet.interactive_doorbell import handle_session, serve


class InteractiveDeadlineTests(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.guard = SessionGuard(15, 30, clock=lambda: self.now)
        self.sock = Mock()
        patcher = patch("radnet.interactive_doorbell.SessionGuard", return_value=self.guard)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_slow_input_expires_without_dispatch(self):
        def recv(size):
            self.now += 10
            return b"2"
        self.sock.recv.side_effect = recv
        with patch("radnet.interactive_doorbell.page") as page:
            handle_session(self.sock, "unused")
            page.assert_not_called()
        self.assertEqual(self.sock.recv.call_count, 3)
        self.assertEqual(self.sock.sendall.call_count, 1)

    def test_terminator_at_deadline_not_dispatched(self):
        def recv(size):
            self.now += 15
            return b"2" if self.now == 15 else b"\n"
        self.sock.recv.side_effect = recv
        with patch("radnet.interactive_doorbell.page") as page:
            handle_session(self.sock, "unused")
            page.assert_not_called()

    def test_deadline_spans_multiple_selections(self):
        chunks = iter([b"2", b"\n", b"2", b"\n"])
        def recv(size):
            self.now += 8
            return next(chunks)
        self.sock.recv.side_effect = recv
        with patch("radnet.interactive_doorbell.page", return_value="status") as page:
            handle_session(self.sock, "unused")
            page.assert_called_once()

    def test_oversized_drain_obeys_deadline(self):
        def recv(size):
            self.now += 0.1 if size == 1 else 12
            return b"x" * size
        self.sock.recv.side_effect = recv
        with patch("radnet.interactive_doorbell.page") as page:
            handle_session(self.sock, "unused")
            page.assert_not_called()
        self.assertLess(self.sock.recv.call_count, 82)
        self.assertEqual(self.sock.sendall.call_count, 1)

    def test_expensive_page_result_not_sent_after_deadline(self):
        self.sock.recv.side_effect = [b"2", b"\n"]
        def page(*args, **kwargs):
            self.now = 31
            return "late result"
        with patch("radnet.interactive_doorbell.page", side_effect=page):
            handle_session(self.sock, "unused")
        self.assertEqual(self.sock.sendall.call_count, 1)

    def test_initial_send_failure_is_contained(self):
        self.sock.sendall.side_effect = BrokenPipeError()
        handle_session(self.sock, "unused")
        self.sock.recv.assert_not_called()

    def test_incomplete_input_never_dispatches(self):
        self.sock.recv.side_effect = [b"2", b""]
        with patch("radnet.interactive_doorbell.page") as page:
            handle_session(self.sock, "unused")
            page.assert_not_called()

    def test_invalid_input_never_dispatches(self):
        self.sock.recv.side_effect = [b"\xff", b"\n"]
        with patch("radnet.interactive_doorbell.page") as page:
            handle_session(self.sock, "unused")
            page.assert_not_called()
        self.assertIn(b"Invalid encoding", self.sock.sendall.call_args.args[0])

    def test_receive_failure_is_contained(self):
        self.sock.recv.side_effect = ConnectionResetError()
        handle_session(self.sock, "unused")
        self.assertEqual(self.sock.sendall.call_count, 1)


class ConfigurationTests(unittest.TestCase):
    def test_invalid_lifetime_rejected_before_bind(self):
        with patch("radnet.interactive_doorbell.socket.socket") as socket:
            with self.assertRaises(ValueError):
                serve("unused", lifetime=0)
            socket.assert_not_called()
