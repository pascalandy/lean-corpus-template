"""Rules block: NIST SP 800-53 rev5, AC-2 Account Management (base
control items a to l, enhancements AC-2(1) and AC-2(3)).

Encoded data only. tools/check_rules.py checks it against
src-data/nist-800-53r5/corpus.json and renders
Rules/NistAc2AccountManagement.lean. The draft, the second readings
and the corrections are recorded in
verifications/nist-ac-2-account-management/.

Provision designations are the OSCAL part ids (ac-2_smt.a), so a
provision is its section label (ac-2) followed by "_". Rule ids are
NIST- followed by the provision flattened with hyphens.
Parameters stay as the source's insert markers: their values are
organization-defined and are not encoded, and each statement that
depends on one says so.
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


def param(pid):
    return f"the organization-defined value of parameter {pid} (not encoded)"


RULES = [
    {
        "id": "NIST-ac-2-smt-a", "provision": "ac-2_smt.a", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": "Define and document the types of accounts allowed and the types specifically prohibited for use within the system.",
        "conditions": [], "overrides": [],
        "quote": "Define and document the types of accounts allowed and specifically prohibited for use within the system;",
    },
    {
        "id": "NIST-ac-2-smt-b", "provision": "ac-2_smt.b", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": "Assign account managers.",
        "conditions": [], "overrides": [],
        "quote": "Assign account managers;",
    },
    {
        "id": "NIST-ac-2-smt-c", "provision": "ac-2_smt.c", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": f"Require {param('ac-02_odp.01')} for group and role membership.",
        "conditions": [], "overrides": [],
        "quote": "Require {{ insert: param, ac-02_odp.01 }} for group and role membership;",
    },
    {
        "id": "NIST-ac-2-smt-d", "provision": "ac-2_smt.d", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": f"Specify the authorized users of the system; group and role membership; and access authorizations (privileges) and {param('ac-02_odp.02')} for each account.",
        "conditions": ["The access authorizations and the ac-02_odp.02 value are specified for each account"], "overrides": [],
        "quote": "d. Specify: 1. Authorized users of the system; 2. Group and role membership; and 3. Access authorizations (i.e., privileges) and {{ insert: param, ac-02_odp.02 }} for each account;",
    },
    {
        "id": "NIST-ac-2-smt-e", "provision": "ac-2_smt.e", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": f"Require approvals by {param('ac-02_odp.03')} for requests to create accounts.",
        "conditions": ["The request is a request to create an account"], "overrides": [],
        "quote": "Require approvals by {{ insert: param, ac-02_odp.03 }} for requests to create accounts;",
    },
    {
        "id": "NIST-ac-2-smt-f", "provision": "ac-2_smt.f", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": f"Create, enable, modify, disable, and remove accounts in accordance with {param('ac-02_odp.04')}.",
        "conditions": ["Each creation, enabling, modification, disabling and removal conforms to the value of parameter ac-02_odp.04"], "overrides": [],
        "quote": "Create, enable, modify, disable, and remove accounts in accordance with {{ insert: param, ac-02_odp.04 }};",
    },
    {
        "id": "NIST-ac-2-smt-g", "provision": "ac-2_smt.g", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": "Monitor the use of accounts.",
        "conditions": [], "overrides": [],
        "quote": "Monitor the use of accounts;",
    },
    {
        "id": "NIST-ac-2-smt-h", "provision": "ac-2_smt.h", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": f"Notify account managers and {param('ac-02_odp.05')} within {param('ac-02_odp.06')} when accounts are no longer required, within {param('ac-02_odp.07')} when users are terminated or transferred, and within {param('ac-02_odp.08')} when system usage or need-to-know changes for an individual.",
        "conditions": [
            "Notice within the ac-02_odp.06 period when accounts are no longer required",
            "Notice within the ac-02_odp.07 period when users are terminated or transferred",
            "Notice within the ac-02_odp.08 period when system usage or need-to-know changes for an individual",
        ],
        "overrides": [],
        "quote": "h. Notify account managers and {{ insert: param, ac-02_odp.05 }} within: 1. {{ insert: param, ac-02_odp.06 }} when accounts are no longer required; 2. {{ insert: param, ac-02_odp.07 }} when users are terminated or transferred; and 3. {{ insert: param, ac-02_odp.08 }} when system usage or need-to-know changes for an individual;",
    },
    {
        "id": "NIST-ac-2-smt-i", "provision": "ac-2_smt.i", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": f"Authorize access to the system based on a valid access authorization, intended system usage, and {param('ac-02_odp.09')}.",
        "conditions": [
            "Access is based on a valid access authorization",
            "Access is based on intended system usage",
            "Access is based on the value of parameter ac-02_odp.09",
        ],
        "overrides": [],
        "quote": "i. Authorize access to the system based on: 1. A valid access authorization; 2. Intended system usage; and 3. {{ insert: param, ac-02_odp.09 }};",
    },
    {
        "id": "NIST-ac-2-smt-j", "provision": "ac-2_smt.j", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": f"Review accounts for compliance with account management requirements, as qualified by {param('ac-02_odp.10')}.",
        "conditions": [], "overrides": [],
        "quote": "Review accounts for compliance with account management requirements {{ insert: param, ac-02_odp.10 }};",
    },
    {
        "id": "NIST-ac-2-smt-k", "provision": "ac-2_smt.k", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": "Establish and implement a process for changing shared or group account authenticators when individuals are removed from the group.",
        "conditions": [
            "Applies only if shared or group account authenticators are deployed",
            "The process changes the authenticators when individuals are removed from the group; the removal is when the change happens, not a condition of establishing the process",
        ],
        "overrides": [],
        "quote": "Establish and implement a process for changing shared or group account authenticators (if deployed) when individuals are removed from the group;",
    },
    {
        "id": "NIST-ac-2-smt-l", "provision": "ac-2_smt.l", "section": "ac-2", "kind": "duty", "actor": ORG,
        "statement": "Align account management processes with personnel termination and transfer processes.",
        "conditions": [], "overrides": [],
        "quote": "Align account management processes with personnel termination and transfer processes.",
    },
    {
        "id": "NIST-ac-2-1", "provision": "ac-2.1", "section": "ac-2.1", "kind": "duty", "actor": ORG,
        "statement": f"Support the management of system accounts using {param('ac-02.01_odp')}.",
        "conditions": [], "overrides": [],
        "quote": "Support the management of system accounts using {{ insert: param, ac-02.01_odp }}.",
    },
    {
        "id": "NIST-ac-2-3", "provision": "ac-2.3", "section": "ac-2.3", "kind": "duty", "actor": ORG,
        "statement": f"Disable accounts within {param('ac-02.03_odp.01')} when the accounts have expired, are no longer associated with a user or individual, are in violation of organizational policy, or have been inactive for {param('ac-02.03_odp.02')}.",
        "conditions": [
            "Disabling happens within the period that parameter ac-02.03_odp.01 sets",
            "The account has expired, or",
            "The account is no longer associated with a user or individual, or",
            "The account is in violation of organizational policy, or",
            "The account has been inactive for the period that parameter ac-02.03_odp.02 sets",
        ],
        "overrides": [],
        "quote": "Disable accounts within {{ insert: param, ac-02.03_odp.01 }} when the accounts: (a) Have expired; (b) Are no longer associated with a user or individual; (c) Are in violation of organizational policy; or (d) Have been inactive for {{ insert: param, ac-02.03_odp.02 }}.",
    },
]
