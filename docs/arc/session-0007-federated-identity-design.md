# ARC 0007 — Federated identity and station-local authority

2026-12-07 | DECIDED: maxim and architectural direction | PROPOSED: protocol and implementation | TT-0 Uncertified

Founding SysOp Gerry approved recording the federated membership architecture and ratified the maxim:

**Identity travels. Authority stays local.**

Companion ratified maxim: **Recover the credential, not the authority.**

## Architecture
Each BBS station maintains its own membership registry, local member numbers, local permissions, local journal and cached federated identity directory. The logical master directory of UUIDs is replicated among participating stations, not dependent on one central server. Replication need not mean every station holds every identity; disclosure and scope follow privacy and federation policy.

A member has a stable UUID and a designated home station UUID. Other stations may recognize that identity and assign a permanent station-local member number and local role, without importing authority from the home station. Example: one member UUID may be founder #0 on Alpha, member #17 on Bravo and moderator #42 on Charlie. Station-local bans or suspensions are not global identity revocations. A local SysOp cannot erase a person from the federation merely by banning them locally.

## Federated data
Proposed shareable fields: UUID, issuing/home station UUID, privacy-approved public display name, public verification key, signed identity updates and authorized global identity revocation notices. Local number and permissions remain locally authoritative. Never federate private login names, password hashes, recovery secrets or private profile information. Directory replication must honor privacy policy, data minimization and authorized disclosure.

## Trust and offline operation
Home station is the proposed original issuing authority; signed identity assertions and proof of possession must be verified before recognizing imported identities. Cached identity information can support disconnected operation under explicit offline trust rules. Reconnection reconciles authenticated updates and revocation notices. Privileged actions may require fresher verification; stale data must not imply fresh authorization. Offline revocation cannot be guaranteed immediate. Trust anchors, key rotation, compromise, home-station succession, conflicts, replay protection, expiry, selective replication and privacy obscuration remain OPEN design work. Recovery at home must not alter remote station roles or automatically restore suspended access.

## Existing foundation and next steps
Existing members.py stores member_uuid, member_number, home_station_uuid and station_uuid; current allocation generates local UUIDs and uses the local station as home. Imported identities and federated authentication are NOT implemented or qualified. Preserve station-local numbering, unique permanent identities, reserved system numbers, no-login system principals and archive compatibility. System applications require separate function-scoped authorization. No network credential exposure, production deployment, or main merge authorized.

Federation is deferred research, not a dependency for the first local founding-member alpha. Resume local recovery implementation first, including account-wide exclusion of two different recovery codes.
