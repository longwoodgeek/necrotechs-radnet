"""A2 isolated policy fixtures; no live authority or credentials."""
from dataclasses import replace
import unittest
from uuid import UUID

from radnet.authorization_policy import Context, Permission, PolicyFixture, evaluate


def uid(n):
    return str(UUID(int=n))


class AuthorizationPolicyTests(unittest.TestCase):
    def setUp(self):
        self.station, self.other_station = uid(1), uid(2)
        self.member, self.other_member = uid(3), uid(4)
        self.board, self.other_board = uid(5), uid(6)
        self.action, self.other_action = "bbs.post.moderate", "bbs.board.read"
        self.context = Context(self.station, self.member, "human", "active", False, True)
        self.grant = Permission(self.action, self.board, self.station)
        self.policy = PolicyFixture(self.station, self.member,
            frozenset((self.action, self.other_action)),
            frozenset((self.board, self.other_board)), (self.grant,))

    def check(self, expected, context=None, policy=None, action=None, resource=None):
        self.assertIs(evaluate(self.context if context is None else context,
            self.policy if policy is None else policy,
            self.action if action is None else action,
            self.board if resource is None else resource), expected)

    def test_role_grant(self):
        self.check(True)

    def test_individual_grant(self):
        self.check(True, policy=replace(self.policy, role_grants=(), individual_grants=(self.grant,)))

    def test_composition(self):
        other = Permission(self.other_action, self.other_board, self.station)
        p = replace(self.policy, individual_grants=(other,))
        self.check(True, policy=p)
        self.check(True, policy=p, action=self.other_action, resource=self.other_board)

    def test_empty_policy_denies(self):
        self.check(False, policy=replace(self.policy, role_grants=()))

    def test_denial_overrides_role(self):
        self.check(False, policy=replace(self.policy, denials=(self.grant,)))

    def test_denial_overrides_individual_and_role(self):
        self.check(False, policy=replace(self.policy, individual_grants=(self.grant,), denials=(self.grant,)))

    def test_denial_overrides_individual_only(self):
        self.check(False, policy=replace(self.policy, role_grants=(), individual_grants=(self.grant,), denials=(self.grant,)))

    def test_irrelevant_denial(self):
        for denial in (replace(self.grant, resource=self.other_board),
                       replace(self.grant, action=self.other_action)):
            with self.subTest(denial=denial):
                self.check(True, policy=replace(self.policy, denials=(denial,)))

    def test_wrong_scope(self):
        self.check(False, resource=self.other_board)

    def test_wrong_action(self):
        self.check(False, action=self.other_action)

    def test_unknown_action(self):
        self.check(False, action="bbs.post.delete")

    def test_unknown_resource(self):
        self.check(False, resource=uid(99))

    def test_station_mismatch(self):
        self.check(False, context=replace(self.context, station=self.other_station))

    def test_member_mismatch(self):
        self.check(False, context=replace(self.context, member=self.other_member))

    def test_foreign_grant_invalidates_fixture(self):
        self.check(False, policy=replace(self.policy, individual_grants=(replace(self.grant, station=self.other_station),)))

    def test_ineligible_status(self):
        for status in ("suspended", "revoked", "unknown", None):
            with self.subTest(status=status):
                self.check(False, context=replace(self.context, status=status))

    def test_locked(self):
        self.check(False, context=replace(self.context, locked=True))

    def test_session_invalid(self):
        self.check(False, context=replace(self.context, session_valid=False))

    def test_truthy_flags_not_accepted(self):
        for field, value in (("locked", 0), ("session_valid", 1), ("session_valid", "yes")):
            with self.subTest(field=field, value=value):
                self.check(False, context=replace(self.context, **{field: value}))

    def test_nonhuman_contexts(self):
        for kind in ("system", "guest", "unknown", None):
            with self.subTest(kind=kind):
                self.check(False, context=replace(self.context, kind=kind))

    def test_no_identity_bypass(self):
        # A designated fixture identity cannot bypass an invalid session.
        founder = uid(100)
        self.check(False, context=replace(self.context, member=founder, session_valid=False),
                   policy=replace(self.policy, member=founder))

    def test_malformed_context(self):
        for c in (None, {}, object(), replace(self.context, member="not-a-uuid")):
            with self.subTest(context=c):
                self.assertIs(evaluate(c, self.policy, self.action, self.board), False)

    def test_malformed_policy(self):
        for p in (None, {}, object(), replace(self.policy, station="invalid")):
            with self.subTest(policy=p):
                self.assertIs(evaluate(self.context, p, self.action, self.board), False)

    def test_malformed_entries_even_when_valid_grant_exists(self):
        for p in (replace(self.policy, denials=(None,)),
                  replace(self.policy, individual_grants=[self.grant]),
                  replace(self.policy, denials=(replace(self.grant, action="unknown"),)),
                  replace(self.policy, denials=(replace(self.grant, resource=uid(99)),))):
            with self.subTest(policy=p):
                self.check(False, policy=p)

    def test_malformed_catalog(self):
        for p in (replace(self.policy, actions={self.action}),
                  replace(self.policy, actions=frozenset((self.action, "*"))),
                  replace(self.policy, resources=frozenset((self.board, "bad")))):
            with self.subTest(policy=p):
                self.check(False, policy=p)

    def test_malformed_request(self):
        for action, resource in ((None, self.board), ([], self.board),
                                 (self.action, None), (self.action, []),
                                 ("*", self.board), (self.action, "0"*36)):
            with self.subTest(action=action, resource=resource):
                self.assertIs(evaluate(self.context, self.policy, action, resource), False)

    def test_bounded_fixture(self):
        self.check(False, policy=replace(self.policy, role_grants=(self.grant,)*257))
        self.check(False, policy=replace(self.policy, resources=frozenset(uid(i) for i in range(1, 258))))

    def test_zero_uuid_rejected(self):
        self.check(False, context=replace(self.context, member=uid(0)),
                   policy=replace(self.policy, member=uid(0)))
