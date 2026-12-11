"""Experimental A2 delegation/lifecycle logic. Synthetic fixtures only.

Not an authorization boundary, grant writer, trusted clock or incident engine.
A caller must not use these results to authorize real administrative changes.
"""
from dataclasses import dataclass, replace
from .authorization_policy import _uuid, _action

MAX_DEPTH = 8
MAX_TIME = 2**63 - 1
STATES = frozenset(("active", "suspended", "quarantined", "expired", "revoked", "invalid"))

@dataclass(frozen=True)
class Grant:
    grant_id: str
    station: str
    issuer: str
    recipient: str
    action: str
    resource: str
    depth: int = 0
    issued: int = 0
    expires: int | None = None
    parent: str | None = None
    state: str = "active"

def _time(t):
    return type(t) is int and 0 <= t <= MAX_TIME

def _valid(g):
    return (type(g) is Grant
            and all(_uuid(x) for x in (g.grant_id,g.station,g.issuer,g.recipient,g.resource))
            and g.issuer != g.recipient
            and _action(g.action)
            and type(g.depth) is int and 0 <= g.depth <= MAX_DEPTH
            and _time(g.issued)
            and (g.expires is None or (_time(g.expires) and g.expires > g.issued))
            and (g.parent is None or (_uuid(g.parent) and g.parent != g.grant_id))
            and type(g.state) is str and g.state in STATES
            and (g.state != "expired" or g.expires is not None))

def _contained(parent, child):
    return (child.parent == parent.grant_id
            and child.issuer == parent.recipient
            and (child.station,child.action,child.resource) ==
                (parent.station,parent.action,parent.resource)
            and child.depth < parent.depth
            and child.issued >= parent.issued
            and (parent.expires is None or child.issued < parent.expires)
            and (parent.expires is None or
                 (child.expires is not None and child.expires <= parent.expires)))

def exercisable(grant, now):
    """Synthetic local state/lifetime only; does not validate ancestry."""
    return (_valid(grant) and _time(now) and grant.state == "active"
            and grant.issued <= now
            and (grant.expires is None or now < grant.expires))

def can_delegate(lineage, child, now, *, actor, eligible, delegable):
    """Check one complete root-to-parent synthetic lineage.

    Root provenance, eligibility and delegable status must be supplied by
    trusted fixtures. Ordinary ancestor retirement is not an invalidation.
    Quarantine selection and independent approval are outside this model.
    """
    if (type(lineage) is not tuple or not 1 <= len(lineage) <= MAX_DEPTH
            or not _valid(child) or not _time(now) or not _uuid(actor)
            or eligible is not True or delegable is not True
            or child.state != "active" or child.issued != now):
        return False
    if not all(_valid(g) for g in lineage):
        return False
    if lineage[0].parent is not None:
        return False
    ids = set()
    principals = {lineage[0].issuer}
    for i,g in enumerate(lineage):
        if (g.grant_id in ids or g.recipient in principals or g.issued > now
                or g.state in ("invalid","quarantined")
                or (g.state == "expired" and now < g.expires)):
            return False
        if i and not _contained(lineage[i-1],g):
            return False
        ids.add(g.grant_id)
        principals.add(g.recipient)
    parent = lineage[-1]
    return (actor == parent.recipient == child.issuer
            and child.grant_id not in ids
            and child.recipient not in principals
            and exercisable(parent,now)
            and _contained(parent,child))

def transition(grant, target, now, *, authorized):
    """Return a new immutable fixture state or None; no audit or actor policy.

    No lifecycle transition extends lifetime or changes original provenance.
    Terminal states cannot transition; expiry is derived at time of use.
    """
    if (not _valid(grant) or not _time(now) or now < grant.issued
            or authorized is not True or type(target) is not str):
        return None
    if grant.state in ("expired","revoked","invalid"):
        return None
    if grant.expires is not None and now >= grant.expires:
        return replace(grant,state="expired") if target == "expired" else None
    allowed = {
        "active": ("suspended","quarantined","revoked","invalid"),
        "suspended": ("active","quarantined","revoked","invalid"),
        "quarantined": ("active","revoked","invalid"),
    }
    return replace(grant,state=target) if target in allowed[grant.state] else None
