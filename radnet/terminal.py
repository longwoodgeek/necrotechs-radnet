"""Local RadNet BBS prototype with development posting. No accounts or shell execution.

This module opens no sockets. The optional listener in telnet.py drives the same
menus over TCP with a SessionPolicy that limits what a remote session may do."""
from dataclasses import dataclass
from pathlib import Path
import sqlite3
import sys
import unicodedata
from .colors import colorize_status
from .version import VERSION
from .text_policy import display_text, RAW_FIELD_LIMIT, UNSAFE_CATEGORIES
from .sqlite_read import ReadBudgetExceeded, read_connection

BANNER = """+----------------------------------------------+
|          N E C R O T E C H S                 |
|                 R A D N E T                  |
|           THE NETWORK REMEMBERS              |
+----------------------------------------------+"""

MENU = """[1] MESSAGE BOARDS       [2] STATION STATUS
[3] CAPTAIN'S LOG        [4] COMMUNITY RESOURCES
[5] NETWORK DIRECTORY    [6] EMERGENCY INFORMATION\n[7] CAPABILITY REGISTRY
[0] DISCONNECT"""

# ANSI is optional; plain mode remains readable on minimal terminals.
GREEN = "\x1b[32m"
RESET = "\x1b[0m"


@dataclass
class SessionPolicy:
    """What one terminal session may do. The local console keeps every feature."""
    remote: bool = False
    allow_posting: bool = True
    allow_export: bool = True
    link: object = None   # callable returning the modem link report dict, or None

    @property
    def can_post(self):
        # REC-019: no authenticated remote session exists yet.
        return not self.remote and self.allow_posting

    @property
    def can_export(self):
        return not self.remote and self.allow_export


LOCAL = SessionPolicy()
POSTING_DISABLED = "Posting is disabled on this connection (read-only listener)."


def paint(message, ansi=False):
    if callable(ansi):
        ansi = ansi()
    return f"{GREEN}{message}{RESET}" if ansi else message


def origin_label(origin):
    """Short display label for an imported record's origin network."""
    if not origin:
        return ""
    network = safe_text(str(origin).split(":", 1)[0], 16).upper()
    return f" [via {network}, unverified]"


def safe_text(value, limit=180):
    return display_text(value, limit)



def read_events(db_path, limit=20, *, remote=False):
    """Read a pre-existing journal without creating or modifying it."""
    path = Path(db_path)
    if not path.is_file():
        return [], "No local journal found. Nothing has been created."
    try:
        with read_connection(path, remote=remote) as db:
            rows = db.execute(
                "SELECT id, envelope FROM events ORDER BY received_seq DESC LIMIT ?",
                (limit,),
            ).fetchall()
        import json
        events = [(eid, json.loads(envelope)) for eid, envelope in rows]
        if any(not isinstance(event, dict) for _, event in events):
            return [], "Journal degraded: invalid event envelope."
        return events, None
    except (sqlite3.Error, OSError, ValueError, TypeError, RecursionError) as exc:
        return [], f"Journal unavailable ({type(exc).__name__})."


def station_status(db_path, policy=None, *, remote_read=False):
    from .station import load, StationError
    policy = policy or LOCAL
    from .core import damaged_events, DEGRADED_NOTICE, JournalError
    error = "No local journal found. Nothing has been created."
    journal_status = ""
    if Path(db_path).is_file():
        try:
            with read_connection(db_path, remote=policy.remote or remote_read) as db:
                if damaged_events(db):
                    error = DEGRADED_NOTICE
                else:
                    error = None
                    journal_status = ("Journal: readable; stored event hash and structure checks passed "
                                      "(records not listed here; authenticity not verified)")
        except ReadBudgetExceeded:
            error = "Journal unavailable for full remote inspection. Read limit reached. Integrity unverified."
        except JournalError:
            error = "Journal schema unrecognized; writes disabled. Preserve the original for review."
        except (sqlite3.Error, OSError):
            error = "Journal unavailable; inspect storage before writing."
    identity_path = Path(db_path).parent / "radnet-station.json"
    identification = "NOT CONFIGURED"
    try:
        identity = load(identity_path, remote=policy.remote or remote_read)
        if identity is None:
            station_lines = ["Station identity: NOT CONFIGURED"]
        else:
            identification = "PRESENT (LOCAL / UNVERIFIED)"
            station_lines = [f"Station: {safe_text(identity['label'], 64)} [LOCAL CONFIGURATION ONLY]",
                             f"Station ID: {identity['station_id']}"]
    except StationError:
        identification = "INVALID / UNREADABLE"
        station_lines = ["Station identity: INVALID / UNREADABLE"]
    if policy.remote:
        from .telnet import describe_caller, describe_link
        link = policy.link() if callable(policy.link) else None
        transport = ["Transport: TCP/TELNET SESSION (this connection only; no federation)",
                     "Caller: " + describe_caller(link),
                     describe_link(link)]
        mode = ("Mode: LOCAL DEVELOPMENT / REMOTE SESSION / "
                + ("POSTING ENABLED" if policy.can_post else "READ-ONLY"))
    else:
        transport = ["Transport: NOT CONNECTED"]
        mode = "Mode: LOCAL DEVELOPMENT / LOCAL POSTING ENABLED"
    return "\n".join([
        f"NECROTECHS RADNET // STATION STATUS v{VERSION}",
        *station_lines,
        "IDENTIFICATION: " + identification,
        "DRINKING PRIVILEGES: DENIED (station policy: no beverages near hardware)",
        "NETWORK CONNECTIVITY: NOT VERIFIED",
        mode,
        *transport,
        "Identity: LOCAL / UNVERIFIED",
        "Federation: NOT IMPLEMENTED",
        "Emergency dispatch: NOT AVAILABLE",
        error or journal_status,
        "THE NETWORK REMEMBERS",
    ])


def message_boards(db_path, policy=None, *, remote_read=False):
    events, error = read_events(db_path, remote=remote_read or bool(policy and policy.remote))
    if error:
        return "MESSAGE BOARDS\n" + error
    messages = [(eid, item) for eid, item in events if item.get("kind") == "message.create"]
    if not messages:
        return "MESSAGE BOARDS\nNo local messages yet."
    lines = ["MESSAGE BOARDS — RECENT LOCAL EVENTS (UNVERIFIED AUTHORS)"]
    for eid, item in messages:
        author = safe_text(item.get("author", "unknown"), 32)
        body = safe_text(item.get("body", ""), 180)
        lines.append(f"[{safe_text(item.get('local_seq', '?'), 24)}] {author}: {body}")
        lines.append(f"    event {safe_text(eid, 16)}...")
    return "\n".join(lines)


def page(choice, db_path, policy=None, *, remote_read=False):
    if choice == "1":
        return message_boards(db_path, policy, remote_read=remote_read)
    if choice == "2":
        return station_status(db_path, policy, remote_read=remote_read)
    if choice == "3":
        return "CAPTAIN'S LOG\nLocal append-only archive; select 3 in the interactive terminal."
    if choice == "4":
        return "COMMUNITY RESOURCES\nComing soon. No external resources have been verified."
    if choice == "5":
        return "NETWORK DIRECTORY\nNot connected. No peers or routes are being discovered."
    if choice == "7":
        from .capability_screen import dashboard
        if policy is not None and policy.remote:
            link = policy.link() if callable(policy.link) else None
            return dashboard(db_path, remote=True, link=link)
        return dashboard(db_path, remote_read=remote_read)
    if choice == "6":
        return ("EMERGENCY INFORMATION\n"
                "PROTOTYPE ONLY — NOT AN EMERGENCY SERVICE.\n"
                "This terminal cannot request, confirm, or dispatch assistance.\n"
                "For immediate danger, use your local emergency services.")
    return "Unknown command. Choose 0 through 7."



def interactive_boards(db_path, input_fn, output_fn, ansi=False, policy=None):
    """Local development board browser and posting console."""
    from .boards import Boards, BoardError
    policy = policy or LOCAL
    service = Boards(db_path, remote=policy.remote)

    def saved_page(board_id, eid, current_page):
        try:
            return service.page_for_event(board_id, eid)
        except BoardError as exc:
            # The write already committed. Do not report it as a failed post.
            output_fn(f"Post saved; navigation unavailable: {safe_text(exc)}")
            return current_page

    if policy.remote:
        output_fn("BOARD CONSOLE // AUTHORS UNVERIFIED // NO FEDERATION"
                  + ("" if policy.can_post else " // READ-ONLY"))
    else:
        output_fn("LOCAL BOARD CONSOLE // AUTHORS UNVERIFIED // NO NETWORK")
    while True:
        try:
            boards = service.boards()
            output_fn("\nBOARDS:")
            for number, board in enumerate(boards, 1):
                output_fn(f"[{number}] {safe_text(board['title'], 100)}{origin_label(board.get('origin'))}")
            output_fn("[N] New board  [0] Return")
            choice = input_fn("BOARD:// > ").strip().lower()
            if choice == "0":
                return
            if choice == "n":
                if not policy.can_post:
                    output_fn(POSTING_DISABLED)
                    continue
                author = input_fn("Author (unverified): ")
                title = input_fn("New board title: ")
                eid = service.create_board(title, author)
                output_fn(f"Board created: {eid[:16]}...")
                continue
            if not choice.isdecimal() or not 1 <= int(choice) <= len(boards):
                output_fn("Unknown selection.")
                continue
            selected = boards[int(choice) - 1]
            page_num = 1
            while True:
                items = service.messages(selected["id"], page_num)
                output_fn(f"\n{safe_text(selected['title'])} // PAGE {page_num}")
                for number, item in enumerate(items, 1):
                    output_fn(f"[{number}] {safe_text(item['title'], 100)} — {safe_text(item['author'], 32)}")
                output_fn("[N] New post  [>] Next  [<] Previous  [0] Boards")
                command = input_fn("POSTS:// > ").strip().lower()
                if command == "0":
                    break
                if command == ">" and len(items) == 10:
                    page_num += 1
                elif command == "<" and page_num > 1:
                    page_num -= 1
                elif command == "n" and not policy.can_post:
                    output_fn(POSTING_DISABLED)
                elif command == "n":
                    author = input_fn("Author (unverified): ")
                    title = input_fn("Title: ")
                    body = input_fn("Message (one line, max 4000 chars): ")
                    eid = service.post(selected["id"], author, title, body)
                    output_fn(f"Posted locally: {eid[:16]}...")
                    page_num = saved_page(selected["id"], eid, page_num)
                elif command.isdecimal() and 1 <= int(command) <= len(items):
                    item = items[int(command) - 1]
                    output_fn(f"\n{safe_text(item['title'], 100)}")
                    output_fn(f"By {safe_text(item['author'], 32)} [UNVERIFIED]{origin_label(item.get('origin'))}")
                    if item.get("parent_missing"):
                        output_fn("(A reply to a message this station has not received.)")
                    output_fn(safe_text(item["body"], 4000))
                    if policy.can_post and input_fn("Reply? [y/N] ").strip().lower() == "y":
                        author = input_fn("Author (unverified): ")
                        body = input_fn("Reply (one line): ")
                        eid = service.post(selected["id"], author, "Re: " + safe_text(item["title"], 95), body, parent=item["id"])
                        output_fn("Reply saved locally.")
                        page_num = saved_page(selected["id"], eid, page_num)
                else:
                    output_fn("Unknown selection.")
        except (EOFError, KeyboardInterrupt):
            output_fn("\nBoard console closed.")
            return
        except BoardError as exc:
            output_fn(f"Board operation rejected: {exc}")
            if policy.remote:
                return  # Avoid an automatic query/rejection loop without caller input.

def display_log(record, output_fn):
    """Sanitize all archive text at the display boundary, including metadata."""
    data = record['data']
    receipt = data['receipt']
    lines = [
        'Original' if record['envelope']['kind'] == 'log.create' else 'Correction',
        f"Entry ID: {record['entry_id']}", f"Event ID: {record['id']}",
        f"Local receipt sequence: {record['received_seq']} (local ordering only)",
        f"Title: {data['title']}", f"Operator: {record['envelope']['author']} [UNVERIFIED]",
        data['body'], f"Claimed operator time: {data['claimed_time'] or 'not supplied'}",
        f"Claimed source: {data['time_source']}", f"Uncertainty: {data['uncertainty']}",
        f"Receipt clock: {receipt['time']} / {receipt['source']}",
        f"Receipt uncertainty: {receipt['uncertainty']}", f"Provenance: {data['provenance']}",
        f"Correction reason: {data.get('reason') or 'none'}",
    ]
    for line in lines:
        output_fn(safe_text(line, 4100))


def interactive_log(db_path, input_fn, output_fn, policy=None):
    from .captains_log import CaptainsLog, LogError
    policy = policy or LOCAL
    service = CaptainsLog(db_path, remote=policy.remote)

    def ask(prompt, limit, *, normalize=False):
        value = input_fn(prompt)
        if len(value) > RAW_FIELD_LIMIT:
            raise LogError('Input exceeds raw field limit')
        if normalize and any(unicodedata.category(ch) in UNSAFE_CATEGORIES and ch not in '\n\t' for ch in value):
            raise LogError('Input contains control characters')
        if len(value.strip() if normalize else value) > limit:
            raise LogError(f'Input exceeds {limit} characters')
        return value

    def fields():
        author = ask('Operator label (unverified, max 32): ', 32, normalize=True)
        title = ask('Title (max 100): ', 100, normalize=True)
        body = ask('Entry (one line, max 4000): ', 4000, normalize=True)
        claimed = ask('Claimed time (ISO 8601 with offset; blank = none): ', 64, normalize=True).strip()
        source = ask('Claimed time source (blank = not supplied): ', 200, normalize=True).strip()
        uncertainty = ask('Claimed time uncertainty (blank = unknown): ', 200, normalize=True).strip()
        return author, title, body, dict(claimed_time=claimed or None,
                                        time_source=source or 'not supplied',
                                        uncertainty=uncertainty or 'unknown')

    def pages(fetch):
        number = 1
        while True:
            items = fetch(number)
            output_fn(f'PAGE {number} // receipt order, not proof of occurrence time')
            if not items:
                output_fn('No matching log records.')
            for item in items:
                display_log(item, output_fn)
            command = ask('[>] Next [<] Previous [0] Return: ', 1).strip()
            if command == '0':
                return
            if command == '>' and len(items) == 10 and number < 10000:
                number += 1
            elif command == '<' and number > 1:
                number -= 1

    output_fn("CAPTAIN'S LOG // LOCAL ONLY // OPERATORS AND CLOCKS UNVERIFIED")
    output_fn('Corrections retain originals. Hashes are not signatures. No network.')
    while True:
        output_fn('[1] Browse [2] Create [3] History [4] Search all revisions [5] Export [6] Correct [0] Return')
        try:
            choice = ask('LOG:// > ', 1).strip()
            if choice == '0':
                return
            if choice == '1':
                pages(service.browse)
            elif choice in ('2', '6') and not policy.can_post:
                output_fn(POSTING_DISABLED)
            elif choice == '5' and not policy.can_export:
                output_fn('Export is disabled on remote connections.')
            elif choice == '2':
                author, title, body, metadata = fields()
                eid = service.create(author, title, body, **metadata)
                output_fn(f'Entry saved: {eid}')
            elif choice == '3':
                root = ask('Original entry ID (64 characters): ', 64).strip()
                pages(lambda number: service.history(root, number))
            elif choice == '4':
                query = ask('Search text (max 200): ', 200)
                pages(lambda number: service.search(query, number))
            elif choice == '5':
                target = ask('New export filename (never overwrites, max 1024): ', 1024)
                if not target.strip() or any(unicodedata.category(ch).startswith('C') for ch in target):
                    raise LogError('Invalid export filename')
                service.export(target)
                output_fn('Archive exported; journal retained.')
            elif choice == '6':
                root = ask('Original entry ID: ', 64).strip()
                previous = ask('Latest event ID from history (stale corrections rejected): ', 64).strip()
                author, title, body, metadata = fields()
                reason = ask('Correction reason (max 500): ', 500)
                eid = service.correct(root, previous, author, title, body, reason, **metadata)
                output_fn(f'Correction saved: {eid}')
            else:
                output_fn('Unknown selection.')
        except (EOFError, KeyboardInterrupt):
            output_fn('\nLog console closed.')
            return
        except LogError as exc:
            output_fn(f'Log operation rejected: {safe_text(exc)}')


def run(db_path, *, ansi=False, input_fn=input, output_fn=print, policy=None):
    """Run an interactive session; never executes OS commands."""
    policy = policy or LOCAL
    output_fn(paint(BANNER, ansi))
    if policy.remote:
        output_fn(f"RADNET BBS v{VERSION} // REMOTE SESSION // "
                  + ("POSTING ENABLED" if policy.can_post else "READ-ONLY"))
    else:
        output_fn(f"RADNET BBS v{VERSION} // LOCAL DEVELOPMENT // LOCAL POSTING ENABLED")
    output_fn("AUTHORS UNVERIFIED // No authentication or authorization.")
    if policy.remote:
        output_fn("This system is experimental. No federation or emergency dispatch.")
    else:
        output_fn("This system is experimental. No network or emergency dispatch.")
    while True:
        output_fn("")
        output_fn(paint(MENU, ansi))
        try:
            choice = input_fn("RADNET:// SELECT > ").strip()
        except (EOFError, KeyboardInterrupt):
            output_fn("\nConnection closed.")
            return
        if choice == "0":
            output_fn("Disconnecting. THE NETWORK REMEMBERS.")
            return
        from .easter_eggs import is_marshmello, goose_message
        if is_marshmello(choice):
            output_fn(paint(goose_message(), ansi))
            continue
        output_fn("")
        if choice == "1":
            interactive_boards(db_path, input_fn, output_fn, ansi, policy)
        elif choice == "3":
            interactive_log(db_path, input_fn, output_fn, policy)
        elif choice == "7":
            from .capability_screen import evidence_listing
            output_fn(page(choice, db_path, policy))
            try:
                selection = input_fn("CAPABILITY:// > ").strip()
            except (EOFError, KeyboardInterrupt):
                output_fn("\nCapability console closed.")
                return
            if selection == "1":
                output_fn(evidence_listing(db_path, remote=policy.remote))
        else:
            output_fn(colorize_status(page(choice, db_path, policy), ansi=ansi) if choice == "2" else paint(page(choice, db_path, policy), ansi))


if __name__ == "__main__":
    run("radnet-dev.sqlite3", ansi=sys.stdout.isatty())
