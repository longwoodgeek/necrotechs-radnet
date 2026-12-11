"""Selected synthetic lifecycle mutations, isolated Git archives only."""
import security_mutation_audit as audit

P = "radnet/authority_lifecycle.py"
T = "test_authority_lifecycle.py"
CASES = [
    ("M01 delegation depth inflation", P, "and child.depth < parent.depth", "and child.depth <= parent.depth", T, "test_depth_decreases"),
    ("M02 circular recipient", P, "and child.recipient not in principals", "and True", T, "test_no_return_to_founder"),
    ("M03 missing actor binding", P, "actor == parent.recipient == child.issuer", "parent.recipient == child.issuer", T, "test_actor_binding"),
    ("M04 missing explicit delegation", P, "or delegable is not True", "or False", T, "test_explicit_delegation_required"),
    ("M05 missing eligibility", P, "or eligible is not True", "or False", T, "test_eligible_actor_required"),
    ("M06 lifetime expansion", P, "child.expires <= parent.expires", "child.expires <= MAX_TIME", T, "test_child_expiry_contained"),
    ("M07 historical time reversal", P, "and child.issued >= parent.issued", "and True", T, "test_historical_child_before_parent_issuance"),
    ("M08 premature ancestor expiry", P, 'or (g.state == "expired" and now < g.expires)', "or False", T, "test_premature_ancestor_expiry_denies"),
    ("M09 self-parent record", P, " and g.parent != g.grant_id", "", T, "test_self_parent_record_rejected"),
    ("M10 historical duplicate identity", P, "g.grant_id in ids or ", "", T, "test_nonadjacent_duplicate_grant_id"),
    ("M11 historical circular ancestry", P, " or g.recipient in principals", "", T, "test_historical_circular_recipient"),
    ("M12 invalid ancestor accepted", P, 'or g.state in ("invalid","quarantined")', 'or g.state == "quarantined"', T, "test_suspect_or_invalid_ancestor_denies"),
    ("M13 expiry boundary", P, "now < grant.expires", "now <= grant.expires", T, "test_exact_expiry"),
    ("M14 unauthorized lifecycle change", P, "or authorized is not True", "or False", T, "test_unauthorized_transition"),
    ("M15 expired grant reinstatement", P, 'return replace(grant,state="expired") if target == "expired" else None', 'return replace(grant,state=target)', T, "test_expiry_not_reinstated"),
]

if __name__ == "__main__":
    audit.CASES = CASES
    raise SystemExit(audit.main())
