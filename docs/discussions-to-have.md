# Discussions to Have

> **Status: OPEN — Working agenda, not ratified decisions · TT-0 Uncertified.**
> Baseline snapshot: `main` (`94bd9f9`, including PRs #11 and #12), `feature/authenticated-sessions` (`e475442`), and open Operation Bedrock PRs #13–#15 (December 23, 2026).
>
> Nothing in this document authorizes implementation, production deployment, remote authentication, or policy changes. Each topic stays `OPEN` until explicitly decided and recorded through ARC / R&I by the Founding SysOp.

## How to use this document

This is a structured backlog of open design, governance, hardware, and operational decisions facing RadNet. Pick any item by ID (`D-01` through `D-17`) when ready to work through it, record the decision in the appropriate ARC document, and update its status here.

For door games, *Worlds Beyond*, and wandering Goose `-1` design topics, see the companion backlog in [`docs/game-discussions-to-have.md`](game-discussions-to-have.md) (`G-01`–`G-10`).

## Quick index

| ID | Topic | Area | Gate / Urgency | Related refs |
| --- | --- | --- | --- | --- |
| D-01 | Scaling past the 4,096-row remote ceiling & per-append full scans | Storage / Growth | High — Operation Bedrock | PR #11, PR #14, `radnet/core.py`, `radnet/sqlite_read.py` |
| D-02 | Consolidating the three terminal / remote surfaces | Terminal / Security | High — Maintenance & audit | PR #14, `radnet/terminal.py`, `radnet/telnet.py`, `radnet/doorbell.py`, `radnet/interactive_doorbell.py` |
| D-03 | `scrypt` resource budget on constrained SBCs & test runtime | Hardware / Qualification | High — T5 & SBC viability | `radnet/credentials.py`, `tools/security_mutation_audit.py` |
| D-04 | Cross-store atomicity: registry DB vs. event journal | Architecture / A2 | High — Before real authorized writes | A2.12, `session-0008-a2-authoritative-boundary-proposal.md` |
| D-05 | Role matrix, action catalog & moderator boundaries | Governance / A2 | High — Founding Member Alpha | A2.1, A2.3, A2.11 |
| D-06 | Authority Ledger storage, post-expiry findings & targeted lookups | Authorization / A2 | High — Next A2 slice | PR #13, PR #15, `session-0008-a2-authority-ledger-proposal.md` |
| D-07 | Founding Authority Register (FAR), founder recovery & succession | Governance / A2 | High — Personal & club stations | A2.6, A2.9, A2.14.1, `radnet/members.py` |
| D-08 | Trusted time, offline clocks & expiring authority | Field Ops / A2 | Medium — Before timed grants | A2.5, `docs/roadmap.md` |
| D-09 | Accessible local diagnostics vs. generic remote denials | Accessibility / Ops | Medium — Before auth UI wiring | PR #13, `radnet/sessions.py`, `radnet/authorization_execution.py` |
| D-10 | Confidential remote transport before remote login or posting | Transport / Security | High — Before any remote auth | `docs/terminal-listener-lfd3k-sm.md`, `radnet/telnet.py` |
| D-11 | Closing Operation First Contact & scope of Bridge v2 | Interop / AXiS | Medium — Active peer test | `docs/axis-bridge-bundle-v1.md`, First Contact evidence |
| D-12 | Privacy-preserving login reservations & retention boundaries | Privacy / Preservation | Medium — Before public launch | `docs/v08b-design.md`, `radnet/members.py` |
| D-13 | Module privilege model, YAML MAS & deferred File Repository | Modules / A2.10 | Medium — Before new modules | PR #12, A2.10, A2.10.1 |
| D-14 | Multi-platform hardware qualification matrix, packaging & doc index | Qualification / DX | Medium — T5 readiness | PR #13, `docs/engineering-charter.md`, `README.md` |
| D-15 | Merging `feature/authenticated-sessions` & Alpha readiness gate | Release / Branching | Medium — Branch convergence | PRs #13–#15, `feature/authenticated-sessions` |
| D-16 | SentinelLink Format Book: compact wire format, dictionaries & decodability | Protocol / LoRa | Medium — Before wire/interpreter implementation | Dec 7 design notes, Bubble POP (`docs/git-r-done`), `NecroTechs-Protocols` |
| D-17 | Progressive LoRa imaging: on-demand maps, QSL of the Day & restricted SAR photos | RF / Imaging / SAR | Medium — Future media & EmComm research | `D-13`, `D-16`, `PRT-001`–`PRT-019`, `docs/radio-and-regulatory-notes.md` |

---

## 1. Foundations & Scaling (Operation Bedrock)

### D-01 — Scaling beyond the 4,096-row remote ceiling and per-append full scans
- **Context:** PR #11 ratified *"A system must survive its own success."* On `main`, `EventStore.append()` runs `damaged_events()` across every row in `events` on each write ($O(N^2)$ during `radnet bridge import`), and `sqlite_read.py` caps remote reads at `MAX_REMOTE_ROWS = 4096`. In synthetic testing, remote status hit the budget at 4,089 events and remote Captain's Log hit it at 4,097. PR #14 makes incomplete remote inspection truthful without claiming damage, but explicitly notes it does not remove the ceiling or batch bridge imports.
- **Why it matters:** A healthy, active community board or bridged station will naturally cross 4,096 events. Keeping remote reads bounded is essential, so read paths must stop scanning the entire `events` table on every request.
- **Options / trade-offs:**
  1. **Materialized SQLite projection tables** (boards, latest log revisions, verified-up-to-seq checkpoint) updated inside the same write transaction as `events`. Fast bounded reads, explicit freshness, zero extra files; adds schema and projection-mismatch verification rules.
  2. **Indexed metadata columns on `events`** (e.g., `kind`, `board_id`, `entry_id`) while keeping canonical envelope hashing. Simpler than separate projections, but alters the legacy `events` schema (`require_journal_schema` migration required).
  3. **Batched bridge import transactions** with one integrity check per batch instead of per record. Cuts import from $O(N^2)$ to $O(N)$ while preserving all-or-nothing or checkpointed imports.
- **Decision needed:** Which projection/indexing model preserves legacy journal compatibility best, what constitutes an acceptable integrity checkpoint on append vs. periodic full verify, and should bridge imports remain per-record or become batched?

### D-02 — Consolidating the three terminal / remote surfaces
- **Context:** RadNet currently carries three separate remote/terminal navigation implementations: `terminal.py` + `telnet.py`, `doorbell.py` (one-shot loopback), and `interactive_doorbell.py` (multi-selection loopback with `remote_boards.py` and `remote_log.py`). PR #14 fixes CRLF and UTF-8 backspace edge cases across them, but maintaining three parallel menu/rendering stacks triples future work when authenticated sessions and authorization land.
- **Why it matters:** Every extra interactive surface is another place where policy, sanitization, or session-timeout fixes can drift.
- **Options / trade-offs:**
  1. **Consolidate onto `terminal.py` + `telnet.py`** (adding narrow-width 36-column rendering and bounded-selection mode there) and retire or archive `doorbell.py` / `interactive_doorbell.py`.
  2. **Keep `doorbell.py` strictly as a minimal one-shot diagnostic/preview fixture** and retire only `interactive_doorbell.py`.
  3. **Keep all three** with a shared screen/controller layer underneath.
- **Decision needed:** Which remote surfaces are long-term supported interfaces vs. historical prototypes ready to be retired?

### D-03 — `scrypt` resource budget on constrained SBCs and tiered test runtime
- **Context:** `radnet/credentials.py` fixes `scrypt` at `N=131072, r=8, p=1` (128 MiB RAM per derivation, `maxmem=256 MiB`) behind a process-wide non-blocking `BoundedSemaphore(1)`. Full regression runtime on `feature/authenticated-sessions` is ~414 seconds on x86_64 Linux (650 tests), largely due to real `scrypt` derivations. On 512 MiB ARM field nodes (WalnutPi / Pi-class), 128 MiB spikes and `tools/security_mutation_audit.py`'s hardcoded 20-second timeout per mutant may cause memory pressure or false timeouts.
- **Why it matters:** Directly touches the charter's *Open and repairable / low-cost proven hardware* commitment and the *Never sacrifice the integrity of the test for the comfort of its result* maxim.
- **Options / trade-offs:**
  1. **Keep `N=131072` as the sole production cost** and measure actual RAM/latency on SharkDeck and Pi 5 before deciding whether a lower-RAM versioned profile (`scrypt-v2` or explicit hardware tier) is even needed.
  2. **Make mutation-audit timeouts configurable** (without weakening assertions) and separate fast T1 unit feedback from mandatory full-cost T4/T5 qualification runs.
  3. **Distinguish `_SLOT` contention ("busy") from invalid credentials** in internal APIs so simultaneous local logins don't silently look like bad passwords.
- **Decision needed:** What are the target minimum-RAM hardware baselines (e.g., 512 MiB vs. 1 GiB+), should a constrained KDF profile ever exist, and how should local busy-slot handling behave?

---

## 2. Authentication, Authorization & Governance (A1 → A2)

### D-04 — Cross-store atomicity: membership/authority registry vs. event journal
- **Context:** A2.12 and D1–D4 (`session-0008-a2-authoritative-boundary-proposal.md`) deliberately scoped A2.13 synthetic execution inside the single registry SQLite database, noting that SQLite `ATTACH` across two WAL databases is **not** crash-atomic. Real BBS posting, moderation, and Captain's Log entries write to the separate event journal SQLite file.
- **Why it matters:** You cannot safely enable authenticated remote board posting or moderation until an operation's authorization check, journal append, and required audit record have a qualified atomicity boundary.
- **Options / trade-offs:**
  1. **Co-locate registry, authority/audit, and journal tables in one station SQLite database** (one `BEGIN IMMEDIATE` transaction for everything; requires a carefully preserved, non-destructive migration path and privacy/access-control review for backups).
  2. **Keep databases separate with a qualified durable coordination / outbox protocol** (preserves clean physical separation between private credentials and shareable journal archives, but adds crash-recovery, reconciliation, and replay complexity).
- **Decision needed:** Which architecture governs RadNet stations—co-located single-DB transactions or physically separated DBs with durable reconciliation?

### D-05 — Role matrix, canonical action catalog, and moderator boundaries
- **Context:** A2.1, A2.3, and A2.11 ratified foundational roles (`Guest`, `Member`, `Moderator`, `SysOp`, `Governing SysOp`), `service.resource.action` naming, and the rule that moderators may hold bounded grant authority without being able to remove permissions or use explicit denials to bypass that restriction. The concrete action catalog and role-to-permission mappings remain `OPEN`.
- **Why it matters:** Needed before any real operational command (posting, board creation, moderation, member invitation) can be wired to A2 enforcement.
- **Options / trade-offs:**
  - Start with a **small, explicit Alpha catalog** (e.g., `bbs.board.read`, `bbs.board.create`, `bbs.post.create`, `bbs.post.moderate`, `log.entry.read`, `log.entry.create`, `log.entry.correct`, `membership.member.invite`) and defer specialist roles (`Archivist`, `File Librarian`, `EmOps`, `SLAS`, `Game Operator`, `Auditor`) until their modules exist.
- **Decision needed:** Approve the initial Founding Member Alpha action catalog, role defaults, and exact enforcement rule for moderator grant-only boundaries.

### D-06 — Authority Ledger storage, post-expiry findings, and targeted lookups
- **Context:** `session-0008-a2-authority-ledger-proposal.md` proposes separating the Authority Ledger (AL) from the System Journal (SJ) with append-only events and a materialized current-state projection (D1–D5, pending explicit R&I). PR #13 (`docs/bedrock.md`) records keeping grant expiry final while logging later fraud determinations in a separate append-only record. Meanwhile, `authorization_storage.py`'s 256-row full-table fixture guard is explicitly synthetic-only and must not carry over to production.
- **Why it matters:** Bridges the gap between synthetic A2 policy/lifecycle experiments (`authorization_policy.py`, `authority_lifecycle.py`) and real persistent grant administration.
- **Decision needed:** Ratify Authority Ledger D1–D5 (and its proposed companion maxims), confirm the post-expiry finding schema, and approve moving production checks to targeted `(member_uuid, resource_uuid, action)` SQLite lookups tested well beyond 256 retired resources.

### D-07 — Founding Authority Register (FAR), founder lock recovery, and succession ceremony
- **Context:** `radnet/members.py` currently refuses founder (`#0`) suspension and revocation pending policy. A2.9 and A2.14.1 ratify permanent founding identity separate from governing authority, Personal vs. Collaborative station models, sealed FAR initialization, and no generic founder bypass.
- **Why it matters:** A single-operator **Personal** station has no second human administrator for dual approval, yet a locked-out solo founder still needs a safe, auditable recovery path that cannot be abused remotely or silently reopen bootstrap on restore.
- **Options / trade-offs:**
  - **Personal station:** Offline physical/local ceremony (local console access + pre-sealed offline recovery material + explicit audit entry, never presented as two-person approval).
  - **Collaborative / Operational station:** Configurable independent dual approval by distinct appointed administrators for founder lock recovery and succession transfer.
- **Decision needed:** Define the concrete FAR sealing ceremony, solo-founder lock recovery procedure, and anti-rollback rules for restores.

### D-08 — Trusted time, offline clocks, and expiring authority
- **Context:** A2.5 requires that unreliable timekeeping never silently extend temporary privileges. Off-grid field nodes (like the Wi-Fi-isolated SharkDeck during November field tests) can boot without NTP or a GNSS fix, and Raspberry Pi / WalnutPi boards often lack a battery-backed RTC.
- **Why it matters:** Time-bounded grants, approvals, and expiry timestamps are only as trustworthy as the station's clock model.
- **Options / trade-offs:**
  1. **Require verified time (GNSS/chrony or trusted RTC) to exercise time-bounded grants**—fail closed on unverified clocks while allowing persistent grants if policy permits.
  2. **Monotonic-plus-epoch high-water mark** stored durably in SQLite (reject clock jumps backwards below the last committed timestamp; fail closed on detected rollback).
- **Decision needed:** What clock-trust states exist, how do timed grants behave on reboot without a GNSS/NTP fix, and is GNSS/RTC a prerequisite for timed authority?

### D-09 — Accessible local diagnostics vs. generic remote denials
- **Context:** Current A1/A2 APIs return bare `None`, `False`, or `Result("denied", ...)` across every failure mode (wrong password, busy scrypt slot, DB contention, expired session, schema damage, missing permission). PR #13 (`docs/bedrock.md`) calls for keeping remote denials generic while designing accessible local diagnostics without leaking secrets or remote account eligibility.
- **Why it matters:** Plain-text clarity for SysOps, screen-reader friendliness, and useful A2.8 audit records depend on knowing *why* an operation failed locally—without creating a remote enumeration oracle.
- **Decision needed:** Agree on an internal structured outcome/reason-code enum (e.g., `BUSY`, `CONTENTION`, `CAPACITY`, `EXPIRED`, `INELIGIBLE`, `INSUFFICIENT_AUTHORITY`, `INTEGRITY_FAULT`) and a strict boundary rule ensuring remote endpoints map sensitive reasons to a single generic denial string.

---

## 3. Transport, Interoperability & Privacy

### D-10 — Confidential remote transport before enabling remote login or posting
- **Context:** `radnet serve` speaks plaintext Telnet and strictly enforces read-only sessions (`--allow-posting` fails before binding). ARC 0007 prohibits plaintext Telnet credential entry. Meanwhile, real LoRa callers currently connect through LFD3K-SM modems forwarding TCP/Telnet over a local LAN.
- **Why it matters:** Authenticated remote posting cannot be enabled until credentials and sessions travel over a confidential, authenticated transport.
- **Options / trade-offs:**
  1. **SSH-wrapped local terminal** (delegates transport crypto and host keys to OpenSSH; preserves zero Python crypto dependencies; immediately usable over LAN/WAN/Tailscale, though not directly over raw LFD3K-SM Telnet forwards).
  2. **Native Reticulum / LXMF encrypted link** (fits off-grid LoRa vision directly, requires external `rns` dependency outside the stdlib core or a separate transport adapter process).
  3. **TLS-wrapped terminal listener** (Python stdlib `ssl`, requires certificate management and a TLS-capable BBS client).
- **Decision needed:** Which confidential transport is the first qualified target for Founding Member Alpha, and does LFD3K-SM stay read-only until an encrypted radio link layer exists?

### D-11 — Closing Operation First Contact and defining Bridge v2
- **Context:** Rev. J. Money independently attested live RadNet integration on AXiS/3K, while specific peer import counters, reply-parent preservation, duplicate/echo prevention, and reimport persistence remain open. `radnet-bridge v1` is intentionally unsigned JSONL with unverified authors/origins and no deletion propagation.
- **Why it matters:** Establishes what "done" means for v1 interoperability before designing signed or scheduled multi-station exchange.
- **Decision needed:** What minimal evidence checklist formally closes First Contact, and what belongs in Bridge v2 (signed bundles, selective board export, atomic file publication, scheduled sync)?

### D-12 — Privacy-preserving login reservations and archival retention boundaries
- **Context:** `docs/v08b-design.md` flags that `login_reservations` permanently retains normalized login strings in plaintext even after `Members.obscure()` erases `member_profiles`. Separate open questions include audit-log retention limits, offline Privacy Guard scanning prior to journal commit, and how historical suppression/redaction reconciles with an append-only archive.
- **Why it matters:** Must be settled before inviting external founding members onto a long-lived station so privacy promises match actual SQLite contents and backups.
- **Decision needed:** Replace post-erasure plaintext rows in `login_reservations` with a station-keyed digest/HMAC before public launch, and define retention/redaction policy for journals and audit logs.

---

## 4. Modules, Protocols, Hardware & Release Convergence

### D-13 — Module privilege model, YAML MAS, and the deferred File Repository
- **Context:** PR #12 ratified *"A module should inherit the protections of its host and justify every additional privilege it requires — Before building the treasure room, make sure the damn locks work."* The File Repository stays deferred pending this model, and A2.10.1 ratifies human-readable YAML Machine Account Specifications (MAS) while RadNet's core remains zero-dependency Python stdlib.
- **Why it matters:** Sets the template for every future optional capability (File Repository, Goose `-1`, Living Archive, Worlds Beyond, EmComm/FECC).
- **Options / trade-offs:**
  1. **Strict, bounded stdlib-only YAML subset parser** (preserves zero external dependencies and keeps parsing small and auditable, at the cost of rejecting full YAML edge features).
  2. **Optional approved external YAML parser** (e.g., `PyYAML` `safe_load`) isolated to the manifest loader/validator.
- **Decision needed:** Choose the MAS parsing approach, define the first concrete MAS manifest schema (e.g., for Goose `-1` or the File Repository), and list the exact privilege-justification checklist a module must pass before activation.

### D-14 — Multi-platform hardware qualification matrix, packaging, and documentation map
- **Context:** PR #13 (`docs/bedrock.md`) calls for T5 qualification across Windows MSI, ARM64 SharkDeck, Pi 5, and macOS. Currently there is no `pyproject.toml`, `README.md` does not specify the Python `3.11+` requirement (`int | None`, `tarfile` `filter="data"`), and `docs/` now holds 60+ files without a top-level status map separating implemented, synthetic-only, and design-only components.
- **Why it matters:** Lowers friction for contributors and testers (A2.11 accessibility direction) and prevents mismatched runtime expectations across platforms.
- **Decision needed:** Approve adding a minimal zero-dependency `pyproject.toml`, explicit Python/SQLite minimum versions in `README.md`, a living `docs/status-map.md` (or section in `README.md`), and the exact T5 hardware test checklist.

### D-15 — Converging `feature/authenticated-sessions` into `main` and Alpha readiness criteria
- **Context:** `main` (`94bd9f9`) and `feature/authenticated-sessions` (`e475442`) plus open Operation Bedrock PRs #13–#15 are moving in parallel across two base branches.
- **Why it matters:** Long-lived branch divergence increases merge-reconciliation cost (as seen in Operation Phoenix).
- **Decision needed:** Define the exact gate for merging `feature/authenticated-sessions` into `main` (e.g., PRs #13–#15 resolved, full instrumented T4 regression + resource audit clean, mutation audits rerun) and write down the concrete exit criteria that move RadNet from **TT-0 Uncertified** to a **Trusted-Local Founding Member Alpha**.

### D-16 — SentinelLink Format Book: compact wire format, dictionary lifecycle, and independent decodability
- **Context:** Recovered December 7 design notes outline the **SentinelLink Format Book** (*"Transmit meaning, not unnecessary bytes"*): a hybrid compact packet architecture combining semantic opcodes, compact binary serialization, eight versioned specialized dictionaries (`Core`, `Emergency`, `Network`, `Telemetry`, `Journal`, `Preservation`, `Organization`, `Convention`), delta encoding, bit packing, optional conventional compression, and declarative presentation tokens. Target implementations include a Python reference interpreter and embedded C/C++ decoders, with opaque relay forwarding, deterministic human-readable disassembly, archival dictionary preservation, strict resource limits, canonical encoding, and strict separation between interpretation and execution.
- **Why it matters:** Live LoRa links (~3 Kb/s, tight RF MTUs) reward compact semantic encoding, especially for menus, telemetry, EmComm updates, and Bubble POP receipts (`BPT-001`–`BPT-010`). However, binary compactness can easily break embedded portability, backward compatibility, or 30-year archival readability if wire rules, dictionary governance, and resource caps are not settled upfront.
- **Key design questions / trade-offs:**
  1. **Fixed outer relay envelope vs. inner payload:** Keep routing, Bubble/transfer IDs, EMCOMM priority, dictionary version tags, and payload length in an uncompressed, unencrypted outer header so relays never invoke the interpreter or touch end-to-end encrypted payloads.
  2. **Embedded C/C++ constraints:** Single-pass, zero-`malloc`, length-prefixed decoding; Flash/`const` subset dictionary profiles for MCUs; scaled fixed-point integers over IEEE-754 floats; bit packing localized to fixed-layout opcodes; explicit baseline references for deltas (never implicit "previous packet"); low-RAM opt-in block compression (e.g., heatshrink / LZ4 block) with hard expanded-size and ratio caps.
  3. **Backward compatibility & namespaces:** Append-only immutable IDs per dictionary edition; 1-bit `must-understand` vs. `safe-to-skip` criticality flag on extensions (failing closed on unknown critical `Emergency` fields); separate `(namespace_id, version)` scoping for fast-churning `Organization` and `Convention` dictionaries; lazy capability announcement in beacons with cold-start fallback to `Core v1 + Emergency v1`.
  4. **Long-term independent decodability:** Pin every dictionary table as canonical text/JSON/Markdown with SHA-256 digests ("Rosetta Stone" snapshots bundled with archival exports alongside raw wire bytes or disassembly); keep declarative presentation tokens layered cleanly outside semantic data; publish a shared language-agnostic Golden Test Vector corpus (`wire hex ↔ canonical JSON ↔ canonical disassembly`, plus malformed/adversarial reject vectors) so Python, C/C++, and future independent decoders prove bit-for-bit equivalence.
- **Decision needed:** Freeze the fixed outer relay envelope, `Core v1` primitive set, criticality/canonicalization rules, dictionary versioning/namespace policy, and initial Golden Corpus before assigning concrete opcode numbers or starting interpreter implementation.

### D-17 — Progressive LoRa imaging: on-demand maps, QSL of the Day, and restricted SAR photos
- **Context:** Rather than sending digitized analog SSTV audio tones over LoRa, digital slow-scan / progressive packetized imaging (SSDV-style ~200–256 B FEC-protected chunks) makes low-bandwidth (~3 Kb/s) RF image delivery practical and resilient to packet loss. Three high-value workflows emerged from December 31 design discussions:
  1. **On-demand map requests from the RadNet main menu:** Callers request weather radar snapshots or topographic map tiles on demand—plus ultra-compact (<200 B) Format Book overlays (pins, search grids, tracks, weather polygons) rendered over pre-cached local offline topo tiles.
  2. **Community "QSL of the Day" broadcast:** Users submit a QSL image through the website, and once approved, the permanent RadNet station broadcasts it over RF so nearby operators can tune in and watch it decode progressively line-by-line.
  3. **Restricted SAR identification photos:** Sending compact (~3–6 KB, ~10–18 s over LoRa) progressive photos of lost, found, or unconscious individuals from cellular dead zones to Incident Command.
- **Why it matters:** Unites genuine field utility (weather radar, topo maps, SAR) with community fun (visual QSL beacons) on one shared packetized engine that rides cleanly over Persistent Resumable Transfers (`PRT-001`–`PRT-019`)—allowing EmComm text alerts to preempt an image mid-stream without losing already-received blocks.
- **Key design questions / guardrails:**
  1. **Strict public vs. restricted lane separation:** Weather maps, topo tiles, and approved QSL of the Day images belong on an unencrypted public lane (usable on Part 15 ISM and, with proper station ID, Part 97 amateur bands). Identifying photos of lost, found, or unconscious people are sensitive PII/SAR data and **must never be broadcast in the clear or sent over Part 97 amateur bands**—they require end-to-end encrypted point-to-point transport (Part 15 ISM / Reticulum / authorized channels), explicit A2 authorization, immediate Bubble POP relay reclamation, and restricted non-public storage with short retention (never appended to a public BBS journal).
  2. **Encoding & airtime fairness:** Use 4–16 color indexed/palette tiles (2–5 KB) or <200 B Format Book overlays for sharp maps/radar without JPEG ringing, and SSDV-style progressive FEC packets for photos; enforce Part 15 dwell-time / channel-fairness pacing so scheduled QSL broadcasts never crowd out interactive callers or emergency traffic.
  3. **Website-to-RF moderation boundary:** Any website-submitted "QSL of the Day" must pass explicit human/SysOp review, metadata stripping (EXIF/GPS removal), and bounded transcoding before reaching the RF transmitter—inheriting PR #12 host protections with zero direct web-to-RF execution.
- **Decision needed:** Confirm the public vs. encrypted-SAR two-lane boundary, choose the progressive packet format (SSDV vs. Format Book image framing over `PRT`), define main-menu map-request UX and offline base-tile caching, and specify the moderation/sanitization pipeline for QSL of the Day broadcasts.
