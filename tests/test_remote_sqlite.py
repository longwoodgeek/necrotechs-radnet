"""Remote SQLite budgets: real execution, locks, failure recovery and routing."""
import sqlite3
import socket
import tempfile
import time
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from radnet.boards import Boards, BoardError
from radnet.captains_log import CaptainsLog, LogError
from radnet.core import canonical, event_id
from radnet.terminal import (SessionPolicy, read_events, station_status,
                             interactive_boards, interactive_log)
from radnet.remote_boards import board_list, post_list
from radnet.remote_log import entries, revisions


class RemoteSQLiteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'journal.sqlite3'
        self.board = Boards(self.path).create_board('Board', 'SysOp')
        self.root = CaptainsLog(self.path).create('SysOp', 'Log', 'Body')

    def connection(self, **kwargs):
        from radnet.sqlite_read import read_connection
        return read_connection(self.path, **kwargs)

    def test_expensive_sql_is_interrupted_and_connection_closed(self):
        with patch('radnet.sqlite_read.MAX_VM_STEPS', 2000):
            with self.assertRaises(sqlite3.OperationalError):
                with self.connection(remote=True) as db:
                    db.execute('WITH RECURSIVE n(x) AS (VALUES(1) UNION ALL '
                               'SELECT x+1 FROM n WHERE x<100000) SELECT sum(x) FROM n').fetchone()
        with self.assertRaises(sqlite3.ProgrammingError):
            db.execute('SELECT 1')
        with self.connection(remote=True) as fresh:
            self.assertEqual(fresh.execute('SELECT count(*) FROM events').fetchone(), (2,))
            self.assertEqual(fresh.execute('PRAGMA integrity_check').fetchone(), ('ok',))

    def test_budget_is_cumulative_across_statements(self):
        with patch('radnet.sqlite_read.MAX_VM_STEPS', 2000):
            with self.assertRaises(sqlite3.OperationalError):
                with self.connection(remote=True) as db:
                    for _ in range(2000):
                        db.execute('SELECT count(*) FROM events').fetchone()

    def test_budget_applies_during_cursor_fetch(self):
        with patch('radnet.sqlite_read.MAX_VM_STEPS', 2000):
            with self.assertRaises(sqlite3.OperationalError):
                with self.connection(remote=True) as db:
                    cursor = db.execute('WITH RECURSIVE n(x) AS (VALUES(1) UNION ALL '
                                        'SELECT x+1 FROM n WHERE x<10000) SELECT x FROM n')
                    self.assertEqual(cursor.fetchone(), (1,))
                    list(cursor)

    def test_elapsed_budget_interrupts_sql(self):
        with patch('radnet.sqlite_read.monotonic', side_effect=[0.0] + [3.0] * 20):
            with self.assertRaises(sqlite3.OperationalError):
                with self.connection(remote=True) as db:
                    db.execute('WITH RECURSIVE n(x) AS (VALUES(1) UNION ALL '
                               'SELECT x+1 FROM n WHERE x<10000) SELECT sum(x) FROM n').fetchone()

    def test_elapsed_budget_checked_even_for_short_query(self):
        with patch('radnet.sqlite_read.monotonic', side_effect=[0.0, 3.0]):
            with self.assertRaises(sqlite3.OperationalError):
                with self.connection(remote=True) as db:
                    db.execute('SELECT 1').fetchone()

    def test_remote_reader_is_readonly_and_local_timeout_unchanged(self):
        with self.connection(remote=True) as db:
            with self.assertRaises(sqlite3.OperationalError):
                db.execute('DELETE FROM events')
        with self.connection() as db:
            self.assertEqual(db.execute('PRAGMA busy_timeout').fetchone(), (5000,))
            self.assertEqual(db.execute('SELECT count(*) FROM events').fetchone(), (2,))

    def test_missing_remote_reader_does_not_create_database(self):
        from radnet.sqlite_read import read_connection
        missing = self.path.parent / 'missing.sqlite3'
        with self.assertRaises(sqlite3.OperationalError):
            with read_connection(missing, remote=True):
                pass
        self.assertFalse(missing.exists())

    def test_all_remote_readers_bound_lock_wait_and_recover(self):
        # Rollback journal EXCLUSIVE lock blocks readers (WAL writers do not).
        lock = sqlite3.connect(self.path)
        self.addCleanup(lock.close)
        lock.execute('PRAGMA journal_mode=DELETE')
        before = self.path.read_bytes()
        lock.execute('BEGIN EXCLUSIVE')
        readers = [
            lambda: board_list(self.path),
            lambda: post_list(self.path, {'id': self.board, 'title': 'Board'}),
            lambda: entries(self.path),
            lambda: revisions(self.path, self.root),
            lambda: read_events(self.path, remote=True),
            lambda: station_status(self.path, SessionPolicy(remote=True)),
            lambda: self.remote_console(interactive_boards, ['0']),
            lambda: self.remote_console(interactive_log, ['1', '0']),
        ]
        try:
            for read in readers:
                with self.subTest(reader=readers.index(read)):
                    started = time.monotonic()
                    result = read()
                    self.assertLess(time.monotonic() - started, 1.5)
                    self.assertIn('unavailable', str(result).lower())
        finally:
            lock.rollback()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(len(board_list(self.path)[1]), 1)
        self.assertEqual(len(entries(self.path)[1]), 1)
        self.assertIn('checks passed', station_status(self.path, SessionPolicy(remote=True)))

    def remote_console(self, function, choices):
        answers = iter(choices)
        output = []
        function(self.path, lambda _: next(answers), output.append,
                 policy=SessionPolicy(remote=True))
        return '\n'.join(output)

    def test_remote_projection_budget_failures_return_no_partial_records(self):
        # Many small valid events force iteration after execute(), not just preparation.
        with closing(sqlite3.connect(self.path)) as db, db:
            rows = []
            for i in range(3, 1003):
                event = dict(schema=1, kind='message.create', author='SysOp',
                             body='Body', parents=[], local_seq=i)
                rows.append((event_id(event), canonical(event), i))
            db.executemany('INSERT INTO events VALUES(?,?,?)', rows)
        before = self.path.read_bytes()
        with patch('radnet.sqlite_read.MAX_VM_STEPS', 1000):
            for call in (lambda: board_list(self.path),
                         lambda: post_list(self.path, {'id': self.board, 'title': 'Board'}),
                         lambda: entries(self.path),
                         lambda: revisions(self.path, self.root)):
                body, records = call()
                self.assertEqual(records, [])
                self.assertIn('unavailable', body.lower())
            self.assertIn('unavailable', station_status(self.path, SessionPolicy(remote=True)).lower())
            self.assertIn('unavailable', self.remote_console(interactive_boards, ['0']).lower())
            self.assertIn('unavailable', self.remote_console(interactive_log, ['4', 'Body', '0']).lower())
        self.assertEqual(self.path.read_bytes(), before)

    def test_remote_log_search_and_board_pagination_use_budget(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('ALTER TABLE events RENAME TO saved_events')
            db.execute('CREATE VIEW events AS WITH RECURSIVE n(x) AS '
                       '(VALUES(1) UNION ALL SELECT x+1 FROM n WHERE x<10000) '
                       'SELECT s.* FROM saved_events s, n ORDER BY x DESC')
        with patch('radnet.sqlite_read.MAX_VM_STEPS', 1000):
            for call, error in ((lambda: Boards(self.path, remote=True).messages(self.board), BoardError),
                                (lambda: CaptainsLog(self.path, remote=True).search('Body'), LogError)):
                with self.assertRaises(error):
                    call()
            events, error = read_events(self.path, limit=1000, remote=True)
            self.assertEqual(events, [])
            self.assertIn('unavailable', error.lower())

    def test_local_reads_ignore_remote_budget(self):
        with patch('radnet.sqlite_read.MAX_VM_STEPS', 0), patch('radnet.sqlite_read.QUERY_SECONDS', 0):
            self.assertEqual(len(Boards(self.path).boards()), 1)
            self.assertEqual(len(CaptainsLog(self.path).browse()), 1)
            self.assertEqual(len(read_events(self.path)[0]), 2)
            self.assertIn('checks passed', station_status(self.path))

    def test_doorbell_handlers_route_sqlite_reads_through_budget(self):
        from radnet.doorbell import handle_client
        from radnet.interactive_doorbell import handle_session
        with closing(sqlite3.connect(self.path)) as lock:
            lock.execute('PRAGMA journal_mode=DELETE')
            lock.execute('BEGIN EXCLUSIVE')
            for handler, command in ((handle_client, b'1\n'), (handle_client, b'2\n'),
                                     (handle_session, b'2\n0\n')):
                with self.subTest(handler=handler.__name__, command=command):
                    client, server = socket.socketpair()
                    with client, server:
                        client.settimeout(2)
                        client.sendall(command)
                        started = time.monotonic()
                        handler(server, self.path)
                        self.assertLess(time.monotonic() - started, 1.5)
                        server.shutdown(socket.SHUT_WR)
                        response = bytearray()
                        while chunk := client.recv(8192):
                            response.extend(chunk)
                        self.assertIn(b'unavailable', response.lower())

    def test_telnet_handler_routes_status_and_boards_through_budget(self):
        from radnet.telnet import RadnetServer, SessionHandler
        with closing(sqlite3.connect(self.path)) as lock:
            lock.execute('PRAGMA journal_mode=DELETE')
            lock.execute('BEGIN EXCLUSIVE')
            with RadnetServer(('127.0.0.1', 0), self.path, settle=0, ansi=False,
                              log=lambda _: None) as configuration:
                client, server = socket.socketpair()
                with client, server:
                    client.settimeout(2)
                    client.sendall(b'2\n1\n0\n')
                    started = time.monotonic()
                    SessionHandler(server, ('127.0.0.1', 1), configuration)
                    self.assertLess(time.monotonic() - started, 2)
                    server.shutdown(socket.SHUT_WR)
                    response = bytearray()
                    while chunk := client.recv(8192):
                        response.extend(chunk)
                    self.assertIn(b'Journal unavailable', response)
                    self.assertIn(b'Board operation rejected', response)
                    self.assertIn(b'Disconnecting', response)


if __name__ == '__main__':
    unittest.main()
