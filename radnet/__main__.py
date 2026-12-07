import argparse
import json
import sqlite3
from .boot import render_boot
from .core import EventStore
from .version import VERSION


def main():
    p = argparse.ArgumentParser(description="RadNet experimental local event journal")
    p.add_argument("--version", action="version", version=f"RadNet {VERSION}")
    p.add_argument("--db", default="radnet-dev.sqlite3", help="local SQLite database")
    sub = p.add_subparsers(dest="command", required=True)
    add = sub.add_parser("post", help="append a local message")
    add.add_argument("author")
    add.add_argument("body")
    add.add_argument("--parent", action="append", default=[])
    sub.add_parser("list", help="list recent events")
    sub.add_parser("verify", help="check content hashes (not signatures)")
    sub.add_parser("boot", help="display the RadNet startup diagnostics")
    terminal = sub.add_parser("terminal", help="run local BBS terminal with local posting")
    terminal.add_argument("--plain", action="store_true", help="disable ANSI colors")
    serve = sub.add_parser("serve", help="opt-in TCP/telnet listener for the terminal (LFD3K-SM modem callers)")
    serve.add_argument("--bind", default="127.0.0.1", help="address to listen on (default 127.0.0.1)")
    serve.add_argument("--port", type=int, default=2323, help="TCP port (default 2323)")
    serve.add_argument("--allow-posting", action="store_true", help="reserved; unavailable until authenticated remote posting is implemented")
    serve.add_argument("--encoding", choices=("utf-8", "cp437", "ascii"), default="utf-8")
    serve.add_argument("--idle-timeout", type=float, default=300.0, help="seconds before an idle session is closed")
    serve.add_argument("--session-timeout", type=float, default=3600.0, help="absolute session lifetime in seconds (5..86400)")
    serve.add_argument("--admission-rate", type=float, default=5.0, help="global connection attempts per second (0.1..100)")
    serve.add_argument("--admission-burst", type=int, default=10, help="global initial burst (1..1000)")
    serve.add_argument("--refusal-interval", type=float, default=60.0, help="refusal summary interval in seconds (1..3600)")
    serve.add_argument("--max-sessions", type=int, default=4, help="concurrent sessions (1..32)")
    serve.add_argument("--plain", action="store_true", help="disable ANSI colors for every session")
    serve.add_argument("--no-modem-link", action="store_true", help="refuse the LFD3K-LINK report (telnet option 90)")
    bridge = sub.add_parser("bridge", help="offline board bundle export/import (AXIS connector)")
    bridge.add_argument("action", choices=("export", "import"))
    bridge.add_argument("file", help="bundle path (export never overwrites)")
    bridge.add_argument("--station", help="station identity file (default: radnet-station.json beside --db)")
    args = p.parse_args()
    if args.command == "bridge":
        from .bridge import BridgeError, export_bundle, import_bundle
        try:
            if args.action == "export":
                result = export_bundle(args.db, args.file, args.station)
            else:
                result = import_bundle(args.db, args.file, args.station)
        except (BridgeError, OSError, UnicodeError) as exc:
            raise SystemExit(f"bridge {args.action} failed: {exc}")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    if args.command == "serve":
        if args.allow_posting:
            p.error("Remote posting requires authentication; --allow-posting is unavailable")
        from .telnet import serve as run_server
        if not 1 <= args.port <= 65535 or not 1 <= args.max_sessions <= 32 or not 5 <= args.idle_timeout <= 86400 or not 5 <= args.session_timeout <= 86400:
            p.error("port 1..65535, max-sessions 1..32, idle-timeout and session-timeout 5..86400")
        if not 0.1 <= args.admission_rate <= 100 or not 1 <= args.admission_burst <= 1000 or not 1 <= args.refusal_interval <= 3600:
            p.error("admission-rate 0.1..100, admission-burst 1..1000, refusal-interval 1..3600")
        run_server(args.db, args.bind, args.port, allow_posting=args.allow_posting,
                   encoding=args.encoding, idle_timeout=args.idle_timeout, lifetime=args.session_timeout,
                   max_sessions=args.max_sessions, ansi=not args.plain,
                   modem_link=not args.no_modem_link, admission_rate=args.admission_rate,
                   admission_burst=args.admission_burst, refusal_interval=args.refusal_interval)
        return
    if args.command == "boot":
        print(render_boot(args.db))
        return
    if args.command == "terminal":
        import sys
        from .terminal import run
        run(args.db, ansi=sys.stdout.isatty() and not args.plain)
        return
    from .core import JournalError
    try:
        # Only post may create a journal; list and verify open an existing one read-only.
        store = EventStore(args.db, readonly=args.command != "post")
    except (JournalError, sqlite3.Error, OSError) as exc:
        raise SystemExit(f"{args.command}: {exc}")
    try:
        if args.command == "post":
            print(store.append("message.create", args.author, args.body, args.parent))
        elif args.command == "list":
            print(json.dumps(store.list(), indent=2, ensure_ascii=True))
        elif args.command == "verify":
            bad = store.verify()
            print("Local stored hash and structure checks (not authenticity): " + ("PASS" if not bad else "FAIL"))
            if bad:
                print("\n".join(bad))
                raise SystemExit(1)
    except JournalError as exc:
        raise SystemExit(str(exc)) from exc
    finally:
        store.close()

if __name__ == "__main__":
    main()
