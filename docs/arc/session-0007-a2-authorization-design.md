# ARC 0007 — A2 Authorization architecture

2026-12-09 | A2.1 through A2.12 (including A2.10.1) DECIDED by Founding SysOp #0 | TT-0 Uncertified

## A2.1 — Hybrid roles and scoped permissions

Founding SysOp #0 explicitly ratified: "R&I A2.1: Hybrid roles and scoped permissions".

Adopt standard role permission sets with additional explicitly delegated permissions and resource-specific restrictions. Separate identity, role, permission and execution-time authorization. Multiple roles can express separate responsibilities rather than a single mandatory hierarchy. Exact role definitions, permission assignments, conflict resolution and delegation rules remain proposed until ratified.

Preserve existing governance: permanent station-local human numbers, founder #0, negative non-login system principals, Goose -1 function-restricted, moderators may receive bounded grant authority but not permission removal, founder retains ultimate local governance and high-risk authority. Member numbers alone are not permission checks. Federated identity does not transfer local authority. Emergency operations responsibilities are separate from ordinary community responsibilities; exact design remains open.

## Security boundaries

A1 authentication supplies identity context, not permission. Every protected action must evaluate current actor eligibility, session validity, local authority and target scope at the execution boundary. A prior session validation or cached role alone is insufficient. Atomic authorization across membership registry and journal remains OPEN. No interactive system login or implicit administrative rights for machine identities.

## A2.2 — Permission precedence (ratified 2026-12-09)

Default deny. A role or valid explicit grant may authorize a specific action within its scope, subject to applicable restrictions. Explicit applicable denial overrides permission grants; suspension, revocation, security lock and invalid sessions cannot be bypassed by role or grant. No authority by omission, unknown permission or foreign role. Define explicit deny administration and founder safeguards before implementation; do not create a generic founder bypass.

## Remaining work

Role matrix, permission identifiers, scope model, conflict rules, delegation bounds, founder succession and lock recovery, system capability assignments, audit, transactional enforcement, qualification and remote transport integration. Existing A1 and First Contact boundaries unchanged. No executable change, main merge, remote credential exposure, or production deployment authorized.

Companion ratified maxims: Authentication proves identity. Authorization grants action. Authority grants responsibility, not immunity. Identity travels. Authority stays local.

Founding SysOp #0 explicitly ratified A2.2: "Default deny, with explicit applicable denial overriding permission grants." This applies to protected human actions; guest and system application contexts require separate design. Administrative control of denials, founder safeguards, delegation constraints and atomic enforcement remain open. No executable changes authorized.

## A2.3 — Bounded delegation without privilege escalation (ratified 2026-12-09)

Founding SysOp #0 explicitly ratified A2.3 including its companion maxim: **Authority may be delegated, but never multiplied by delegation.**

- Exercising a permission and granting it to another principal require separate authority.
- A delegation must remain within the actor's currently effective and explicitly delegable action and resource scope. No self-escalation or unauthorized redelegation, including through role assignment or indirect grant chains.
- Preserve existing moderator grant-only boundaries: moderators cannot remove permissions or use explicit denials or equivalent indirect operations to circumvent that restriction.
- Protect founder governance from unauthorized delegated changes; no generic member #0 authentication or authorization bypass.
- Audit grants, denials and removals with actor, target, scope and outcome. Exact audit durability and atomic enforcement remain open.

Administrative permission identifiers, protected founder operations, succession, downstream grant validity after loss of delegator authority, scope containment, and enforcement transaction design remain OPEN. No executable changes, production deployment, or changes to First Contact authorized.

## A2.4 — Context-aware delegation continuity with auditable provenance (ratified 2026-12-09)

Founding SysOp #0 explicitly ratified A2.4 including its companion maxim: **Authority has provenance. Preserve it.**

A legitimately issued grant becomes a recorded act of station authority rather than a perpetual dependency on the individual grantor. Ordinary resignation, retirement or role reassignment does not itself invalidate existing valid grants. Security compromise or abuse of delegated authority requires suspension of affected grants pending authorized review. Fraudulent or otherwise invalid original grants confer no legitimate authority and must be invalidated. Do not infer recipient misconduct from the grantor's misconduct alone.

Preserve grant provenance: issuing principal, recipient, time, authority under which issuance occurred, permission and resource scope. Preserve historical evidence and review outcomes rather than silently rewriting the record. Existing explicit denials, account eligibility checks, session validity, grant restrictions and scope limits continue to apply. Continuity is not permission to bypass expiration or explicit revocation.

Exact quarantine mechanism, affected-grant selection (including downstream chains), review authority, reinstatement, audit durability, and atomic enforcement remain OPEN. No executable changes, production deployment, or changes to First Contact authorized.

## A2.5 — Explicit authority lifetimes with automatic expiration (ratified 2026-12-09)

Founding SysOp #0 explicitly ratified A2.5 including its companion maxim: **Temporary responsibility should not become permanent authority by neglect.**

Support persistent and time-bounded permissions with lifetime explicitly established at issuance. Persistent and fixed-duration permissions form the initial design foundation. Scheduled, incident-bound and single-use authority remain future design and qualification work.

- Enforce expiration at the execution boundary, including for existing authenticated sessions. Expired authority cannot be exercised; unrelated membership, contributions and recognition remain unaffected.
- Preserve original grants, expiry and subsequent authority changes in historical evidence. Expiration is not erasure.
- Recipients cannot extend their own authority without separate authorization; A2.3 self-escalation restrictions remain in force.
- Delegated temporary permissions cannot outlive the bounded delegable authority under which they were issued. A2.4 continuity does not extend an original lifetime or override explicit revocation or applicable denial. Ordinary personnel changes do not retroactively invalidate otherwise valid grants.
- Unreliable timekeeping must not silently extend temporary privileges.

Trusted time, clock rollback, restart and disconnected-operation behavior, exact expiry representation, renewal procedures, handling of uncertain time, audit durability and atomic enforcement remain OPEN. No executable changes, production deployment or First Contact changes authorized.

## A2.6 — Separation of duties and configurable independent authorization requirements (ratified 2026-12-09)

Founding SysOp #0 explicitly ratified A2.6 including its companion maxim: **No safeguard is independent if the same authority controls both sides.**

Support configurable authorization levels, genuine independent dual authorization where required by policy, and explicitly defined safeguards for single-operator stations. Preserve accountability and prevent silent bypasses. Single-operator safeguards must never be represented as independent two-person authorization.

- Dual authorization requires distinct authorized human identities; multiple sessions of one member or a system application cannot substitute for a second person.
- Approvals must bind to the specific operation and its parameters; changes require new approvals. Revalidate applicable authority, eligibility, scope, expiry and operation integrity at execution.
- Proposed classifications: routine (one authorized operator), elevated (fresh authentication), critical (independent dual authorization), foundational (protected governance procedure). Exact classifications, operation assignments and configuration boundaries remain OPEN; no blanket mandatory dual approval for all station administration.
- Single-operator safeguards such as fresh authentication, offline recovery material, documented confirmation and durable audit evidence are future design candidates, not approved bypass mechanisms. Existing mandatory safeguards must not be silently downgraded or waived by local configuration.

Approval lifetime, independent identity assurance, initiation/approval/execution separation, replay prevention, cancellation, emergency exceptions, audit durability, atomic enforcement and single-operator recovery remain OPEN. No executable changes, production deployment, remote credential exposure or First Contact changes authorized.

## A2.7 — Explicit action and resource-scoped authority using stable resource identities (ratified 2026-12-09)

Founding SysOp #0 explicitly ratified A2.7 including its companion maxim: **Authority without boundaries is authority without restraint.**

Every permission must identify the permitted action and applicable resource scope. Resource identity must be stable and independent of mutable display names. Proposed scope categories are station, service, collection, resource, individual object and personal; exact representations and inheritance rules remain OPEN.

- Renaming a resource must not alter its permission assignments.
- Moving a resource must not silently broaden access. Evaluate changed resource relationships and applicable policy at the execution boundary.
- Deletion and recreation must not resurrect obsolete permissions. Resource identities and lifecycle rules must prevent accidental identity reuse.
- Broader resource scopes do not confer unrelated actions or implicit cross-service authority.
- Personal scopes must resolve ownership from authoritative state, not a client claim.
- A2.2 applicable explicit denial precedence, A2.3 delegation containment, A2.4 provenance and A2.5 expiry remain applicable. A2.6 independent authorization requirements cannot be bypassed by broader scope.

Exact stable identifier formats, resource registry, containment and inheritance semantics, migration and movement procedures, service-specific action catalogs and atomic enforcement remain OPEN. No executable changes, production deployment, remote credential exposure or First Contact changes authorized.

## A2.8 — Durable, attributable and privacy-conscious administrative auditing (ratified 2026-12-09)

Founding SysOp #0 explicitly ratified A2.8 and its companion maxim: **Record the exercise of authority, not the existence of the individual.**

Every exercise of administrative authority must leave attributable durable audit evidence. A protected administrative operation must not succeed without its required audit evidence being durably committed. Use a shared atomic transaction or a qualified equivalent coordination mechanism; separate successful writes alone do not establish atomicity.

- Record administrative changes, moderation, grants, removals, explicit denials, account lifecycle changes, configuration changes, independent approvals and execution outcomes. Security authentication events and restricted audit access require appropriate security auditing. Preserve stable actor and target identifiers, action, scope, authority provenance, outcome and appropriate timing and reason, subject to minimization.
- Ordinary public reading and browsing do not require individual audit trails. Ordinary posting uses message provenance. Avoid unnecessary monitoring; bound and aggregate routine refusals appropriately to resist storage exhaustion.
- Exclude passwords, recovery codes, session secrets and unrelated private communications. Restrict audit access and apply the privacy charter to retention, archival disclosure and redaction.
- Audit records must preserve provenance and accountability without overstating authenticity or tamper resistance. Failed audit persistence must prevent protected administrative success; emergency continuity needs separately ratified design and must not silently bypass mandatory safeguards.

Audit schema, storage and retention limits, tamper detection, external anchoring, restricted access, emergency continuity, failure recovery and atomic enforcement across resources remain OPEN. No executable changes, production deployment, remote credential exposure or First Contact changes authorized.

## A2.9 — Permanent founding identity with protected, explicitly authorized governance succession (ratified 2026-12-10)

Founding SysOp #0 explicitly ratified A2.9 including its companion maxim: **Inherit the responsibility, not the identity.**

Separate permanent founding identity from current governing authority and the controlled transfer of governing responsibility. Member #0 remains the historical founding member; no successor inherits their UUID, number, credentials or personal identity. A successor exercises explicitly established station-local governing authority under their own identity.

- Voluntary succession requires authenticated governing authority and an explicitly authorized transfer procedure.
- Incapacity or death requires a previously established, protected succession procedure; inactivity alone is not permission to seize a station. Absence is not abandonment.
- Preserve founding identity, station identity and governance provenance. Every transfer requires durable attributable audit evidence under A2.8.
- External stations do not automatically acquire authority over an orphaned station. A2.2 denial precedence, A2.3 delegation constraints and A2.6 independent authorization requirements remain applicable; no generic founder or successor authentication bypass.

Exact succession ceremony, eligibility, approval requirements, retirement options, founder lock recovery, contingency recovery materials, authority transfer atomicity and safeguards against unauthorized takeover remain OPEN. Existing founder protections in the membership implementation remain unchanged pending qualified design and implementation. No executable changes, production deployment, remote credential exposure or First Contact changes authorized.

## A2.10 — Function-restricted system principals with explicit, bounded capabilities (ratified 2026-12-10)

Founding SysOp #0 authorized R&I of A2.10 and its companion maxim: **A machine may serve with authority, but it must never manufacture its own.** The SysOp additionally proposed a YAML specification for each machine account detailing what it does, when it does it, and how.

Separate human roles from system application capabilities. Each registered machine account must have an explicit, bounded capability manifest covering purpose, permitted actions, resource scope, execution context, triggers and operational limits. YAML is the requested specification direction; exact schema, authoritative loading and runtime enforcement remain OPEN.

- System principals are non-login identities, cannot impersonate human members, grant themselves authority, delegate human permissions or substitute for independent human approval.
- Disabling an application prevents subsequent authorized execution without erasing historical contributions. Applicable resource limits, denial precedence and administrative audit requirements remain in force.
- AI-driven applications receive no implicit exemption. Intelligence is not authorization.
- Prefer ordinary functions without separate durable principals when separate identity is unnecessary. Goose -1 remains the only approved reserved system number; no additional identities or individual capability assignments ratified here.
- Proposed implementation safeguards: authoritative manifests controlled by authorized administrators rather than the application itself; strict schema validation; fail closed on unknown or invalid capabilities; bind approved manifest version to runtime execution and audit. These mechanisms remain subject to design and qualification.

Manifest format, application registration, execution authentication, scheduler semantics, revocation, individual capability assignments, audit and atomic enforcement remain OPEN. No executable changes, production deployment, remote credential exposure or First Contact changes authorized.

## A2.10.1 — Machine Account Specification (MAS) (ratified 2026-12-10)

Founding SysOp #0 explicitly ratified A2.10.1 and its companion maxim: **Define the machine's purpose before granting it power.**

Adopt standardized, version-controlled YAML specifications for registered machine accounts, describing their purpose, execution conditions and externally enforced capabilities and operating boundaries. Potential NecroTechs-wide reuse is a design direction, not an implementation or cross-project deployment mandate.

The ratified specification outline comprises these sections (exact field names, types and schema constraints remain subject to implementation design):

| Section | Purpose |
| --- | --- |
| identity | UUID, name and reserved member number |
| purpose | Intended function and responsibilities |
| execution | Approved execution method |
| triggers | Events that initiate execution |
| schedule | When execution is permitted |
| capabilities | Allowed and prohibited actions |
| scope | Accessible resources |
| limits | CPU, memory, runtime and concurrency |
| priority | Normal and emergency behavior |
| failure | Retry, shutdown and escalation policy |
| audit | Required accountability records |
| integrity | Manifest version and approval verification |
| dependencies | Required services and interfaces |

Mandatory safeguards: no valid authoritative manifest, no authorized execution; an application cannot modify its own authoritative manifest; approved capabilities must be enforced externally to the application rather than relying on self-policing. A YAML file's existence or a self-asserted approval field alone does not establish valid authority. Preserve A2.2 default deny and applicable explicit-denial precedence, A2.7 action and resource boundaries, A2.8 audit requirements and A2.10 non-login, function-restricted machine identity rules.

Exact YAML schema, safe parsing and validation, authoritative approval and integrity verification, version activation, runtime binding, scheduling and time semantics, resource isolation, revocation, audit and failure behavior remain OPEN. No new machine identities, concrete capability assignments, executable changes, production deployment, remote credential exposure or First Contact changes authorized.

## A2.11 — Standard foundational roles, extensible specialist roles and service-resource-action permission naming (ratified 2026-12-10)

Founding SysOp #0 authorized R&I of A2.11. Adopt foundational roles Guest (public access context, not necessarily a registered principal), Member, Moderator, SysOp (delegated administration), and Governing SysOp (protected governance). Founding SysOp remains a permanent historical designation distinct from current governing authority under A2.9. Roles may be composed with independently scoped, attributable, time-bounded assignments subject to all applicable restrictions.

Specialist role candidates include Archivist, File Librarian, Game Operator, EmOps, SLAS, Auditor and Maintainer. Their individual permission mappings and activation remain subject to separate design and qualification; this decision does not grant anyone additional authority.

Use consistent service.resource.action permission identifiers, with resource instances and scope assigned separately. Examples: bbs.board.read, bbs.post.create, bbs.post.moderate, membership.member.invite, membership.member.suspend, authority.grant.create, authority.grant.revoke, archive.record.verify, system.manifest.approve, audit.record.read. These are illustrative identifiers, not an activated or exhaustive permission catalog. Unknown permissions fail closed under A2.2.

The Founding SysOp additionally endorsed YAML and accessible higher-level standards for contributors who are less technically oriented, emphasizing that willingness to learn should open more doors in RadNet and NecroTechs. Record this as an educational and accessibility design direction: prefer human-readable declarative specifications, documentation and opportunities to develop competence. Willingness to learn does not by itself confer privileged authority or waive security, validation or qualification requirements. Exact onboarding, training and competency mechanisms remain OPEN.

Individual role-to-permission mappings, canonical identifier catalog, validation, specialist role activation and atomic enforcement remain OPEN. No executable changes, production deployment, remote credential exposure or First Contact changes authorized.

## A2.12 — Authoritative authorization enforcement with requirements-driven qualification (ratified 2026-12-10)

Founding SysOp #0 explicitly ratified A2.12 and both companion maxims: **Willingness to learn opens doors. Demonstrated understanding earns responsibility.** and **A rule that is documented but not enforced is merely a suggestion.**

Require a common authoritative authorization mechanism within each station, not a centralized network-wide authority. Protected human and machine operations must evaluate the authoritative identity and execution context, account or application eligibility, session or machine execution validity, applicable role permissions or capabilities, explicit denials, action and resource scope, authority lifetime and independent approval requirements at the execution boundary. Unknown or insufficient authority fails closed. Guest/public access requires a separately defined context and policy.

Authorization and protected execution must share an atomic transaction or a qualified equivalent coordination boundary; required durable audit evidence must be committed consistently with the protected operation under A2.8. A prior successful authorization check alone is insufficient. No caller or service may bypass the common enforcement rules. Exact enforcement interfaces and transaction boundaries remain OPEN.

Translate each ratified A2 requirement into traceable, testable engineering requirements and apply the existing tiered qualification protocol. Include positive and negative authorization, scope containment, denial precedence, expiration, bounded delegation and escalation prevention, concurrency and revocation races, manifest integrity, storage and audit failure, and selected mutation testing. Include focused, integration, adversarial and full regression qualification at the applicable milestones; platform and independent qualification remain necessary for release/certification. No assumed test counts or claims of implementation qualification.

The educational maxim reinforces the A2.11 accessibility and onboarding direction: willingness to learn opens participation opportunities; demonstrated understanding informs explicitly authorized, scoped responsibility. Neither willingness nor demonstrated competence alone grants privileges. The enforcement maxim reinforces evidence-driven implementation and verification.

## A2 initial architecture ratification checkpoint — 2026-12-10

DECIDED: A2.1 through A2.12 inclusive, plus A2.10.1 (13 ratified design decisions). Initial architecture ratification is complete; implementation and certification are not. Next proposed engineering phase: consolidate requirement identifiers, acceptance criteria, dependencies, enforcement boundaries and test traceability before executable changes. Exact role-permission mappings, delegation and succession mechanisms, time semantics, MAS schema and runtime isolation, audit durability, transaction coordination and transport integration remain open. Existing A1 qualified local-only boundaries and First Contact service remain unchanged. TT-0 Uncertified. No executable changes, main merge, remote credential exposure or production deployment authorized by this checkpoint.
