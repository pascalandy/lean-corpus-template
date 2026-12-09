"""Rules block: Privacy Act (P-21), collection, use and disclosure of
personal information (ss. 3 in part, 4, 5, 7, 8(1) and 8(2)).

Encoded data only. tools/check_rules.py checks it against
src-data/canada-privacy-act/corpus.json and renders
Rules/PrivacyActCollectionUseDisclosure.lean. The second reading
and its corrections are recorded in
verifications/privacy-act-collection-use-disclosure/.
"""

BLOCK = {
    "id": "privacy-act-collection-use-disclosure",
    "name": "PrivacyActCollectionUseDisclosure",
    "title": "Privacy Act (P-21): collection, use and disclosure of personal information",
    "corpus": "canada-privacy-act",
    "document": "P-21",
    # a subdivision designation starts with "(": 8(2), 5(3)(a)
    "openers": "(",
    # (rule id, target provision, override kind): the edges a reader
    # combines first, proved to exist in the encoding
    "combos": [
        ("PA-5-3", "5(1)", "exception"),
        ("PA-5-3", "5(2)", "exception"),
    ],
}

RULES = [
    {
        "id": "PA-3-GI",
        "provision": "3",
        "section": "3",
        "kind": "definition",
        "actor": "the Act",
        "statement": "A government institution is any department or ministry of state of the Government of Canada, or any body or office, listed in the schedule, and any parent Crown corporation, and any wholly-owned subsidiary of such a corporation, within the meaning of section 83 of the Financial Administration Act. The schedule's list and the meaning imported from section 83 of the Financial Administration Act are not encoded.",
        "conditions": [
            "Paragraph (a): a department or ministry of state of the Government of Canada, or a body or office, listed in the schedule",
            "Paragraph (b): a parent Crown corporation, or a wholly-owned subsidiary of a parent Crown corporation, with the meaning in section 83 of the Financial Administration Act",
        ],
        "overrides": [],
        "quote": "government institution means (a) any department or ministry of state of the Government of Canada, or any body or office, listed in the schedule, and (b) any parent Crown corporation, and any wholly-owned subsidiary of such a corporation, within the meaning of section 83 of the Financial Administration Act;",
    },
    {
        "id": "PA-3-PI",
        "provision": "3",
        "section": "3",
        "kind": "definition",
        "actor": "the Act",
        "statement": "Personal information is information about an identifiable individual that is recorded in any form. Only the general words are encoded; the listed inclusions and the exclusions that follow them in section 3 are not.",
        "conditions": [
            "The information is about an identifiable individual",
            "The information is recorded in any form",
        ],
        "overrides": [],
        "quote": "personal information means information about an identifiable individual that is recorded in any form",
    },
    {
        "id": "PA-4",
        "provision": "4",
        "section": "4",
        "kind": "prohibition",
        "actor": "a government institution",
        "statement": "A government institution must not collect personal information unless it relates directly to an operating program or activity of the institution.",
        "conditions": [
            "The prohibition lifts only where the information relates directly to an operating program or activity of the institution",
        ],
        "overrides": [],
        "quote": "No personal information shall be collected by a government institution unless it relates directly to an operating program or activity of the institution.",
        "defLinks": ["PA-3-GI", "PA-3-PI"],
    },
    {
        "id": "PA-5-1",
        "provision": "5(1)",
        "section": "5",
        "kind": "duty",
        "actor": "a government institution",
        "statement": "A government institution must, wherever possible, collect personal information intended for an administrative purpose directly from the individual to whom it relates. The section 3 definition of administrative purpose is not encoded in this block.",
        "conditions": [
            "Wherever possible",
            "The information is intended to be used for an administrative purpose",
            "Does not apply where the individual authorizes otherwise",
            "Does not apply where the information may be disclosed to the institution under subsection 8(2)",
        ],
        "overrides": [],
        "quote": "A government institution shall, wherever possible, collect personal information that is intended to be used for an administrative purpose directly from the individual to whom it relates",
        "defLinks": ["PA-3-GI", "PA-3-PI"],
    },
    {
        "id": "PA-5-2",
        "provision": "5(2)",
        "section": "5",
        "kind": "duty",
        "actor": "a government institution",
        "statement": "A government institution must inform any individual from whom it collects personal information about the individual of the purpose for which the information is being collected.",
        "conditions": [
            "The institution collects personal information about the individual from that individual",
        ],
        "overrides": [],
        "quote": "A government institution shall inform any individual from whom the institution collects personal information about the individual of the purpose for which the information is being collected.",
        "defLinks": ["PA-3-GI", "PA-3-PI"],
    },
    {
        "id": "PA-5-3",
        "provision": "5(3)",
        "section": "5",
        "kind": "applicationGate",
        "actor": "a government institution",
        "statement": "The duties in subsections 5(1) and 5(2) do not apply where compliance with them might result in the collection of inaccurate information, or defeat the purpose or prejudice the use for which the information is collected.",
        "defLinks": ["PA-3-GI", "PA-3-PI"],
        "conditions": [
            "Compliance might result in the collection of inaccurate information, or",
            "Compliance might defeat the purpose or prejudice the use for which information is collected",
        ],
        "overrides": [
            {"kind": "exception", "target": "5(1)", "words": "Subsections (1) and (2) do not apply",
             "note": "One phrase carries the edges to 5(1) and 5(2)."},
            {"kind": "exception", "target": "5(2)", "words": "Subsections (1) and (2) do not apply",
             "note": ""},
        ],
        "quote": "Subsections (1) and (2) do not apply where compliance therewith might (a) result in the collection of inaccurate information; or (b) defeat the purpose or prejudice the use for which information is collected.",
    },
    {
        "id": "PA-7",
        "provision": "7",
        "section": "7",
        "kind": "prohibition",
        "actor": "a government institution",
        "statement": "Personal information under the control of a government institution must not, without the consent of the individual to whom it relates, be used by the institution, except for the purpose for which the information was obtained or compiled by the institution or a use consistent with that purpose, or for a purpose for which it may be disclosed to the institution under subsection 8(2).",
        "conditions": [
            "The information is under the control of the institution",
            "The individual has not consented",
            "Use is allowed for the purpose for which the information was obtained or compiled by the institution or for a use consistent with that purpose",
            "Use is allowed for a purpose for which the information may be disclosed to the institution under subsection 8(2)",
        ],
        "overrides": [],
        "quote": "Personal information under the control of a government institution shall not, without the consent of the individual to whom it relates, be used by the institution except (a) for the purpose for which the information was obtained or compiled by the institution or for a use consistent with that purpose; or (b) for a purpose for which the information may be disclosed to the institution under subsection 8(2).",
        "defLinks": ["PA-3-GI", "PA-3-PI"],
    },
    {
        "id": "PA-8-1",
        "provision": "8(1)",
        "section": "8",
        "kind": "prohibition",
        "actor": "a government institution",
        "statement": "Personal information under the control of a government institution must not, without the consent of the individual to whom it relates, be disclosed by the institution except in accordance with section 8. Of the rest of section 8, only subsection 8(2) is encoded in this block; subsections 8(3) to 8(8) are not.",
        "conditions": [
            "The information is under the control of the institution",
            "The individual has not consented",
            "Disclosure in accordance with section 8 is not prohibited (a carve-out of this rule itself, not an override of another provision; of section 8, subsection 8(2) is encoded as PA-8-2)",
        ],
        "overrides": [],
        "quote": "Personal information under the control of a government institution shall not, without the consent of the individual to whom it relates, be disclosed by the institution except in accordance with this section.",
        "defLinks": ["PA-3-GI", "PA-3-PI"],
    },
    {
        "id": "PA-8-2",
        "provision": "8(2)",
        "section": "8",
        "kind": "permission",
        "actor": "a government institution",
        "statement": "Subject to any other Act of Parliament, personal information under the control of a government institution may be disclosed in the cases that subsection 8(2) lists. Only the chapeau and paragraph (a), disclosure for the purpose for which the information was obtained or compiled by the institution or a use consistent with that purpose, are encoded; the other listed cases are not.",
        "conditions": [
            "The information is under the control of the institution",
            "Disclosure for the purpose for which the information was obtained or compiled by the institution or for a use consistent with that purpose",
        ],
        "overrides": [
            {"kind": "subjectTo", "target": "any other Act of Parliament", "words": "Subject to any other Act of Parliament",
             "note": "Target outside the corpus: any other Act of Parliament."},
        ],
        "quote": "Subject to any other Act of Parliament, personal information under the control of a government institution may be disclosed (a) for the purpose for which the information was obtained or compiled by the institution or for a use consistent with that purpose;",
        "defLinks": ["PA-3-GI", "PA-3-PI"],
    },
]
