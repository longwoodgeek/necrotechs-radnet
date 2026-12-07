# S005 — Tricentennial preservation checkpoint

**Evidence correction, Dec 7:** The earlier claim of direct re-fingerprinting of all five uploaded files was unsupported by recorded byte-level tool execution. The sizes and hashes in the prior revision are withdrawn as verified evidence; retain that revision as history, not as an authoritative manifest. Recompute from original bytes or operator-side SHA-256 output before accepting fingerprints.

December 7, 2026. Operator-executed regression evidence, isolated AWS checkout. Linux x86_64 / Python 3.13.5 previously observed. Integration head independently read back: 95a65c4a04e36feb69e5b80e80eacdb1e4c3a0b6. Exact tested checkout provenance remains to be confirmed if not shown alongside the raw logs.

| Intended revision | Result | Seconds |
|---|---:|---:|
| 69896c6 | 283/284 | 95.168 |
| 01e6b9b | 284/284 | 95.911 |
| 51088eb | 289/289 | 95.179 |
| a41f842 | 295/295 | 96.560 |
| 95a65c4 | 300/300 | 95.528 |

Fingerprints pending direct verification. Raw files are not included in this commit: repository is public and exact raw-byte transfer from attachment runtime to GitHub has not been completed. Preserve original uploads; do not equate manifest with raw archive. Initial 295-test run at 5bc270a reported one casing failure, screenshot only, raw log absent. Retain negative evidence. No tests executed during this preservation step. Simulation metrics are not RF evidence.

Engineering: REC-014 validated, REC-013 database opening and shared log chain protection validated by operator regression. Recovery workflow and scaling benchmarks remain open. REC-010/011 then REC-012 next, followed by session protection, bridge integrity, evidence/performance and independent interoperability. Gerry approved sequence Dec 7. No production acceptance, deployment, PR closure or Phoenix resumption. FECC construction delegated separately; transport research preserved in prior addendum. Requirements drive tests, not counts.

Diaries 107–108 preserved from visible original conversation. Historical recovery gaps remain; no renumbering. Documentation-only checkpoint, no release tag or certification implied.
