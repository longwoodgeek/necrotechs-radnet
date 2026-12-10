# ARC 0008 — A2 engineering requirements and acceptance register

2026-12-10 | ACTIVE by explicit Next Session instruction | TT-0 Uncertified

Source: session-0007-a2-authorization-design.md (13 ratified decisions), session-0007-closure-session-0008-handoff.md and tiered qualification. This register derives acceptance criteria from ratified policy; implementation choices marked PROPOSED remain unapproved. Test IDs are planned cases, not executed tests or a promised count.

## Resume gate

GitHub feature/authenticated-sessions HEAD at opening: 7a4bea91e16356669f149a18cc3e8df8f954e187. Compare against tested 72f9b611a8aa7091b9e29f961b60e6d63d11cb1e returned 22 ahead, eight Markdown files only in cumulative diff. Last observed AWS qualification 500/500 in 247.586s. Local checkout ~/radnet-reconciliation-s005 current SHA and cleanliness OPEN, operator verification required before checkout or execution. No fresh tests run. First Contact separate worktree and service unchanged; peer evidence still open in available record. No production activation, main merge or remote credential exposure.

## Traceability register

Each row lists a requirement family and planned acceptance cases. All cases OPEN until executed against identified implementation SHA. IDs identify test families, not test counts.

| ID / source | Acceptance criteria / planned test IDs | Dependencies / unresolved design |
| --- | --- | --- |
| AUTH-01 / A2.1 | T01a role and individual grants independently permit exact action within scope; T01b composed roles do not imply unrelated rights; T01c identity alone and foreign authority deny | Canonical role mappings, grant schema |
| AUTH-02 / A2.2 | T02a empty or unknown permission denies; T02b applicable denial overrides all grants; T02c irrelevant denial does not override valid scoped grant; T02d expired/invalid session and locked/suspended/revoked account deny, including founder | Session context, authoritative reads, denial administration |
| AUTH-03 / A2.3 | T03a grant requires distinct delegation authority and contained effective scope; T03b self-escalation, unauthorized redelegation and indirect role escalation deny; T03c moderator removal or equivalent denial prohibited | Delegation graph, scope containment, protected operations |
| AUTH-04 / A2.4 | T04a legitimate grants survive ordinary departure; T04b affected suspect grants suspended; T04c invalid grants denied; T04d provenance and review retained without imputing recipient misconduct | Incident selection, quarantine, downstream dependencies and review authority |
| AUTH-05 / A2.5 | T05a persistent and bounded grants distinct; T05b exact expiry denies during live session; T05c no self-extension or delegated lifetime beyond issuing ceiling; T05d uncertain time/restart/rollback cannot extend; T05e history preserved | Trusted time and renewal policy |
| AUTH-06 / A2.6 | T06a same human in two sessions or system identity cannot satisfy independent approval; T06b changed parameters, expired or revoked approval deny; T06c single-operator policy not represented as dual approval | Operation classification, approval lifetime, independence and replay handling |
| AUTH-07 / A2.7 | T07a exact action and stable resource match; T07b rename preserves identity; T07c movement cannot silently expand rights; T07d delete/recreate cannot revive rights; T07e ownership resolved authoritatively | Stable identifiers, resource catalog and containment |
| AUTH-08 / A2.8 | T08a protected change and required audit commit together; T08b failure rolls back protected change; T08c provenance attributable and secrets excluded; T08d audit access restricted and refusals bounded | Durable transaction, retention, storage exhaustion and emergency policy |
| AUTH-09 / A2.9 | T09a founder identity unchanged after authorized succession; T09b successor acts under own identity; T09c inactivity and external station claims do not grant governance; T09d unauthorized transfer denies | Succession ceremony and protected recovery |
| AUTH-10 / A2.10 | T10a system principal cannot human-login, impersonate, delegate or approve as human; T10b only explicit capability executes; T10c disabled application denies | Trusted execution context and capability isolation |
| AUTH-10M / A2.10.1 | T10Ma missing, malformed, unapproved or changed manifest denies; T10Mb application cannot alter authoritative manifest; T10Mc external enforcement constrains action, scope and operating conditions | YAML schema, bounded safe parsing, approval and activation, sandbox/isolation |
| AUTH-11 / A2.11 | T11a catalog recognizes approved service.resource.action identifiers only; T11b guest/member/moderator/SysOp/governing distinction and composition; T11c historical designation not a permission | Exact mappings and public access context; specialist roles deferred |
| AUTH-12 / A2.12 | T12a common station-local mechanism used by every enabled protected path; T12b concurrent revocation/expiry/disconnect cannot allow stale authorization; T12c DB failure denies; T12d operation and audit atomic or qualified equivalent; T12e selected mutants detected and existing regressions pass | Transaction model, lock ordering, integration inventory and qualification |

## Initial code review and proposed first slice

Reviewed radnet/sessions.py, radnet/members.py and radnet/boards.py interfaces. Sessions.validate returns a member UUID after a separately committed generation read, not a permission or transaction-bound authorization. Members uses SQLite WAL and BEGIN IMMEDIATE; Boards performs journal writes through its own transaction. A prior session check followed by a separate protected write is not sufficient. A transaction held on one database does not by itself make a separate journal/audit commit atomic. Existing APIs are trusted-local and must not become remote authorization paths by assumption.

PROPOSED first slice: a local-only policy decision core, using synthetic immutable fixtures and explicit known action/resource identifiers, initially exact scope matching (no implicit hierarchy). Test role/grant composition, applicable denial, unknown identifiers and invalid context states. This is a policy logic experiment, not an authoritative enforcement engine; do not expose its Boolean result as a bearer proof or protected mutation API. No actual role mappings, machine capabilities or operational privileges activated. Time, delegation, approval and resource hierarchy features remain disabled until designed; unsupported conditions deny. Before integration, settle authoritative policy storage, transaction and lock ordering, session incarnation/expiry validation, resource identity and durable audit, then test real database interleavings and failure paths. Existing session and membership APIs must not silently bypass these boundaries.

Alternative transaction designs for review: one authoritative database transaction for protected registry-local operations and audit; for journal operations either reviewed co-location/migration or qualified durable coordination. Do not assume SQLite WAL attached-database writes are crash-atomic across files. Do not migrate or activate any production data without explicit approval.

## Qualification sequence

T1 focused tests every executable change; T2 related components/integration; T3 adversarial, failure, concurrency and mutation cases; T4 full instrumented regression at qualification gates; T5 platform/resource/load/independent review. Preserve actual test SHA, command, platform, runtime, clean tree, warnings and limitations. No implementation or qualification claim from this register. Proposed Operation AEGIS name remains unratified.
