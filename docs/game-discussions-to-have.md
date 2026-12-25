# Game Discussions to Have

> **Status: OPEN — Working agenda, not ratified design or implementation authorization · TT-0 Uncertified.**
> Companion to [`docs/discussions-to-have.md`](discussions-to-have.md) (`D-01`–`D-16`).
> Grounded in ARC 0007 *RadNet: Worlds Beyond* future research (`session-0007-gamification-research.md`, ratified maxim: **"Make learning an adventure, not an obligation."**), the NecroTechs Engineering Charter (PR #11–#12), and December 2026 design discussions.
>
> Nothing in this document authorizes implementation, production deployment, or expanding Founding Member Alpha scope. Each topic stays `OPEN` until explicitly decided and recorded through ARC / R&I by the Founding SysOp.

## How to use this document

This is a shared starting point for Gerry, Atlas, and collaborators to shape RadNet's games and interactive worlds without losing good ideas while core Bedrock, A1, and A2 foundations are still being built. Pick any item by ID (`G-01` through `G-10`), record ratified decisions in ARC, and update its status here.

## Non-negotiable guardrails (already ratified)

Before diving into mechanics, every game discussion inherits these existing boundaries:
- **Voluntary & strictly non-authoritative:** Game progress never grants station authority, emergency priority, or access to protected data.
- **Host protections inherited (PR #12):** Every game module must inherit RadNet's host protections and justify every additional privilege (*"Before building the treasure room, make sure the damn locks work"*).
- **Emergency traffic wins:** Recreational doors must be cleanly suspendable at any time without impairing core BBS, journal, or EmComm operations.
- **Offline-first & low-bandwidth:** Games must be fun standalone on a single station over plain text (~3 Kb/s LoRa, 36–80 columns) with zero dependency on unqualified federation or cloud services.
- **No dark patterns:** No manipulative engagement traps or real-money mechanics; *"Make learning an adventure, not an obligation."*

## Quick index

| ID | Topic | Focus | Related refs |
| --- | --- | --- | --- |
| G-01 | Node-as-a-Star-System roleplaying galaxy (*Worlds Beyond*) | Core concept / RPG | ARC 0007 `session-0007-gamification-research.md` |
| G-02 | Classic door lineup: text adventures, *SpaceWar / Trek* & craft puzzles | Standalone doors | Terminal v0.2, `radnet/presentation.py` |
| G-03 | Wandering cosmic Goose `-1` (random-cycle encounters & surprises) | Living world / MAS pilot | `radnet/members.py` (`-1`), `radnet/easter_eggs.py`, A2.10.1 |
| G-04 | Local-first play vs. inter-BBS sync (LoRa, bridge, sneakernet) | Multiplayer / DTN | `D-11`, `D-16`, `radnet/bridge.py`, Bubble POP |
| G-05 | System sovereignty, player bases & character portability | Authority / Anti-cheat | *"Identity travels. Authority stays local."*, `D-05` |
| G-06 | Sandbox isolation, module privileges & emergency preemption | Security / Quotas | PR #12, `D-13`, A2.10.1 MAS, `PRT-018` |
| G-07 | Clear fiction vs. operations framing (no false alerts) | Safety / EmComm | Charter, SentinelLink boundaries |
| G-08 | Narrow-terminal, ~3 Kb/s LoRa & disconnect-resilient UX | Accessibility / RF | `radnet/presentation.py`, `radnet/telnet.py` |
| G-09 | Living Archive integration, player consent & voluntary recognition | Preservation / Community | `docs/v08b-design.md`, `session-0007-living-archive-research.md` |
| G-10 | Sequencing & smallest playable walking skeleton | Roadmap / Prototyping | `D-15`, ARC 0007 |

---

## 1. World, Genre & Gameplay

### G-01 — Core vision: Node-as-a-Star-System roleplaying galaxy (*Worlds Beyond*)
- **Context:** Rather than a pure spreadsheet/economy grind, the target concept is a persistent, roleplaying-forward exploration galaxy (inspired by *TradeWars 2002*, *LORD*, and classic text adventures) where **every real RadNet station is its own Star System**, and **discovered nodes become charted systems and player bases/outposts**.
- **Why it fits RadNet naturally:**
  - Real-world RF and network topology become in-universe physics: direct LoRa neighbors act as nearby systems with live subspace beacons, while stations reached via `radnet-bridge`, AXiS/3K, or sneakernet couriers become deep-space frontier systems.
  - Standing up a new physical LoRa node in a town literally adds a new explorable star system to the galaxy; making real First Contact charts it.
- **Questions to discuss:**
  - What is the core loop of a single play session (e.g., 5–15 minutes / bounded daily turns: explore sectors, interact with station lore/NPCs, build/upgrade an outpost, run a mission, trade or hail a neighbor)?
  - How much of a Star System is hand-authored by its SysOp (system description, factions, docking rules, encounters) vs. procedurally generated from a deterministic seed?
  - What makes a discovered-node "base" meaningful—storage cache, repair/refuel bay, sensor relay, local guild hall, player logbook?

### G-02 — Classic door lineup: text adventures, *SpaceWar / Trek*, and learning puzzles
- **Context:** Alongside the overarching Star System RPG, there is interest in classic BBS doors: interactive text adventures, a *SpaceWar / Super Star Trek*–style space game, and optional educational/craft puzzles.
- **Why standalone doors matter early:** They deliver immediate fun on a single offline station with zero dependency on multi-station sync, and they exercise RadNet's module/sandbox contract with small, bounded state machines.
- **Candidates to consider:**
  1. **Turn-based *SpaceWar / Super Star Trek*:** Classic 8×8 quadrant / 8×8 sector ASCII grid, warp/impulse movement, energy allocation, shields, phasers/torpedoes, sensor scans, and system damage reports—clean in 36–80 columns with optional ANSI and tiny per-turn bandwidth.
  2. **Interactive fiction / text adventures:** Compact declarative story/room format (reusing plain-text or Format Book conventions) so community members can author adventures without writing Python code.
  3. **Craft & radio-lore puzzles:** Optional scenario doors teaching RF propagation, packet debugging, archival recovery, or emergency comms etiquette (*"Make learning an adventure, not an obligation"*).
- **Questions to discuss:** Should *Trek*-style tactical encounters live as a standalone door, as a combat/exploration subsystem inside *Worlds Beyond*, or both? Which single door should be the first prototype?

### G-03 — Wandering cosmic Goose `-1`: random-cycle encounters and surprises
- **Context:** On unpredictable cycles, an unregistered vessel (`ID: -1`, Goose) drops out of subspace near a player or station. If the player figures out what Goose wants—a Marshmello, a salvaged data reel, a spare LoRa crystal, a QSL stamp from another node, or the answer to a short riddle—Goose leaves behind a surprise; otherwise he honks disapprovingly and jumps back into hyperspace.
- **Why this is doubly valuable:**
  - **Gameplay delight:** Gives even solo offline stations unpredictable charm, humor, and word-of-mouth mystery. Once multi-station sync exists, Goose can leave a rumor trail across nodes (*"Last spotted in System SharkDeck 2 cycles ago"*).
  - **Architectural pilot:** `-1` is *already* the only ratified reserved system principal in `radnet/members.py`. Scoping Goose `-1` under an A2.10.1 YAML Machine Account Specification (MAS) with strictly bounded game-only privileges makes a fun, low-risk testbed for machine-account enforcement.
- **Questions to discuss:** What pool of requests and surprises feels rewarding without unbalancing the game (e.g., hidden star-chart coordinates, quirky ship modules, ASCII collectibles, Living Archive lore fragments, *Order of the Broken Goose* nods)? Should encounters be deterministic per cycle/seed or stateful per player?

---

## 2. Multi-Station Topology, Sovereignty & Fair Play

### G-04 — Local-first play vs. inter-BBS synchronization (LoRa, bridge, sneakernet)
- **Context:** Classic FidoNet inter-BBS leagues (*BRE*, *SRE*, *Inter-BBS LORD*) proved that rich multi-node games work brilliantly over nightly batch links. RadNet's real transports (~3 Kb/s LoRa, `radnet-bridge v1`/v2, Bubble POP, and sneakernet Courier Mode) are delay-tolerant by nature.
- **Design opportunity:** Treat link latency as **in-universe subspace travel time**—sending a probe, cargo shipment, QSL greeting, or ship jump to another station rides a compact Format Book packet (`D-16`) via Bubble POP (`BPT-001`–`BPT-010`) or a bridge bundle, arriving when the real link next syncs.
- **Questions to discuss:**
  - What exact minimal inter-node game messages are worth supporting first (e.g., System Beacon / Star Chart card, Subspace Rumor / Goose Sighting, Cargo/Trade Manifest, Ship Transit)?
  - How should a player's experience stay fun while waiting on a remote link (e.g., playing locally on home/cached systems while probes or trade vessels are in transit)?
  - Should inter-BBS game packets ever travel over AXiS/3K bridges too?

### G-05 — System sovereignty, player bases, and character portability
- **Context:** RadNet's ratified maxim ***"Identity travels. Authority stays local."*** maps directly onto a galaxy of sovereign star systems with no central game server.
- **Design tension:** Without a central server, a malicious or buggy station could try to mint infinite credits or clone ships before "jumping" them to a neighbor.
- **Options / trade-offs:**
  1. **System-local economies & bases, portable identity & logbook:** Credits, inventory, and bases stay authoritative on the station where they exist; what travels across stations is the player's permanent UUID, QSL/discovery stamps, ship log, and explicitly signed station-to-station trade receipts (accepted only from peers a SysOp chooses to trust).
  2. **Signed transit manifests with local validation caps:** A receiving station caps or inspects imported cargo/ship attributes against its own local rules (fail-safe sovereignty).
- **Questions to discuss:** What travels with a character across systems, what stays strictly local to each star system, and what anti-duplication / replay rules apply to cross-station ship or cargo transfers?

---

## 3. Safety, Isolation, Accessibility & Archival Policy

### G-06 — Sandbox isolation, module privileges, and emergency preemption
- **Context:** PR #12 requires every module to inherit host protections and justify every additional privilege. ARC 0007 requires strict isolation from credentials/journals and instant preemption for emergency traffic.
- **Non-negotiable engineering boundaries to design:**
  - **Dedicated game storage:** Separate SQLite database or strictly isolated tables—zero access to `credentials_v1`, `recovery_codes_v1`, `a2_*`, or private `CaptainsLog` records.
  - **Hard resource & storage quotas:** Bounded turn history, bounded save-file size, bounded CPU/memory per turn (protecting SBC SD cards and `PRT-018` EmComm storage reserves).
  - **Clean suspend switch:** One SysOp/EmOps toggle pauses all game doors cleanly (preserving last committed turn) whenever a station shifts to emergency posture.
- **Questions to discuss:** Separate per-game SQLite files vs. a shared `radnet-games.sqlite3`? Exact storage quota defaults for constrained SBCs (WalnutPi / Pi-class)?

### G-07 — Clear fiction vs. operations framing (no false alerts)
- **Context:** Space games naturally feature dramatic language (*"Red Alert"*, *"Distress Signal"*, *"Hull Breach"*, *"Reactor Critical"*), while RadNet and SentinelLink also carry real station diagnostics and future EmComm research.
- **Why it matters:** No operator or caller—especially on a narrow screen or degraded link—should ever confuse fictional game output with a real station fault or emergency broadcast.
- **Questions to discuss:** What mandatory framing convention should every game screen carry (e.g., explicit `[WORLDS BEYOND // GAME]` header/prompt prefix, distinct event kinds excluded from Station Status and EmComm channels, and zero use of operational severity tags like `[CRITICAL]` for fictional drama)?

### G-08 — Narrow-terminal, ~3 Kb/s LoRa, and disconnect-resilient UX
- **Context:** Live NomadNet/LoRa testing showed ~3 Kb/s (~377 B/s), and `radnet/presentation.py` targets layouts down to **36 columns** with plain text as a first-class mode (ANSI stripped automatically below 7,031 bps in `radnet/telnet.py`).
- **Design priorities:**
  - Every game screen, star chart, and *Trek* tactical grid should remain readable in **36–80 column plain ASCII/UTF-8** without relying on cursor-addressing escape codes (keeps screen readers, slow modems, and narrow Cyberdeck displays happy).
  - **Atomic per-turn saves:** If a LoRa caller drops carrier mid-menu or mid-combat, reconnecting resumes cleanly at the last committed turn—no lost progress and no half-applied state.
- **Questions to discuss:** Should tactical grids adapt layout automatically below 40 columns (e.g., compact sector list vs. 8×8 grid), and what per-screen byte target should we aim for over LoRa (e.g., ≤ 512 bytes per normal turn screen)?

### G-09 — Living Archive integration, consent, and voluntary recognition
- **Context:** ARC 0007 notes that game histories and discoveries may enter *The Living Archive* only with appropriate consent and archival policies, and `docs/v08b-design.md` already outlines voluntary non-privilege recognitions (First Contact QSL, milestone cards/stickers).
- **Questions to discuss:**
  - Opt-in player chronicles (e.g., publishing a completed expedition log or newly charted star-system history to a station's public archive) with explicit `[FICTION / WORLDS BEYOND]` provenance so game lore never blurs into real-world Captain's Log records.
  - How voluntary recognitions (like digital QSL stamps or *Order of the Broken Goose* honors) interact with game milestones without turning play into an obligation or conferring administrative privileges.

---

## 4. Sequencing & First Playable Step

### G-10 — Choosing the smallest playable walking skeleton
- **Context:** Games stay deferred until Operation Bedrock, A1/A2 foundations, and the module privilege model (`D-13`) are solid. Planning the first tiny vertical slice now keeps scope grounded when that gate opens.
- **Candidate Walking Skeleton (strictly local, zero federation):**
  1. One sandboxed game module with a minimal A2.10.1 YAML MAS manifest and isolated SQLite state.
  2. One Star System (the local station itself) with SysOp-authored lore, a small text-adventure exploration loop, and a player outpost/base.
  3. One compact turn-based encounter mode (a *Trek*-style tactical scan/skirmish **or** a text-adventure mission).
  4. Local random-cycle **Goose `-1`** visits with a small table of requests and surprises.
  5. Full plain-text 36-column rendering, atomic turn persistence, clean suspend switch, and unit/disconnect-resilience tests.
- **Decision needed:** Does this walking skeleton match the vibe you want first, or would you rather start with a standalone classic door (e.g., *Super Star Trek* or a single text adventure) before building the Star System RPG shell?
