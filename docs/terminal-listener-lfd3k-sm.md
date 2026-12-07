# Terminal listener and LFD3K-SM modem callers

> **REC-019 update (S006, implementation candidate):** All unauthenticated remote sessions are read-only. The historical `--allow-posting` option now fails explicitly before binding, including loopback; local posting remains available. Earlier contributor test records are unchanged. Read access remains experimental pending REC-039. Do not expose private journals or assume authentication. The following historical documentation is retained for context; any older posting-enable instructions are superseded.

Status: **experimental, opt-in.** Proposed in issue #7. Validation status is at the end of this page.

`python -m radnet serve` puts the existing RadNet terminal on a TCP port, so a telnet client or an [LFD3K-SM](https://github.com/revjmoney/lfd3k-sm) LoRa modem can reach it. Nothing starts unless an operator runs the command.

## What a remote session can and cannot do

- Menus only. No command reaches an OS shell, and no file path is ever taken from a caller.
- **Read-only by default.** Board posts, replies, new boards, Captain's Log entries and corrections need `--allow-posting` on the listener.
- **Captain's Log export is always disabled** for remote sessions (it writes a file at a typed path).
- No accounts, no authentication. Author labels stay unverified, as on the local console.
- Station Status says `Transport: TCP/TELNET SESSION (this connection only; no federation)` for a remote session. The local console still says `Transport: NOT CONNECTED`.

## Options

| Option | Default | Meaning |
|---|---|---|
| `--bind` | `127.0.0.1` | Listen address. Anything other than loopback prints a warning: anyone who can reach it can read the journal. |
| `--port` | `2323` | TCP port. |
| `--allow-posting` | off | Let remote sessions write to the journal. |
| `--encoding` | `utf-8` | `cp437` for BBS terminals such as SyncTERM, or `ascii`. Characters that do not fit are sent as `?`. |
| `--idle-timeout` | `300` | Seconds without input before a session is closed (5 to 86400). |
| `--max-sessions` | `4` | Concurrent sessions (1 to 32). Extra callers get `all lines busy` and are closed. |
| `--plain` | off | No ANSI color for any session. |
| `--no-modem-link` | off | Refuse the LFD3K-SM link report (telnet option 90). |

Telnet handling is minimal: the listener offers server echo and suppress-go-ahead, refuses every other option, treats CR LF, CR NUL and LF as one line end, doubles IAC bytes on output, handles backspace, and caps a line at 4096 bytes. Ctrl+C or Ctrl+D on an empty line leaves the current menu.

## Calling in through an LFD3K-SM modem

LFD3K-SM is a Hayes-style LoRa/Wi-Fi modem firmware for Heltec V3/V4 boards. A modem on the same network as the RadNet host can forward its radio callers to the listener. On the answering modem:

```
AT+FWD=RADNET,<radnet host address>,2323,T
AT+PUB=RADNET
ATS0=1
AT&W
```

A caller with another LFD3K-SM modem then dials `ATDT <answering modem name>` (or `ATDT RADNET` from a modem on the same network) and lands in the RadNet menu. Because the modem connects over the LAN, the listener must be started with `--bind` set to an address the modem can reach. Keep that network private.

### The link report (telnet option 90, LFD3K-LINK)

On a telnet forward the modem offers `IAC WILL 90` after the server's opening negotiation. The listener answers `IAC DO 90` (unless `--no-modem-link`), and the modem then sends `IAC SB 90 <report> IAC SE` at connect, on every retrain and about every 10 seconds. The report is printable ASCII, at most 160 bytes:

```
v=1 modem=<name> kind=radio|wifi caller=<name or -> tier=<SF5..SF12|WIFI> bps=<n> snr=<x.x> rssi=<n> retrains=<n> lz=<ratio or 0>
```

The format is published in the LFD3K-SM features log. RadNet's parser was written from that description; no modem code is included.

RadNet treats the report as **untrusted input**: anything over 160 bytes or containing a non-printable byte is dropped whole, unknown keys are ignored, and every value must match `[A-Za-z0-9._-]{1,32}`. What it does with a valid report:

- Station Status shows it as `Caller link (modem-reported, unverified): kind=radio tier=SF9 bps=7031 ...`.
- Station Status and the capability registry say how the caller is connected: `CONNECTED / LORA SF10 3906 BPS (MODEM-REPORTED)`, `CONNECTED / WI-FI MODEM (MODEM-REPORTED)`, or `CONNECTED / TCP` without a report. For a radio caller the registry's `LORA TRANSPORT` row says `CALLER CONNECTED (MODEM-REPORTED)` instead of `NOT CONNECTED`. The local console is unchanged, and `LIVE VERIFICATION: NONE` stays.
- The listener console prints one `caller <address> CONNECTED / ...` line when the first report arrives.
- A radio caller below 7031 bps (slower than SF9 at 500 kHz) gets plain text without ANSI color, which saves airtime.

The report says what the modem claims about its own link. It is not a measurement made by RadNet, and it proves nothing about who is calling.

## Validation status

- Unit tests: option negotiation, IAC escaping, line ends, backspace, line cap, report parsing (valid, oversized, non-printable, wrong version, unknown keys), read-only and export policy.
- Loopback tests: real TCP sessions against a listener on `127.0.0.1` with an ephemeral port, including a session that sends the option 90 exchange the way the modem does, the busy refusal and the idle timeout.
- Modem software, no RF (Windows 11, Python 3.12.10, LFD3K-SM `lfd3k-pcmodem` built from its main branch):
  - A Wi-Fi forward call (`ATDT RADNET`, `CONNECT WIFI TCP`): the modem negotiated option 90, and Station Status showed `kind=wifi tier=WIFI`. The menus, reading a post, the read-only refusal and `NO CARRIER` on disconnect all behaved as expected.
  - Two PC modems over the LFD3K-SM simulator's UDP "SimNet" radio, the answering one bridged into this listener: `CONNECT LORA SF5 BW500 62500/ARQ/LZ`, and Station Status showed `kind=radio tier=SF5 bps=62500`. The same menu walk passed. This is a simulated radio channel, not RF.
- **Real hardware, Wi-Fi, v0.5-based branch (2026-11-28):** a Heltec V4 running LFD3K-SM dialed the listener over the LAN. Option 90 was negotiated and Station Status showed `kind=wifi tier=WIFI`. The menus, reading a post, the read-only refusal and `NO CARRIER` worked.
- **Real LoRa radio calls on v0.8 (2026-11-29):** two clean calls out of three. Call 2 (`CONNECT LORA SF10 BW500 3906/ARQ/LZ`, snr 12.3, rssi -36, modem-reported) included a bridged post with its `[via AXIS, unverified]` label. Call 3, on a local build that also had PR #9's fixes, showed the caller connected screens over the air at SF9, and a Wi-Fi call showed the Wi-Fi wording. The first call ended on a test script mistake. Full report, logs and images: [validation/2026-11-29-lfd3k-lora-v0.8](validation/2026-11-29-lfd3k-lora-v0.8/README.md).
- **Real LoRa radio call on the v0.5-based branch (2026-11-28, one clean run, observed through serial and listener logs):**
  - **Setup:** a Heltec V3 running LFD3K-SM dialed a Heltec V4 running LFD3K-SM over LoRa. The frequency was not read back from the radios. The V4 had `AT+FWD`/`AT+PUB` set to this listener on the LAN and `ATS0=1`, nothing saved.
  - **Connect:** `CONNECT LORA SF10 BW500 3906/ARQ/LZ` about 1.5 s after dialing.
  - **Station Status over the air:** `kind=radio tier=SF10 bps=3906 snr=11.5 rssi=-37`.
  - **Plain text:** below the 7031 bps cutoff, the session got plain text without ANSI color, as designed.
  - **Menu walk:** Message Boards, a board, a post, both posting attempts refused (read-only listener), then Disconnect and `NO CARRIER`. That took about 15 s.
  - **Earlier calls:** they also connected and bridged, with the link retraining between SF7 and SF10. Three earlier calls did not complete the menu walk. Other software on the dialing host was sharing the V3's serial port during the first two: the second ended after an `ATH` the test did not send, and why the first ended is unknown because its dialing-side log was lost. That software was paused for the third call, which ended when the test script timed out waiting for a prompt it had already consumed, and for the clean run.
  - **Not a range, throughput, reliability or regulatory result:** one clean run out of four calls, location and distance not recorded, modem-reported link figures.
- No range, throughput, reliability or regulatory claim is made here.
