# ARC D-01.2 — Hybrid station storage and self-documenting archives

**Ratified by Founding SysOp #0 · December 23, 2026 · TT-0 Uncertified**

A future archivist must be able to understand and reconstruct the permitted history offline even if RadNet, its source code and its maintainers are unavailable. This decision extends [D-01.1](d-01-1-journal-reconstruction.md).

## Option C — Hybrid storage

| Store | Responsibility | Recovery boundary |
| --- | --- | --- |
| `station.db` | Authoritative Event Journal and rebuildable operational tables for boards, threads, revisions and other journal-derived views | Commit each event and its corresponding operational changes together or roll both back. The journal alone must suffice to rebuild these views. |
| `registry.db` | Private membership, credentials and governing authority | Recover separately. Replaying history must never reissue authority. |
| `cache.db` (optional) | Disposable search indexes, statistics and other generated data | Loss may affect performance. No unique content or permissions may depend on it. |

D-04 still governs how authorization, required audit and a content change can succeed or fail together across stores. Co-locating journal and operational tables resolves only the station-side transaction.

## Dedicated archival export

Export the permitted journal history and the documentation needed to interpret it. Apply privacy, suppression and retention rules to every representation, including metadata. Exclude private registry data, credentials, sessions, authority records and raw database files. State the scope of the export and identify gaps without disclosing withheld content. A selective export can reconstruct only its declared scope.

Each archive must include the following.

- **Human-readable records** with stable identifiers, readable content, chronology and historical context.
- **Machine-readable structured records** representing the same permitted events and relationships.
- **Format specifications** explaining encodings, field types, record boundaries, ordering and how to interpret missing or unknown values.
- **Relationship definitions** covering boards, replies, revisions, corrections, provenance and unresolved references. Explain how to distinguish local receipt order from claimed event time.
- **Integrity manifests** identifying the files, verification algorithms and expected values. Document how to check them and what those checks establish.
- **A plain-text recovery guide** explaining where to start, how to verify the archive and how to reconstruct a thread and its revisions using ordinary tools offline.
- **Originating software version and schema documentation** sufficient to interpret this particular export. Include the documentation in the package so that links and live services are optional.

## Proposed qualification exercise

Give an independent reader only the archive and general-purpose offline tools. Ask them to verify the files, reconstruct a thread containing an imported reply and a correction, explain a missing reference and identify the export’s limits. Compare both representations with an independently prepared expected history. Repeat with a missing or altered file and check that the discrepancy is reported. Separately test loss of the cache and operational tables under D-01.1.

## Remaining work

[Discussion D-01](../discussions-to-have.md) continues with legacy migration and bridge batching. [D-01.3](d-01-3-continuity-and-repair.md) defines verification and continuity policy. Exact export formats, tooling and qualification remain open. This decision records requirements only. It performs no migration and authorizes no publication.
