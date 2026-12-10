"""Selected isolated A2 policy mutations; disposable Git archives only."""
import security_mutation_audit as audit

PATH = "radnet/authorization_policy.py"
TEST = "test_authorization_policy.py"

def case(name, old, new, test):
    return (name, PATH, old, new, TEST, test)

CASES = [
    case("M01 denial precedence", "if target in policy.denials:",
         "if False:", "test_denial_overrides_role"),
    case("M02 exact scope", "return target in policy.role_grants or target in policy.individual_grants",
         "return any(p.action == action for p in policy.role_grants + policy.individual_grants)",
         "test_wrong_scope"),
    case("M03 session validity", "or context.session_valid is not True",
         "or False", "test_session_invalid"),
    case("M04 account lock", "context.locked is not False",
         "False", "test_locked"),
    case("M05 account eligibility", 'or context.status != "active"',
         "or False", "test_ineligible_status"),
    case("M06 human-only context", 'or context.kind != "human"',
         "or False", "test_nonhuman_contexts"),
    case("M07 station binding", "or context.station != policy.station",
         "or False", "test_station_mismatch"),
    case("M08 member binding", "or context.member != policy.member",
         "or False", "test_member_mismatch"),
    case("M09 unknown action accepted",
         "or action not in policy.actions or resource not in policy.resources):\n        return False",
         "or resource not in policy.resources):\n        return False\n    if action not in policy.actions:\n        return True",
         "test_unknown_action"),
    case("M10 malformed entries", "if not all(_entries(entries, policy) for entries in\n               (policy.role_grants, policy.individual_grants, policy.denials)):",
         "if False:", "test_malformed_entries_even_when_valid_grant_exists"),
    case("M11 default allow", "return target in policy.role_grants or target in policy.individual_grants",
         "return True", "test_empty_policy_denies"),
    case("M12 truthy security flags", "context.locked is not False or context.session_valid is not True",
         "context.locked or not context.session_valid", "test_truthy_flags_not_accepted"),
    case("M13 foreign grant accepted", "and p.station == policy.station",
         "and True", "test_foreign_grant_invalidates_fixture"),
    case("M14 action mismatch", "return target in policy.role_grants or target in policy.individual_grants",
         "return any(p.resource == resource for p in policy.role_grants + policy.individual_grants)",
         "test_wrong_action"),
    case("M15 fixture size limit", "type(entries) is tuple and len(entries) <= _MAX_ENTRIES",
         "type(entries) is tuple", "test_bounded_fixture"),
]

if __name__ == "__main__":
    audit.CASES = CASES
    raise SystemExit(audit.main())
