"""Rules block: NIST SP 800-53 rev5, AC-2 Account Management (base
control items a to l, enhancements AC-2(1) and AC-2(3)).

Encoded data only. tools/check_rules.py checks it against
src-data/nist-800-53r5/corpus.json and renders
Rules/NistAc2AccountManagement.lean. The second reading and its
corrections are recorded in
verifications/nist-ac-2-account-management/.

Provision designations are the OSCAL part ids (ac-2_smt.a), so a
provision is its section label (ac-2) followed by "_". Parameters
stay as the source's insert markers; their values are
organization-defined and are not encoded.
"""

BLOCK = {
    "id": "nist-ac-2-account-management",
    "name": "NistAc2AccountManagement",
    "title": "NIST SP 800-53 rev5, AC-2 Account Management",
    "corpus": "nist-800-53r5",
    "document": "SP800-53r5",
    "openers": "_",
    "combos": [],
}

ORG = "the organization operating the system"

RULES = [
    {
        "id": "AC-2-A", "provision": "ac-2_smt.a", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": "Define and document the types of accounts allowed and the types specifically prohibited for use within the system.",
        "conditions": [], "overrides": [],
        "quote": "Define and document the types of accounts allowed and specifically prohibited for use within the system;",
    },
    {
        "id": "AC-2-B", "provision": "ac-2_smt.b", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": "Assign account managers.",
        "conditions": [], "overrides": [],
        "quote": "Assign account managers;",
    },
    {
        "id": "AC-2-C", "provision": "ac-2_smt.c", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": "Require organization-defined prerequisites and criteria for group and role membership.",
        "conditions": ["The prerequisites and criteria are the organization-defined parameter ac-02_odp.01, not encoded"],
        "overrides": [],
        "quote": "Require {{ insert: param, ac-02_odp.01 }} for group and role membership;",
    },
    {
        "id": "AC-2-E", "provision": "ac-2_smt.e", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": "Require approvals by organization-defined personnel or roles for requests to create accounts.",
        "conditions": ["The approving personnel or roles are the organization-defined parameter ac-02_odp.03, not encoded"],
        "overrides": [],
        "quote": "Require approvals by {{ insert: param, ac-02_odp.03 }} for requests to create accounts;",
    },
    {
        "id": "AC-2-F", "provision": "ac-2_smt.f", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": "Create, enable, modify, disable, and remove accounts in accordance with organization-defined policy, procedures, prerequisites, and criteria.",
        "conditions": ["The governing policy, procedures, prerequisites, and criteria are the organization-defined parameter ac-02_odp.04, not encoded"],
        "overrides": [],
        "quote": "Create, enable, modify, disable, and remove accounts in accordance with {{ insert: param, ac-02_odp.04 }};",
    },
    {
        "id": "AC-2-G", "provision": "ac-2_smt.g", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": "Monitor the use of accounts.",
        "conditions": [], "overrides": [],
        "quote": "Monitor the use of accounts;",
    },
    {
        "id": "AC-2-J", "provision": "ac-2_smt.j", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": "Review accounts for compliance with account management requirements at an organization-defined frequency.",
        "conditions": ["The review frequency is the organization-defined parameter ac-02_odp.10, not encoded"],
        "overrides": [],
        "quote": "Review accounts for compliance with account management requirements {{ insert: param, ac-02_odp.10 }};",
    },
    {
        "id": "AC-2-K", "provision": "ac-2_smt.k", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": "Establish and implement a process for changing shared or group account authenticators when individuals are removed from the group.",
        "conditions": ["Applies only if shared or group account authenticators are deployed", "Triggered when individuals are removed from the group"],
        "overrides": [],
        "quote": "Establish and implement a process for changing shared or group account authenticators (if deployed) when individuals are removed from the group;",
    },
    {
        "id": "AC-2-L", "provision": "ac-2_smt.l", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": "Align account management processes with personnel termination and transfer processes.",
        "conditions": [], "overrides": [],
        "quote": "Align account management processes with personnel termination and transfer processes.",
    },
    {
        "id": "AC-2-1", "provision": "ac-2.1", "section": "ac-2.1", "kind": "duty", "actor": ORG,
        "statement": "Support the management of system accounts using organization-defined automated mechanisms.",
        "conditions": ["The automated mechanisms are the organization-defined parameter ac-02.01_odp, not encoded"],
        "overrides": [],
        "quote": "Support the management of system accounts using {{ insert: param, ac-02.01_odp }}.",
    },
    {
        "id": "AC-2-3", "provision": "ac-2.3", "section": "ac-2.3", "kind": "duty", "actor": ORG,
        "statement": "Disable accounts within an organization-defined time period when the accounts have expired, are no longer associated with a user or individual, are in violation of organizational policy, or have been inactive for an organization-defined time period.",
        "conditions": [
            "The time period to disable is the organization-defined parameter ac-02.03_odp.01, not encoded",
            "The account has expired, or",
            "The account is no longer associated with a user or individual, or",
            "The account is in violation of organizational policy, or",
            "The account has been inactive for the organization-defined time period ac-02.03_odp.02, not encoded",
        ],
        "overrides": [],
        "quote": "Disable accounts within {{ insert: param, ac-02.03_odp.01 }} when the accounts: (a) Have expired; (b) Are no longer associated with a user or individual; (c) Are in violation of organizational policy; or (d) Have been inactive for {{ insert: param, ac-02.03_odp.02 }}.",
    },
]
