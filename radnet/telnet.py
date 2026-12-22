"""Opt-in TCP/telnet front end for the local RadNet terminal.

Menus only: a session can never reach an OS shell. Unauthenticated sessions are read-only. Captain's Log export is always disabled
for remote sessions. Nothing is authenticated; caller labels stay unverified.

LFD3K-SM support: the modem can forward radio callers to this listener
(AT+FWD=<name>,<host>,<port>). When it offers telnet option 90 (LFD3K-LINK),
the listener accepts and keeps the modem's link report for display. The report
is modem-reported and unverified, and it is parsed as untrusted input.
"""
import math
import ipaddress
import re
import socket
import socketserver
import sys
import threading
import time
from .session_guard import SessionGuard
from .admission import AdmissionBudget, RefusalSummary

SESSION_TIMEOUT = 3600.0
MAX_PENDING = 8192

IAC, DONT, DO, WONT, WILL, SB, SE = 255, 254, 253, 252, 251, 250, 240
OPT_ECHO, OPT_SGA, OPT_LINK = 1, 3, 90

LINK_MAX = 160          # the modem never sends more; anything longer is dropped whole
LINK_KEYS = ("v", "modem", "kind", "caller", "tier", "bps", "snr", "rssi", "retrains", "lz")
LINK_VALUE = re.compile(r"[A-Za-z0-9._-]{1,32}")
LITE_BELOW_BPS = 7031   # radio tiers slower than about SF9/BW500 get plain text

ENCODINGS = ("utf-8", "cp437", "ascii")


def parse_link_report(payload):
    """Parse an LFD3K-LINK report (v=1). Returns a dict or None. Never raises."""
    if not isinstance(payload, (bytes, bytearray)) or not 0 < len(payload) <= LINK_MAX:
        return None
    if any(b < 32 or b > 126 for b in payload):
        return None
    fields = {}
    for token in payload.decode("ascii").split():
        key, sep, value = token.partition("=")
        if sep and key in LINK_KEYS and key not in fields and LINK_VALUE.fullmatch(value):
            fields[key] = value
    if fields.get("v") != "1" or fields.get("kind") not in ("radio", "wifi"):
        return None
    return fields


def link_bps(link):
    try:
        bps = int(link.get("bps", ""))
    except (TypeError, ValueError):
        return None
    return bps if 0 < bps < 10_000_000 else None


def link_is_slow(link):
    """True for a radio link the modem reports below LITE_BELOW_BPS."""
    if not link or link.get("kind") != "radio":
        return False
    bps = link_bps(link)
    return bps is not None and bps < LITE_BELOW_BPS


def describe_link(link):
    """One display line; every value already matched LINK_VALUE."""
    if not link:
        return "Caller link: no modem report (plain TCP/telnet)"
    parts = [f"kind={link.get('kind')}"]
    for key in ("modem", "tier", "bps", "snr", "rssi", "retrains", "lz"):
        if key in link:
            parts.append(f"{key}={link[key]}")
    return "Caller link (modem-reported, unverified): " + " ".join(parts)


def describe_caller(link):
    """How the caller of this session is connected, in a few words. Only a modem
    report can say radio or Wi-Fi, so those are marked as modem-reported."""
    kind = (link or {}).get("kind")
    if kind not in ("radio", "wifi"):
        return "CONNECTED / TCP"
    parts = ["LORA" if kind == "radio" else "WI-FI MODEM"]
    if kind == "radio":
        if "tier" in link:
            parts.append(link["tier"])
        bps = link_bps(link)
        if bps is not None:
            parts.append(f"{bps} BPS")
    return "CONNECTED / " + " ".join(parts) + " (MODEM-REPORTED)"


class Disconnected(EOFError):
    pass


class TelnetSession:
    """One telnet connection: option negotiation, server-side echo and line input."""

    def __init__(self, sock, *, encoding="utf-8", idle_timeout=300.0, max_line=4096, modem_link=True,
                 on_link=None, lifetime=SESSION_TIMEOUT):
        if encoding not in ENCODINGS:
            raise ValueError("unsupported encoding")
        if type(max_line) is not int or not 1 <= max_line <= MAX_PENDING:
            raise ValueError('Invalid line limit')
        self.guard = SessionGuard(idle_timeout, lifetime)
        self.sock = sock
        self.encoding = encoding
        self.idle_timeout = idle_timeout
        self.max_line = max_line
        self.modem_link = modem_link
        self.link = None
        self.on_link = on_link        # called once, with the first valid link report
        self._state = "data"
        self._verb = 0
        self._sb = bytearray()
        self._sb_overflow = False
        self._answered = set()
        self._pending = bytearray()   # data bytes read before they were asked for
        self._last_cr = False
        self._echo = True

    # -- output -------------------------------------------------------------
    def send_raw(self, data):
        try:
            self.guard.sendall(self.sock, bytes(data))
        except OSError as exc:
            raise Disconnected() from exc

    def write(self, text):
        text = str(text).replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\r\n")
        if self.encoding != "utf-8":
            text = text.replace("—", "-").replace("–", "-")   # no dashes in cp437/ascii
        data = text.encode(self.encoding, errors="replace").replace(b"\xff", b"\xff\xff")
        self.send_raw(data)

    def writeline(self, text=""):
        self.write(f"{text}\n")

    # -- negotiation --------------------------------------------------------
    def open(self, settle=0.6):
        """Offer server echo and suppress-go-ahead, then give the peer a moment to
        negotiate (an LFD3K-SM modem offers option 90 only after this)."""
        self.send_raw(bytes([IAC, WILL, OPT_ECHO, IAC, WILL, OPT_SGA]))
        deadline = time.monotonic() + settle
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                break
            chunk = self._recv(timeout=left, idle_ok=True)
            if chunk is None:
                break
            self._queue(chunk)

    def _queue(self, chunk):
        data = self._feed(chunk)
        if len(self._pending) + len(data) > MAX_PENDING:
            raise Disconnected('Pending input limit exceeded')
        self._pending.extend(data)

    def _reply(self, verb, opt):
        if (verb, opt) not in self._answered:
            self._answered.add((verb, opt))
            self.send_raw(bytes([IAC, verb, opt]))

    def _command(self, verb, opt):
        if verb == WILL:
            if opt == OPT_LINK and self.modem_link:
                self._reply(DO, opt)
            elif opt == OPT_SGA:
                self._reply(DO, opt)
            else:
                self._reply(DONT, opt)
        elif verb == DO:
            if opt not in (OPT_ECHO, OPT_SGA):
                self._reply(WONT, opt)
        elif verb == DONT:
            if opt == OPT_ECHO:
                self._echo = False
            self._reply(WONT, opt)
        # WONT needs no answer: nothing was enabled on the peer's side.

    def _subnegotiation(self, data):
        if data[:1] == bytes([OPT_LINK]) and self.modem_link:
            report = parse_link_report(bytes(data[1:]))
            if report is not None:
                first = self.link is None
                self.link = report
                if first and self.on_link:
                    self.on_link(report)

    def _feed(self, chunk):
        """Strip telnet commands from received bytes; return the data bytes."""
        out = bytearray()
        for b in chunk:
            state = self._state
            if state == "data":
                if b == IAC:
                    self._state = "iac"
                else:
                    out.append(b)
            elif state == "iac":
                if b == IAC:
                    out.append(IAC)
                    self._state = "data"
                elif b in (WILL, WONT, DO, DONT):
                    self._verb = b
                    self._state = "opt"
                elif b == SB:
                    self._sb.clear()
                    self._sb_overflow = False
                    self._state = "sb"
                else:
                    self._state = "data"    # NOP, GA, AYT and friends are ignored
            elif state == "opt":
                self._command(self._verb, b)
                self._state = "data"
            elif state == "sb":
                if b == IAC:
                    self._state = "sb_iac"
                elif len(self._sb) <= LINK_MAX:
                    self._sb.append(b)
                else:
                    self._sb_overflow = True
            elif state == "sb_iac":
                if b == SE:
                    if not self._sb_overflow:
                        self._subnegotiation(self._sb)
                    self._sb.clear()
                    self._state = "data"
                elif b == IAC:
                    if len(self._sb) <= LINK_MAX:
                        self._sb.append(IAC)
                    else:
                        self._sb_overflow = True
                    self._state = "sb"
                else:
                    self._sb.clear()
                    self._state = "data"
        return out

    # -- input --------------------------------------------------------------
    def _recv(self, timeout, idle_ok=False):
        try:
            self.guard.arm(self.sock, timeout)
            chunk = self.sock.recv(1024)
        except socket.timeout:
            try:
                self.guard.remaining()
            except TimeoutError as exc:
                raise Disconnected('Session deadline exceeded') from exc
            if idle_ok:
                return None
            raise
        except OSError as exc:
            raise Disconnected() from exc
        if not chunk:
            raise Disconnected()
        return chunk

    def readline(self, prompt=""):
        if prompt:
            self.write(prompt)
        line = bytearray()
        while True:
            try:
                self.guard.remaining()
            except TimeoutError as exc:
                raise Disconnected('Session deadline exceeded') from exc
            if not self._pending:
                try:
                    chunk = self._recv(self.idle_timeout)
                except socket.timeout:
                    self.write("\nIdle timeout. Disconnecting.\n")
                    raise Disconnected()
                self._queue(chunk)
                continue
            b = self._pending.pop(0)
            if self._last_cr:
                self._last_cr = False
                if b in (0, 10):        # CR LF and CR NUL are one line end
                    continue
            if b in (13, 10):
                self._last_cr = b == 13
                if self._echo:
                    self.send_raw(b"\r\n")
                try:
                    return line.decode(self.encoding, errors="strict")
                except UnicodeDecodeError as exc:
                    self.writeline("Invalid input encoding. Disconnecting.")
                    raise Disconnected("Invalid input encoding") from exc
            if b in (8, 127):
                if line:
                    # Remove one complete UTF-8 code point. Malformed input
                    # still faces strict decoding when the line is submitted.
                    start = len(line) - 1
                    if self.encoding == "utf-8":
                        while start and len(line) - start < 4 and line[start] & 0xc0 == 0x80:
                            start -= 1
                        try:
                            line[start:].decode("utf-8")
                        except UnicodeDecodeError:
                            start = len(line) - 1
                    del line[start:]
                    if self._echo:
                        self.send_raw(b"\b \b")
                continue
            if b in (3, 4) and not line:     # Ctrl+C / Ctrl+D on an empty line
                raise Disconnected()
            if b < 32:
                continue
            if len(line) >= self.max_line:
                self.writeline("Input too long. Disconnecting.")
                raise Disconnected("Input too long")
            line.append(b)
            if self._echo:
                self.send_raw(bytes([b]) if b != IAC else b"\xff\xff")


def is_loopback(host):
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return host == "localhost"


class RadnetServer(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = sys.platform != "win32"

    def __init__(self, address, db_path, *, allow_posting=False, encoding="utf-8",
                 idle_timeout=300.0, max_sessions=4, max_line=4096, ansi=True,
                 modem_link=True, log=None, settle=0.6, lifetime=SESSION_TIMEOUT,
                 admission_rate=5.0, admission_burst=10, refusal_interval=60.0):
        self.db_path = db_path
        if allow_posting:
            raise ValueError('Remote posting requires authentication; --allow-posting is unavailable')
        if encoding not in ENCODINGS or type(max_line) is not int or not 1 <= max_line <= MAX_PENDING:
            raise ValueError('Invalid encoding or line limit')
        if type(max_sessions) is not int or not 1 <= max_sessions <= 32:
            raise ValueError('Invalid session limit')
        if not math.isfinite(settle) or settle < 0:
            raise ValueError('Invalid negotiation interval')
        SessionGuard(idle_timeout, lifetime)  # validate before binding
        self.lifetime = lifetime
        self.allow_posting = False
        self.encoding = encoding
        self.idle_timeout = idle_timeout
        self.max_line = max_line
        self.ansi = ansi
        self.modem_link = modem_link
        self.settle = settle
        self.log = log or (lambda message: print(message, file=sys.stderr, flush=True))
        self.admission = AdmissionBudget(admission_rate, admission_burst)
        self.refusals = RefusalSummary(refusal_interval)
        self.slots = threading.BoundedSemaphore(max_sessions)
        super().__init__(address, SessionHandler)

    def process_request(self, request, client_address):
        """Reserve capacity before ThreadingMixIn can create a worker."""
        rate_limited = not self.admission.allow()
        if rate_limited or not self.slots.acquire(blocking=False):
            self.refusals.record(rate_limited=rate_limited)
            try:
                # Best-effort refusal: never wait on a saturated peer in accept loop.
                request.setblocking(False)
                message = (b"RadNet: connection rate limited. Try again later.\r\n"
                           if rate_limited else b"RadNet: all lines busy. Try again later.\r\n")
                request.send(message)
            except OSError:
                pass
            finally:
                self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            # Thread creation/start failure: ownership never reached worker.
            self.slots.release()
            raise

    def service_actions(self):
        self.refusals.flush(self.log)
        super().service_actions()

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            # Includes handler construction, logging, and request cleanup failures.
            self.slots.release()


class SessionHandler(socketserver.BaseRequestHandler):
    def handle(self):
        from .terminal import SessionPolicy, run
        server = self.server
        peer = self.client_address[0]
        session = TelnetSession(self.request, encoding=server.encoding,
                                idle_timeout=server.idle_timeout, max_line=server.max_line,
                                lifetime=server.lifetime,
                                modem_link=server.modem_link,
                                on_link=lambda link: server.log(
                                    f"radnet serve: caller {peer} {describe_caller(link)}"))
        server.log(f"radnet serve: session opened from {peer}")
        try:
            session.open(settle=server.settle)
            policy = SessionPolicy(remote=True, allow_posting=False,
                                   allow_export=False, link=lambda: session.link)
            run(server.db_path,
                ansi=lambda: server.ansi and not link_is_slow(session.link),
                input_fn=session.readline, output_fn=session.writeline, policy=policy)
        except (Disconnected, OSError):
            pass
        finally:
            kind = (session.link or {}).get("kind", "tcp")
            server.log(f"radnet serve: session closed from {peer} ({kind})")


def serve(db_path, host="127.0.0.1", port=2323, **options):
    """Run the listener until interrupted."""
    log = options.get("log") or (lambda message: print(message, file=sys.stderr, flush=True))
    with RadnetServer((host, port), db_path, **options) as server:
        bound = server.server_address
        log(f"radnet serve: listening on {bound[0]}:{bound[1]} "
            "(read-only, no authentication)")
        if not is_loopback(host):
            log("radnet serve: WARNING: not bound to loopback. Anyone who can reach this address "
                "can read exposed journal information.")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            log("radnet serve: stopped")
