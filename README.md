# NecroTechs RadNet

**Resilient communications. Community. Digital preservation.**

*The Network Remembers.*

RadNet is an experimental, offline-first bulletin board system (BBS) and communications research project from NecroTechs. Inspired by traditional BBS communities, it aims to make useful local information, conversation and preservation accessible over ordinary networks and constrained links, including low-bandwidth radio.

> **Development status — December 10, 2026: TT-0 Uncertified.** RadNet is not an emergency service, certified radio product, production security platform or guarantee of communications availability. Use isolated development data and trusted test environments.

## Where we are today

| Area | Current status |
|---|---|
| Local BBS | Local terminal menus, boards, posts, replies and station information demonstrated |
| Preservation | SQLite event journal, content hashes, Captain's Log revisions and export |
| TCP/Telnet and modem access | Experimental read-only remote access; unauthenticated remote writes prohibited |
| Interoperability | Experimental JSON Lines board exchange with independent AXiS BBS software |
| Membership and authentication | Trusted-local development branch; persistent identities, credentials, recovery and bounded sessions tested |
| Authorization | Architecture ratified; engineering requirements being developed; not yet implemented |
| Emergency communications | SentinelLink and FECC research; not an operational emergency service |

### Branches and evidence

- **main:** Operation Phoenix integration, including the experimental board bridge and read-only terminal safeguards. The December integration baseline is `eea364cc9dfec800b3f3df39290b48aef5a4d8e6`. This is not a production release.
- **[feature/authenticated-sessions](https://github.com/longwoodgeek/necrotechs-radnet/tree/feature/authenticated-sessions):** active membership, authentication and authorization engineering. On December 8, the isolated AWS Debian development checkout passed **500/500** instrumented regression tests in **247.586 seconds**, at exact SHA `72f9b611a8aa7091b9e29f961b60e6d63d11cb1e`, with no matching resource-warning lines in the recorded audit. [Qualification evidence](https://github.com/longwoodgeek/necrotechs-radnet/blob/feature/authenticated-sessions/docs/evidence/session-0007-a1-sessions-full-qualification.md). This result applies to that tested development baseline, not main or a production release.
- **Operation First Contact:** a real AXiS bundle was imported into an isolated RadNet journal, and a reply exported with its parent origin preserved. Independent receipt/import and subsequent duplicate, echo and persistence checks remain pending in the recorded evidence. [Inbound evidence](https://github.com/longwoodgeek/necrotechs-radnet/blob/feature/authenticated-sessions/docs/evidence/2026-12-09-operation-first-contact-inbound.md) · [Outbound evidence](https://github.com/longwoodgeek/necrotechs-radnet/blob/feature/authenticated-sessions/docs/evidence/2026-12-09-operation-first-contact-outbound.md).
- **ARC Session 0008:** thirteen authorization architecture decisions are ratified, covering scoped roles, default deny, delegation, expiration, independent approvals, resource boundaries, audit, succession, machine capabilities and YAML Machine Account Specifications (MAS). [Architecture](https://github.com/longwoodgeek/necrotechs-radnet/blob/feature/authenticated-sessions/docs/arc/session-0007-a2-authorization-design.md) · [Engineering requirements](https://github.com/longwoodgeek/necrotechs-radnet/blob/feature/authenticated-sessions/docs/arc/session-0008-a2-requirements-register.md).

Authentication is not authorization. Remote credential entry over plaintext Telnet is not supported. Imported authors and origins remain unverified; content hashes are not signatures. The bridge is file exchange, not live authenticated federation. Do not expose private journals or use production data for experiments.

## Development and contribution

Use a clean, isolated checkout and disposable test databases. From the repository root, with an up-to-date Python 3.11 or newer (CI targets 3.11 and 3.14), the existing regression suite can be run with:

```sh
python3 -m unittest discover -s tests -v
```

For exact commands and scope, consult the branch-specific evidence and [tiered qualification workflow](https://github.com/longwoodgeek/necrotechs-radnet/blob/feature/authenticated-sessions/docs/arc/session-0007-tiered-qualification.md). Passing tests alone does not establish certification, radio reliability or security of a deployed service.

RadNet welcomes curiosity, learning and responsible contributions, including documentation, reproducible bug reports, preservation and testing. Human-readable specifications are a design priority. See [CONTRIBUTING](CONTRIBUTING.md) and [SECURITY](SECURITY.md). Privileged access requires explicit authorization, not merely participation.

## Historical experiments and field evidence

The original field prototype combines [Reticulum](https://reticulum.network/), [LXMF](https://github.com/markqvist/LXMF), [RNode](https://unsigned.io/rnode/) and [NomadNet](https://github.com/markqvist/NomadNet). These experiments are distinct from the native RadNet BBS and its current software qualification.

**What we've demonstrated (operator-observed, November 2026):**

- Two-way Reticulum/LXMF connectivity between a portable laptop + Heltec V3 RNode and a SharkDeck/WalnutPi + LilyGo RNode, using approximately 915 MHz LoRa.
- Successful browsing of NomadNet Pocket BBS content over radio in indoor tests through one and then two walls.
- Operator-reported message delivery at an estimated **~200 ft / ~61 m** with an apartment building and HVAC obstacles between stations; not a surveyed distance or statistically measured reliability result.
- An operational, Wi-Fi-isolated radio/BBS host during the initial field tests (its wall clock was **not synchronized**, and is not valid for RTT claims).

**Measurement update (November 11):** [LinkProbe indoor and outdoor LP-007 results](docs/field-tests/2026-11-11-linkprobe.md) records 30/30 unique application probes acknowledged: 20 indoors plus 10 at an operator-estimated ~200 ft with building and HVAC obstructions. Receiver-reported RSSI/SNR, round-trip latency and paced goodput are documented. Small sample; route isolation and deployed-code provenance remain unverified.

**What has NOT been demonstrated:** maximum on-air throughput; guaranteed range; independent FCC compliance certification; emergency-service reliability; fully validated infrastructure failover.

**Local core validation (November 13):** [MacBook Pro report and reproduction steps](docs/validation/2026-11-13-macbook-pro.md): successful boot, first SQLite message by Longwood, retrieval, two content-hash PASS checks, and **12/12 tests** (5 core, 2 boot, 5 LinkProbe) in **0.025s**, using Python 3.14.6 and Git 2.50.1. Local software/simulation evidence only; hashes do not authenticate authors. [Core CLI guide](docs/radnet-core-v0.1.md).

**Local boards v0.3:** [Usage, limits and validation](docs/boards-v0.3.md). Board creation, posts and replies are local only, with unverified author labels and no authentication or authorization. The operator reported 22/22 tests and restart/reply persistence on the MacBook; follow-up presentation regressions bring the separately executed development suite to 26 tests. This historical local-board milestone predates the experimental remote listener; no emergency dispatch.

**Captain's Log v0.4:** [Local archival logbook, provenance, limits and validation](docs/captains-log-v0.4.md). Create entries, retain originals through corrections, browse revision history, search all revisions and export without overwriting files. Operator identities and clocks remain unverified; no network transport.

## Start here

| Topic | Document |
|---|---|
| How the prototype fits together | [Architecture](docs/architecture.md) |
| FECC Core, CyberDeck and Link common framework | [FECC Unified Field Guide v0.1](docs/fecc/FECC-GUIDE.md) |
| FECC/SentinelLink research | [Research log and experiment protocol](docs/research/README.md) |
| First FECC architecture research entry | [FEC-R-2026-001](docs/research/2026-11-10-fecc-baseline.md) |
| Reproducible observations and caveats | [Field tests](docs/field-tests/2026-11-08-radio-tests.md) |
| Historical incident and recovery | [Operation Phoenix](docs/recovery/operation-phoenix-2026-11-09.md) |
| Roadmap and proposed tools | [Roadmap](docs/roadmap.md) |
| Terminal listener for telnet and LFD3K-SM modem callers (experimental, opt-in) | [Terminal listener](docs/terminal-listener-lfd3k-sm.md) |
| AXIS connector: offline board bridge bundle (experimental) | [radnet-bridge v1](docs/axis-bridge-bundle-v1.md) |
| Experimental HaLow + LoRa heartbeat / SAR connectivity | [Dual-radio field-node concept](docs/concepts/halow-lora-sar-node.md) |
| Radio/regulatory caution | [Radio safety notes](docs/radio-and-regulatory-notes.md) |
| Values, attribution and AI transparency | [Engineering charter](docs/engineering-charter.md) |
| Contributing and reporting vulnerabilities | [CONTRIBUTING](CONTRIBUTING.md) · [SECURITY](SECURITY.md) |

## Design priorities

1. **Transport neutrality:** use networks that are actually available—radio, LAN, or other Reticulum-compatible media—without conflating a message's transport with endorsement of its contents.
2. **Preservation first:** protect identities, logs, and source material; retain raw evidence privately and publish accurate, reviewed summaries.
3. **No fabricated benchmarks:** report configured rates as configured rates; capture measured throughput, latency and delivery only after actual tests.
4. **Human-controlled emergency workflows:** no automated process should claim emergency authority without explicit, accountable policies and safeguards.
5. **Accessibility and cost:** favor repairability, low-cost proven hardware, readable local interfaces, and low-energy field operation.

## Related projects and future research

- **RadNet field node:** prototype demonstrated; a later SD-card filesystem incident required preservation and repair (see recovery log).
- **LinkProbe:** experimental, operator-reported patched v0.1.1-dev used for three documented indoor runs (20/20 unique ACKs). Counts/medians checked against CSV and screenshots; repository/deployed source equivalence and LoRa-only route proof remain pending. LP-007 now has ten acknowledged probes at the operator-reported obstructed outdoor position; release qualification remains pending.
- **FECC/SentinelLink:** design-stage concepts; no certified or deployed regional emergency service.
- **GNSS/offline time:** proposed, not yet installed or proven on the SharkDeck host.
- **HaLow + LoRa SAR connectivity:** early research concept only; neither deployed nor tested for rescue use.

- **Living Archive and Worlds Beyond:** proposed community history, preservation and educational door-game research; not implemented. See [Living Archive](https://github.com/longwoodgeek/necrotechs-radnet/blob/feature/authenticated-sessions/docs/arc/session-0007-living-archive-research.md) and [gamification research](https://github.com/longwoodgeek/necrotechs-radnet/blob/feature/authenticated-sessions/docs/arc/session-0007-gamification-research.md).
- **NecroTechs Noosphere:** proposed umbrella vision for independent, cooperating tools; not a deployed platform.

## Independent projects and acknowledgments

Reticulum, LXMF, RNode, NomadNet, and third-party hardware are independent projects; NecroTechs does not claim authorship or affiliation. See their own documentation and licenses.

RadNet project engineering and observations are led by Gerry Martin / LongwoodGeek, with openly acknowledged AI-assisted research, drafting and development. Thanks to Rev. J. Money and the AXiS/LFD3K-SM collaboration for independent interoperability and modem contributions. All field observations and real-world decisions require human verification. Our guiding principles are documented in the [Maxims of the NecroTechnicians](https://github.com/longwoodgeek/NecroTechs-Protocols/blob/main/docs/arc/MAXIMS.md).

## License

Documentation and original example code in this launch kit are made available under the [MIT License](LICENSE), unless separately noted. Third-party projects retain their own licenses.
