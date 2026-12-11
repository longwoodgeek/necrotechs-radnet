"""A2.14.2–3 synthetic delegation and lifecycle requirements."""
from dataclasses import replace
import unittest
from uuid import UUID
from radnet.authority_lifecycle import Grant, can_delegate, exercisable, transition, MAX_DEPTH


def uid(n):
    return str(UUID(int=n))


class AuthorityLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.root = Grant(uid(10),uid(1),uid(2),uid(3),"test.resource.change",uid(20),
                          depth=2,issued=10,expires=100)
        self.child = Grant(uid(11),uid(1),uid(3),uid(4),"test.resource.change",uid(20),
                           depth=1,issued=20,expires=90,parent=uid(10))
        self.leaf = Grant(uid(12),uid(1),uid(4),uid(5),"test.resource.change",uid(20),
                          depth=0,issued=30,expires=80,parent=uid(11))

    def permits(self, lineage=None, child=None, now=20, **flags):
        args = dict(actor=uid(3),eligible=True,delegable=True)
        args.update(flags)
        return can_delegate((self.root,) if lineage is None else lineage,
                            self.child if child is None else child,now,**args)

    def test_exact_scope(self):
        self.assertTrue(self.permits())

    def test_scope_cannot_expand(self):
        for fields in (dict(station=uid(99)),dict(resource=uid(99)),
                       dict(action="test.resource.read")):
            with self.subTest(fields=fields):
                self.assertFalse(self.permits(child=replace(self.child,**fields)))

    def test_actor_binding(self):
        self.assertFalse(self.permits(actor=uid(99)))
        self.assertFalse(self.permits(child=replace(self.child,issuer=uid(99))))

    def test_explicit_delegation_required(self):
        self.assertFalse(self.permits(delegable=False))
        self.assertFalse(self.permits(delegable=1))

    def test_eligible_actor_required(self):
        self.assertFalse(self.permits(eligible=False))
        self.assertFalse(self.permits(eligible=1))

    def test_depth_decreases(self):
        self.assertFalse(self.permits(child=replace(self.child,depth=2)))
        self.assertFalse(self.permits(child=replace(self.child,depth=3)))
        self.assertTrue(self.permits(child=replace(self.child,depth=0)))

    def test_zero_depth_denies(self):
        self.assertFalse(self.permits(lineage=(replace(self.root,depth=0),),
                                      child=replace(self.child,depth=0)))

    def test_second_hop(self):
        self.assertTrue(self.permits((self.root,self.child),self.leaf,30,actor=uid(4)))

    def test_exhausted_lineage(self):
        extra = replace(self.leaf,grant_id=uid(13),issuer=uid(5),recipient=uid(6),
                        parent=self.leaf.grant_id,issued=40)
        self.assertFalse(self.permits((self.root,self.child,self.leaf),extra,40,actor=uid(5)))

    def test_no_self_delegation(self):
        self.assertFalse(self.permits(child=replace(self.child,recipient=uid(3))))

    def test_no_return_to_founder(self):
        self.assertFalse(self.permits(child=replace(self.child,recipient=uid(2))))

    def test_no_return_to_intermediate_ancestor(self):
        self.assertFalse(self.permits((self.root,self.child),
            replace(self.leaf,recipient=uid(3)),30,actor=uid(4)))

    def test_no_grant_identity_reuse(self):
        self.assertFalse(self.permits(child=replace(self.child,grant_id=self.root.grant_id)))

    def test_wrong_parent(self):
        self.assertFalse(self.permits(child=replace(self.child,parent=uid(99))))

    def test_incomplete_lineage(self):
        self.assertFalse(self.permits((self.child,),self.leaf,30,actor=uid(4)))

    def test_cannot_combine_unrelated_grants(self):
        unrelated = replace(self.child,parent=None,depth=2)
        self.assertFalse(self.permits((self.root,unrelated),self.leaf,30,actor=uid(4)))

    def test_child_expiry_contained(self):
        self.assertTrue(self.permits(child=replace(self.child,expires=100)))
        self.assertFalse(self.permits(child=replace(self.child,expires=101)))
        self.assertFalse(self.permits(child=replace(self.child,expires=None)))

    def test_persistent_parent(self):
        self.assertTrue(self.permits((replace(self.root,expires=None),),
                                     replace(self.child,expires=None)))

    def test_current_parent_must_be_active(self):
        for state in ("suspended","quarantined","revoked","expired","invalid"):
            with self.subTest(state=state):
                self.assertFalse(self.permits((replace(self.root,state=state),)))

    def test_ordinary_ancestor_withdrawal_preserves_child(self):
        for state in ("suspended","revoked"):
            with self.subTest(state=state):
                self.assertTrue(self.permits((replace(self.root,state=state),self.child),
                                             self.leaf,30,actor=uid(4)))

    def test_suspect_or_invalid_ancestor_denies(self):
        for state in ("quarantined","invalid"):
            with self.subTest(state=state):
                self.assertFalse(self.permits((replace(self.root,state=state),self.child),
                                              self.leaf,30,actor=uid(4)))

    def test_invalid_ancestor_scope_denies(self):
        self.assertFalse(self.permits((replace(self.root,resource=uid(99)),self.child),
                                      self.leaf,30,actor=uid(4)))

    def test_exact_expiry(self):
        self.assertTrue(exercisable(self.root,99))
        self.assertFalse(exercisable(self.root,100))
        self.assertFalse(self.permits(child=replace(self.child,issued=100,expires=101),now=100))

    def test_future_issuance_denies(self):
        self.assertFalse(exercisable(self.root,9))
        self.assertFalse(self.permits(child=replace(self.child,issued=21)))

    def test_malformed_fixtures(self):
        for child in (None,replace(self.child,depth=True),replace(self.child,depth=MAX_DEPTH+1),
                      replace(self.child,issued=True),replace(self.child,recipient=uid(0))):
            with self.subTest(child=child):
                self.assertFalse(self.permits(child=child) if child is not None else
                    can_delegate((self.root,),None,20,actor=uid(3),eligible=True,delegable=True))
        self.assertFalse(self.permits(lineage=[]))
        self.assertFalse(self.permits(lineage=()))
        self.assertFalse(self.permits(now=True))

    def test_inactive_cannot_exercise(self):
        for state in ("suspended","quarantined","expired","revoked","invalid"):
            self.assertFalse(exercisable(replace(self.root,state=state),20))

    def test_suspend_and_review(self):
        suspended = transition(self.root,"suspended",20,authorized=True)
        self.assertEqual(suspended,replace(self.root,state="suspended"))
        self.assertFalse(exercisable(suspended,20))
        self.assertEqual(transition(suspended,"active",21,authorized=True),self.root)

    def test_quarantine_and_review(self):
        q = transition(self.root,"quarantined",20,authorized=True)
        self.assertEqual(q,replace(self.root,state="quarantined"))
        self.assertIsNone(transition(q,"active",21,authorized=False))
        self.assertEqual(transition(q,"active",21,authorized=True),self.root)

    def test_quarantine_cannot_downgrade_to_suspension(self):
        self.assertIsNone(transition(replace(self.root,state="quarantined"),
                                     "suspended",20,authorized=True))

    def test_terminal_states(self):
        for state in ("expired","revoked","invalid"):
            for target in ("active","suspended","quarantined","revoked","invalid","expired"):
                with self.subTest(state=state,target=target):
                    self.assertIsNone(transition(replace(self.root,state=state),target,20,authorized=True))

    def test_expiry_not_reinstated(self):
        for state in ("active","suspended","quarantined"):
            grant = replace(self.root,state=state)
            self.assertIsNone(transition(grant,"active",100,authorized=True))
            self.assertEqual(transition(grant,"expired",100,authorized=True),
                             replace(grant,state="expired"))

    def test_no_premature_expiry(self):
        self.assertIsNone(transition(self.root,"expired",99,authorized=True))

    def test_unauthorized_transition(self):
        for authorized in (False,1,None):
            self.assertIsNone(transition(self.root,"revoked",20,authorized=authorized))

    def test_provenance_unchanged(self):
        for state in ("suspended","quarantined","revoked","invalid"):
            result = transition(self.root,state,20,authorized=True)
            self.assertEqual(result,replace(self.root,state=state))
            self.assertEqual(self.root.state,"active")

    def test_self_parent_record_rejected(self):
        self.assertFalse(exercisable(replace(self.root,parent=self.root.grant_id),20))
        self.assertIsNone(transition(replace(self.root,parent=self.root.grant_id),
                                     "revoked",20,authorized=True))

    def test_persistent_ancestor_cannot_be_expired(self):
        root = replace(self.root,expires=None,state="expired")
        self.assertFalse(self.permits((root,self.child),self.leaf,30,actor=uid(4)))

    def test_premature_ancestor_expiry_denies(self):
        root = replace(self.root,state="expired")
        self.assertFalse(self.permits((root,self.child),self.leaf,30,actor=uid(4)))

    def test_historical_child_before_parent_issuance(self):
        child = replace(self.child,issued=9)
        self.assertFalse(self.permits((self.root,child),self.leaf,30,actor=uid(4)))

    def test_historical_child_at_parent_expiry(self):
        root = replace(self.root,expires=20)
        self.assertFalse(self.permits((root,self.child),self.leaf,30,actor=uid(4)))

    def test_historical_child_outlives_parent(self):
        child = replace(self.child,expires=101)
        self.assertFalse(self.permits((self.root,child),self.leaf,30,actor=uid(4)))

    def test_historical_depth_inflation(self):
        child = replace(self.child,depth=self.root.depth)
        self.assertFalse(self.permits((self.root,child),self.leaf,30,actor=uid(4)))

    def test_historical_duplicate_grant_id(self):
        child = replace(self.child,grant_id=self.root.grant_id)
        leaf = replace(self.leaf,parent=child.grant_id)
        self.assertFalse(self.permits((self.root,child),leaf,30,actor=uid(4)))

    def test_historical_circular_recipient(self):
        child = replace(self.child,recipient=self.root.issuer)
        leaf = replace(self.leaf,issuer=self.root.issuer)
        self.assertFalse(self.permits((self.root,child),leaf,30,actor=self.root.issuer))

    def test_historical_issuer_mismatch(self):
        child = replace(self.child,issuer=uid(99))
        self.assertFalse(self.permits((self.root,child),self.leaf,30,actor=uid(4)))

    def test_historical_foreign_station(self):
        child = replace(self.child,station=uid(99))
        leaf = replace(self.leaf,station=uid(99))
        self.assertFalse(self.permits((self.root,child),leaf,30,actor=uid(4)))

    def test_equal_issuance_timestamp_allowed(self):
        child = replace(self.child,issued=self.root.issued)
        self.assertTrue(self.permits((self.root,child),self.leaf,30,actor=uid(4)))

    def test_nonadjacent_duplicate_grant_id(self):
        # A three-record ancestry permits repetition without self-parenting.
        # Keep all other checks valid, including principal uniqueness.
        root = replace(self.root,depth=3)
        middle = replace(self.child,depth=2)
        last = replace(self.leaf,depth=1)
        request = replace(last,grant_id=uid(13),issuer=uid(5),
                          recipient=uid(6),depth=0,issued=40,expires=70,
                          parent=last.grant_id)
        self.assertTrue(self.permits((root,middle,last),request,40,actor=uid(5)))
        repeated = replace(last,grant_id=root.grant_id)
        request = replace(request,parent=repeated.grant_id)
        self.assertFalse(self.permits((root,middle,repeated),request,40,actor=uid(5)))
