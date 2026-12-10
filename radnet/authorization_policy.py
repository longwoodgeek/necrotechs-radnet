"""Experimental A2 policy logic only. NOT an authorization enforcement API.

All inputs are synthetic fixtures or trusted snapshots; this module cannot
authenticate them. Never use its result as a bearer proof or to authorize
a real protected operation. No database, transport, or machine integration.
"""
from dataclasses import dataclass
import re
from uuid import UUID

_ACTION = re.compile(r"[a-z][a-z0-9_]{0,31}(?:\.[a-z][a-z0-9_]{0,31}){2}")
_MAX_ENTRIES = 256


def _uuid(value):
    if type(value) is not str or len(value) != 36:
        return False
    try:
        return str(UUID(value)) == value and UUID(value).int != 0
    except ValueError:
        return False


def _action(value):
    return type(value) is str and len(value) <= 98 and _ACTION.fullmatch(value) is not None


@dataclass(frozen=True)
class Context:
    station: str
    member: str
    kind: str
    status: str
    locked: bool
    session_valid: bool


@dataclass(frozen=True)
class Permission:
    action: str
    resource: str
    station: str


@dataclass(frozen=True)
class PolicyFixture:
    station: str
    member: str
    actions: frozenset
    resources: frozenset
    role_grants: tuple = ()
    individual_grants: tuple = ()
    denials: tuple = ()


def _catalog(values, predicate):
    return (type(values) is frozenset and len(values) <= _MAX_ENTRIES
            and all(predicate(value) for value in values))


def _entries(entries, policy):
    return (type(entries) is tuple and len(entries) <= _MAX_ENTRIES
            and all(type(p) is Permission and _action(p.action)
                    and _uuid(p.resource) and _uuid(p.station)
                    and p.station == policy.station
                    and p.action in policy.actions
                    and p.resource in policy.resources for p in entries))


def evaluate(context, policy, action, resource):
    """Evaluate an isolated synthetic policy fixture; fail closed.

    Only persistent, exact-scope human permissions are represented here.
    Expiry, delegation, role expansion, real identity and resource lookup,
    independent approvals and durable auditing are deliberately absent.
    """
    if type(context) is not Context or type(policy) is not PolicyFixture:
        return False
    if (not _uuid(context.station) or not _uuid(context.member)
            or not _uuid(policy.station) or not _uuid(policy.member)
            or context.station != policy.station or context.member != policy.member):
        return False
    if (type(context.kind) is not str or context.kind != "human"
            or type(context.status) is not str or context.status != "active"
            or context.locked is not False or context.session_valid is not True):
        return False
    if (not _catalog(policy.actions, _action)
            or not _catalog(policy.resources, _uuid)
            or not _action(action) or not _uuid(resource)
            or action not in policy.actions or resource not in policy.resources):
        return False
    if not all(_entries(entries, policy) for entries in
               (policy.role_grants, policy.individual_grants, policy.denials)):
        return False
    target = Permission(action, resource, policy.station)
    if target in policy.denials:
        return False
    return target in policy.role_grants or target in policy.individual_grants
