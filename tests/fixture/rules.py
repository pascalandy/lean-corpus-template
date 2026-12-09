"""Rules block of the seeded-fault fixture (tests/fixture/corpus.json).

tools/seeded_faults.py checks and renders it in a temporary directory
only; `just check-rules` never sees it.
"""

BLOCK = {
    "id": "fixture-retention",
    "name": "FixtureRetention",
    "title": "Fixture: keeping records",
    "corpus": "fixture",
    "document": "F-1",
    "openers": "(",
    "combos": [("F-2-2", "2(1)", "exception")],
}

RULES = [
    {
        "id": "F-1-REC",
        "provision": "1",
        "section": "1",
        "kind": "definition",
        "actor": "the document",
        "statement": "A record is any information kept in writing.",
        "conditions": [],
        "overrides": [],
        "quote": "record means any information kept in writing",
    },
    {
        "id": "F-2-1",
        "provision": "2(1)",
        "section": "2",
        "kind": "duty",
        "actor": "a keeper",
        "statement": "A keeper must retain every record.",
        "conditions": [],
        "overrides": [],
        "quote": "A keeper shall retain every record.",
        "defLinks": ["F-1-REC"],
    },
    {
        "id": "F-2-2",
        "provision": "2(2)",
        "section": "2",
        "kind": "exemption",
        "actor": "a keeper",
        "statement": "The duty to retain does not apply to a copy.",
        "conditions": ["The record is a copy"],
        "overrides": [{"kind": "exception", "target": "2(1)", "words": "Subsection (1) does not apply"}],
        "quote": "Subsection (1) does not apply to a copy.",
    },
]
