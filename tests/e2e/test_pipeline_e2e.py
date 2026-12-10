"""End-to-end tests for the shared corpus-neutral CLI tools.

Runs against tests/fixture/ and isolated temporary directories so the suite
passes identically both in the template and after `just remove-examples`.
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tools import check_contracts as CC
from tools import check_golden as CG
from tools import check_rules as CR
from tools import corpus as C
from tools import emit_lean as EL
from tools import seeded_faults as SF
from tools import validate_corpus as VC

FIXTURE = Path(C.ROOT) / "tests" / "fixture"


def _copy_fixture_corpus() -> dict[str, Any]:
    return copy.deepcopy(C.load(FIXTURE / "corpus.json"))


def _copy_fixture_golden() -> dict[str, Any]:
    return copy.deepcopy(C.load(FIXTURE / "golden.json"))


def _copy_fixture_block() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    block, rules = CR.load_block(FIXTURE / "rules.py")
    return copy.deepcopy(block), copy.deepcopy(rules)


def _write_json(path: Path, data: Any) -> Path:
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    return path


def _write_block(path: Path, block: Any, rules: Any) -> Path:
    path.write_text(f"BLOCK = {block!r}\nRULES = {rules!r}\n", encoding="utf-8")
    return path


def _make_minimal_repo(tmp_path: Path) -> Path:
    """Create a self-contained stripped template copy for contract CLI tests."""
    repo = tmp_path / "repo"
    for rel in (
        "justfile",
        "pyproject.toml",
        "AGENTS.md",
        "METHOD.md",
        "README.md",
        "LICENSE",
        "NOTICE",
        "Corpus.lean",
        "lakefile.toml",
        "lean-toolchain",
    ):
        src = Path(C.ROOT) / rel
        if src.exists():
            dst = repo / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    for d in ("schema", "prompts", "docs", "Corpus", "tools", ".github", "tests", "template"):
        src_d = Path(C.ROOT) / d
        if src_d.exists():
            shutil.copytree(src_d, repo / d, ignore=shutil.ignore_patterns("__pycache__"))
    return repo


def test_validate_corpus_cli_accepts_fixture_frontmatter_and_sectionless_schedule(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["validate_corpus.py", str(FIXTURE / "corpus.json")])
    assert VC.main() == 0
    assert capsys.readouterr().out == "fixture: valid (1 documents, 3 sections)\n"

    corpus = _copy_fixture_corpus()
    corpus["documents"][0]["references"].extend(
        [
            {"kind": "external", "site": "frontmatter", "target": "F-1"},
            {"kind": "external", "site": "sch1:", "target": "F-1"},
        ]
    )
    p = _write_json(tmp_path / "c.json", corpus)
    assert VC.main([str(p)]) == 0
    assert capsys.readouterr().out == "fixture: valid (1 documents, 3 sections)\n"

    dup_corpus = _copy_fixture_corpus()
    dup_corpus["documents"][0]["sections"].append(copy.deepcopy(dup_corpus["documents"][0]["sections"][0]))
    p_dup = _write_json(tmp_path / "dup.json", dup_corpus)
    assert VC.main([str(p_dup)]) == 0
    assert capsys.readouterr().out == "fixture: valid (1 documents, 4 sections)\n"


def test_validate_corpus_cli_rejects_bad_usage_invalid_corpora_and_caps_at_50(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert VC.main([]) == 2
    assert capsys.readouterr().err == "usage: validate_corpus.py <corpus.json>\n"

    bad_schema = _copy_fixture_corpus()
    bad_schema["documents"][0]["id"] = ""
    p = _write_json(tmp_path / "bad_schema.json", bad_schema)
    assert VC.main([str(p)]) == 1
    out_lines = capsys.readouterr().out.splitlines()
    assert out_lines[0].startswith(" - schema: documents/0/id:")
    assert out_lines[0].endswith("(fix corpus.json to match schema/corpus.schema.json)")
    assert out_lines[-1] == f"{p}: 1 problems"

    bad = _copy_fixture_corpus()
    doc1 = copy.deepcopy(bad["documents"][0])
    doc2 = copy.deepcopy(bad["documents"][0])
    doc2["id"] = "F.1"
    doc3 = copy.deepcopy(bad["documents"][0])
    doc3["sections"].append(copy.deepcopy(doc3["sections"][0]))
    doc3["references"].append({"kind": "internal", "site": "body:999", "target": "1"})
    bad["documents"] = [doc1, doc2, doc3]
    p2 = _write_json(tmp_path / "bad_extra.json", bad)
    assert VC.main([str(p2)]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        " - colliding Lean module 'Doc_F_1' for document ids 'F-1' and 'F.1' (change one document id so alphanumeric characters differ)",
        " - duplicate document id 'F-1' (give each document a unique id in corpus.json)",
        " - F-1: reference site 'body:999' is no section (use 'frontmatter', '<ctx>:', or '<ctx>:<label>' of an existing section)",
        f"{p2}: 3 problems",
    ]

    many_bad = _copy_fixture_corpus()
    many_bad["documents"][0]["references"] = [
        {"kind": "internal", "site": f"body:bad{i}", "target": "1"} for i in range(51)
    ]
    p3 = _write_json(tmp_path / "many_bad.json", many_bad)
    assert VC.main([str(p3)]) == 1
    many_lines = capsys.readouterr().out.splitlines()
    assert len(many_lines) == 51
    assert many_lines[0].startswith(" - F-1: reference site 'body:bad0'")
    assert many_lines[49].startswith(" - F-1: reference site 'body:bad49'")
    assert many_lines[50] == f"{p3}: 51 problems"


def test_emit_lean_cli_writes_exact_gen_and_results_and_rejects_collisions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert EL.main([]) == 2
    assert capsys.readouterr().err == "usage: emit_lean.py <corpus.json>\n"

    monkeypatch.setattr(C, "ROOT", str(tmp_path))
    corpus = _copy_fixture_corpus()
    corpus["source"]["name"] = "Fixture §1"
    corpus["documents"][0]["sections"][0]["placeholder"] = True
    corpus["documents"][0]["references"].extend(
        [
            {"kind": "external", "site": "body:2", "target": "F-1"},
            {"kind": "external", "site": "body:3", "target": "EXT-MISS"},
        ]
    )
    corpus["documents"][0]["excluded"] = [
        {"reason": "table", "what": "ref"},
        {"reason": "table", "what": "ref"},
    ]

    gdir = tmp_path / "Gen" / "Fixture"
    gdir.mkdir(parents=True)
    (tmp_path / "results").mkdir()
    stale = gdir / "Doc_Stale.lean"
    stale.write_text("-- stale\n", encoding="utf-8")
    keep = gdir / "README.txt"
    keep.write_text("keep", encoding="utf-8")

    cpath = _write_json(tmp_path / "corpus.json", corpus)
    monkeypatch.setattr(sys, "argv", ["emit_lean.py", str(cpath)])
    assert EL.main() == 0
    assert capsys.readouterr().out == "fixture: 1 documents, 3 sections, 4 references, 1 faults -> Gen/Fixture/\n"
    assert not stale.exists()
    assert keep.exists()

    assert (tmp_path / "Gen" / "Fixture.lean").read_text(encoding="utf-8") == (
        "-- Generated by tools/emit_lean.py. Do not edit by hand.\n"
        "import Gen.Fixture.Index\n"
        "import Gen.Fixture.Doc_F_1\n"
    )
    assert (gdir / "Index.lean").read_text(encoding="utf-8") == (
        "-- Generated by tools/emit_lean.py from corpus.json. Do not edit by hand.\n"
        "-- Corpus index of fixture: document ids, then the catalog.\n"
        "\n"
        "set_option maxRecDepth 8192\n"
        "set_option maxHeartbeats 0\n"
        "set_option linter.unusedSimpArgs false\n"
        "\n"
        "namespace Gen.Fixture\n"
        "\n"
        'def index : List String := ["F-1"]\n'
        "\n"
        "end Gen.Fixture\n"
    )
    assert (gdir / "Doc_F_1.lean").read_text(encoding="utf-8") == (
        "-- Generated by tools/emit_lean.py from corpus.json. Do not edit by hand.\n"
        "import Corpus.Basic\n"
        "import Gen.Fixture.Index\n"
        "\n"
        "set_option maxRecDepth 8192\n"
        "set_option maxHeartbeats 0\n"
        "set_option linter.unusedSimpArgs false\n"
        "\n"
        "namespace Gen.Fixture\n"
        "\n"
        "open Corpus\n"
        "\n"
        'def doc_F_1 : Document := { id := "F-1", title := "Fixture document", '
        'sections := [{ ctx := "body", label := "1", subs := [] }, '
        '{ ctx := "body", label := "2", subs := ["ss:(1)", "ss:(2)"] }, '
        '{ ctx := "body", label := "3", subs := [] }], '
        'defs := ["record"], '
        'internalRefs := [("body:3", "2", 1)], '
        'externalRefs := [("body:2", "F-1", 0), ("body:3", "EXT-MISS", 1)], '
        'defRefs := [("body:2", "record", 0)] }\n'
        "\n"
        "theorem doc_F_1_internal : internalFaults doc_F_1 = [] := by decide\n"
        'theorem doc_F_1_external : externalFaults index doc_F_1 = [("body:3", "EXT-MISS")] := by decide\n'
        "theorem doc_F_1_defrefs : defRefFaults doc_F_1 = [] := by decide\n"
        "\n"
        "end Gen.Fixture\n"
    )

    summary_text = (tmp_path / "results" / "fixture.json").read_text(encoding="utf-8")
    expected_summary = {
        "corpus": "fixture",
        "name": "Fixture",
        "source": corpus["source"],
        "indexSize": 1,
        "documents": [
            {
                "id": "F-1",
                "module": "Gen.Fixture.Doc_F_1",
                "sections": 3,
                "placeholders": 1,
                "subdivisions": 2,
                "definitions": 1,
                "references": {"internal": 1, "external": 2, "definition": 1},
                "faults": {"internal": [], "external": [["body:3", "EXT-MISS"]], "definition": []},
                "duplicates": [],
                "excluded": {"table": 2},
            }
        ],
    }
    assert summary_text == json.dumps(expected_summary, indent=1, ensure_ascii=False) + "\n"
    assert "Fixture §1" in summary_text

    alt_root = tmp_path / "alt"
    dup_c = _copy_fixture_corpus()
    dup_c["documents"][0]["sections"].append(copy.deepcopy(dup_c["documents"][0]["sections"][1]))
    docs_alt, nf_alt = EL.emit_corpus(dup_c, root=alt_root)
    assert nf_alt == 0 and len(docs_alt) == 1
    assert docs_alt[0]["duplicates"] == [["body", "2"]]
    assert (alt_root / "Gen" / "Fixture" / "Doc_F_1.lean").exists()
    assert json.loads((alt_root / "results" / "fixture.json").read_text(encoding="utf-8"))["documents"][0]["duplicates"] == [
        ["body", "2"]
    ]

    coll = _copy_fixture_corpus()
    coll["documents"].append(copy.deepcopy(coll["documents"][0]))
    coll["documents"][1]["id"] = "F.1"
    cpath2 = _write_json(tmp_path / "coll.json", coll)
    assert EL.main([str(cpath2)]) == 1
    assert (
        capsys.readouterr().err
        == "error: colliding Lean module 'Doc_F_1' for document ids 'F-1' and 'F.1' "
        "(change one document id so alphanumeric characters differ)\n"
    )


def test_check_golden_cli_zero_inputs_valid_multi_file_and_schema_failures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert CG.main([]) == 0
    assert capsys.readouterr().out == "0 golden files: nothing to check\n"

    src_dir = tmp_path / "src-data" / "fixture"
    src_dir.mkdir(parents=True)
    shutil.copy2(FIXTURE / "corpus.json", src_dir / "corpus.json")
    monkeypatch.setattr(C, "SRC_DATA", str(tmp_path / "src-data"))
    monkeypatch.chdir(tmp_path)

    monkeypatch.setattr(sys, "argv", ["check_golden.py", str(FIXTURE / "golden.json")])
    assert CG.main() == 0
    assert capsys.readouterr().out == f"{FIXTURE / 'golden.json'}: 14 of 14 expectations hold\n"

    bad_g = _copy_fixture_golden()
    bad_g["documents"]["F-1"]["sectionCounts"] = 3
    gp = _write_json(tmp_path / "bad_golden.json", bad_g)
    assert CG.main([str(gp), str(FIXTURE / "golden.json")]) == 1
    g_lines = capsys.readouterr().out.splitlines()
    assert g_lines[0].startswith(
        " - schema: documents/F-1: Additional properties are not allowed ('sectionCounts' was unexpected)"
    )
    assert g_lines[0].endswith("(fix golden.json to match schema/golden.schema.json)")
    assert f"{gp}: 0 of 1 expectations hold" in g_lines
    assert f"{FIXTURE / 'golden.json'}: 14 of 14 expectations hold" in g_lines


def test_check_rules_cli_zero_inputs_check_only_render_and_multi_block_failures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert CR.main([]) == 0
    assert capsys.readouterr().out == "0 rules blocks: nothing to check\n"

    repo_root = Path(__file__).resolve().parents[2]
    src_dir = tmp_path / "src-data" / "fixture"
    src_dir.mkdir(parents=True)
    shutil.copy2(FIXTURE / "corpus.json", src_dir / "corpus.json")
    shutil.copytree(repo_root / "schema", tmp_path / "schema")
    monkeypatch.setattr(C, "SRC_DATA", str(tmp_path / "src-data"))
    monkeypatch.setattr(C, "ROOT", str(tmp_path))
    subdir = tmp_path / "sub"
    subdir.mkdir()
    monkeypatch.chdir(subdir)

    monkeypatch.setattr(sys, "argv", ["check_rules.py", "--check-only", str(FIXTURE / "rules.py")])
    assert CR.main() == 0
    out = capsys.readouterr().out
    assert out == (
        "fixture-retention: 3 rules, 1 override edges (1 resolve inside the block, 0 marked unencoded)\n"
        "fixture-retention: all quote, override-words, section, provision, defLink and formula checks pass\n"
    )
    assert not (tmp_path / "Rules").exists()

    assert CR.main([str(FIXTURE / "rules.py")]) == 0
    assert (tmp_path / "Rules" / "FixtureRetention.lean").exists()
    assert not (subdir / "Rules").exists()
    assert "fixture-retention: rendered Rules/FixtureRetention.lean\n" in capsys.readouterr().out

    non_dict_bp = _write_block(tmp_path / "non_dict.py", "not-a-dict", "not-a-list")
    weird_rules_bp = _write_block(
        tmp_path / "weird_rules.py",
        {},
        [
            "not-a-dict",
            {"provision": "1", "overrides": "not-a-list"},
            {"provision": "2", "overrides": ["not-a-dict", {"kind": "exception", "target": "1", "words": "x"}]},
            {"provision": "3"},
        ],
    )
    assert CR.main(["--check-only", str(non_dict_bp), str(weird_rules_bp), str(FIXTURE / "rules.py")]) == 1
    multi_out = capsys.readouterr().out
    assert f"{non_dict_bp}: 0 rules, 0 override edges (0 resolve inside the block, 0 marked unencoded)" in multi_out
    assert " - BLOCK must be a dict (see docs/rule-shape.md)" in multi_out
    assert f"{non_dict_bp}: 1 CHECK FAILURES" in multi_out
    assert f"{weird_rules_bp}: 4 rules, 2 override edges (1 resolve inside the block, 1 marked unencoded)" in multi_out
    assert "fixture-retention: all quote, override-words, section, provision, defLink and formula checks pass" in multi_out


def test_check_contracts_cli_passes_on_real_repo_and_catches_historical_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["check_contracts.py"])
    assert CC.main(["--bad-flag"]) == 2
    assert capsys.readouterr().err == "usage: check_contracts.py [--root <repo-root>]\n"

    repo = _make_minimal_repo(tmp_path)
    monkeypatch.setattr(sys, "argv", ["check_contracts.py", "--root", str(repo)])
    assert CC.main() == 0
    assert capsys.readouterr().out == "contracts: ok\n"

    assert CC.main([]) == 0
    assert capsys.readouterr().out == "contracts: ok\n"

    p01 = repo / "prompts" / "01-read-source.md"
    p01.write_text(
        p01.read_text(encoding="utf-8").replace(
            "https://github.com/pascalandy/lean-corpus-template/blob/main/adapters/canada-justice-xml/MODEL.md",
            "adapters/canada-justice-xml/MODEL.md",
        ),
        encoding="utf-8",
    )
    p00 = repo / "prompts" / "00-charter.md"
    p00.write_text(
        p00.read_text(encoding="utf-8").replace("^[A-Z][A-Za-z0-9]*$", "valid Lean module name"),
        encoding="utf-8",
    )
    p02 = repo / "prompts" / "02-golden.md"
    p02.write_text(
        p02.read_text(encoding="utf-8").replace("<adapter-name>, <corpus-id>", "<adapter-name>"),
        encoding="utf-8",
    )
    p04 = repo / "prompts" / "04-verify.md"
    p04.write_text(
        p04.read_text(encoding="utf-8").replace("until step 4", "until step 3"),
        encoding="utf-8",
    )
    readme = repo / "README.md"
    readme.write_text(
        readme.read_text(encoding="utf-8")
        + "\nInline `just bad-inline`.\n```bash\njust check\n```\nMiddle text.\n```bash\njust nonexistent-recipe\n```\n",
        encoding="utf-8",
    )

    assert CC.main(["--root", str(repo)]) == 1
    out_lines = capsys.readouterr().out.splitlines()
    assert any(
        line
        == " - prompts/01-read-source.md: local example path 'adapters/canada-justice-xml/MODEL.md' "
        "is deleted by 'just remove-examples' (link the upstream URL in pascalandy/lean-corpus-template instead)"
        for line in out_lines
    )
    assert any(
        line
        == " - prompts/00-charter.md: missing schema pattern '^[A-Z][A-Za-z0-9]*$' for corpus 'name' "
        "(copy exact pattern '^[A-Z][A-Za-z0-9]*$' from schema/corpus.schema.json)"
        for line in out_lines
    )
    assert any(
        line
        == " - prompts/02-golden.md: references golden.json without listing <corpus-id> in the prompt intro "
        "(add <corpus-id> to the Names / Read only lines in prompts/02-golden.md so golden.json sets 'corpus')"
        for line in out_lines
    )
    assert any(
        line.startswith(" - prompts/04-verify.md: ordering guard says 'until step 3' for 'parse.py'")
        for line in out_lines
    )
    assert any(
        line
        == " - README.md: references unknown just recipe 'just bad-inline' "
        "(define 'bad-inline' in justfile or update README.md to an existing recipe)"
        for line in out_lines
    )
    assert any(
        line
        == " - README.md: references unknown just recipe 'just nonexistent-recipe' "
        "(define 'nonexistent-recipe' in justfile or update README.md to an existing recipe)"
        for line in out_lines
    )
    assert out_lines[-1] == f"contracts: {len(out_lines) - 1} problems"


def test_seeded_faults_standalone_seed_text_and_main(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    out_file = tmp_path / "joined.lean"
    SF.standalone(
        [
            "import Corpus.Basic\nimport Gen.Fixture.Index\ndef a := 1\ndef a := 1",
            "import Corpus.Basic\nimport Corpus.Rules\ndef b := 2",
        ],
        str(out_file),
    )
    assert out_file.read_text(encoding="utf-8") == (
        "import Corpus.Basic\nimport Corpus.Rules\ndef a := 1\ndef a := 1\ndef b := 2\n"
    )

    dst = tmp_path / "seeded.lean"
    SF.seed_text(str(out_file), str(dst), r"def a := 1", "def a := 2")
    assert dst.read_text(encoding="utf-8").count("def a := 2") == 1
    assert dst.read_text(encoding="utf-8").count("def a := 1") == 1

    with pytest.raises(SystemExit, match="seed pattern not found"):
        SF.seed_text(str(out_file), str(dst), r"missing_pattern", "x")

    long_err = "E" * 150
    seen_lean: dict[str, str] = {}
    seen_parents: dict[str, Path] = {}
    clean_dir_listing: set[str] = set()
    seen_validate_cmds: list[list[str]] = []

    def fake_run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        assert kwargs.get("check") is False
        assert kwargs.get("cwd") == C.ROOT
        assert kwargs.get("capture_output") is True
        assert kwargs.get("text") is True
        if cmd[:3] == ["lake", "env", "lean"]:
            p = Path(cmd[3])
            assert p.exists()
            seen_lean[p.name] = p.read_text(encoding="utf-8")
            seen_parents[p.name] = p.parent
            if p.name == "clean.lean":
                clean_dir_listing.update(os.listdir(p.parent))
                return subprocess.CompletedProcess(cmd, 0, "", "")
            return subprocess.CompletedProcess(cmd, 1, f"{long_err}\nsecond line", "")
        assert cmd == ["uv", "run", os.path.join(C.ROOT, "tools", "validate_corpus.py"), os.path.join(SF.FIXTURE, "corpus.json")]
        seen_validate_cmds.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "line1\nline2\nfixture: valid (1 documents, 3 sections)\n", "")

    real_load = SF.C.load
    real_load_block = SF.R.load_block
    loaded_by_name: dict[str, Any] = {}
    loaded_rules_ref: list[dict[str, Any]] = []

    def spy_load(path: str | os.PathLike[str]) -> Any:
        val = real_load(path)
        loaded_by_name[Path(path).name] = val
        return val

    def spy_load_block(path: str | os.PathLike[str]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        blk, rls = real_load_block(path)
        loaded_rules_ref[:] = rls
        return blk, rls

    real_g_check = SF.G.check
    real_r_check = SF.R.check
    g_calls: list[tuple[dict[str, Any], dict[str, Any] | None]] = []
    r_calls: list[tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any] | None]] = []

    def spy_g_check(golden: dict[str, Any], corpus: dict[str, Any] | None = None) -> tuple[int, list[str]]:
        g_calls.append((copy.deepcopy(golden), copy.deepcopy(corpus)))
        return real_g_check(golden, corpus)

    def spy_r_check(
        block: dict[str, Any], rules: list[dict[str, Any]], corpus: dict[str, Any] | None = None
    ) -> tuple[dict[str, Any] | None, list[str]]:
        r_calls.append((copy.deepcopy(block), copy.deepcopy(rules), copy.deepcopy(corpus)))
        return real_r_check(block, rules, corpus)

    monkeypatch.setattr(SF.subprocess, "run", fake_run)
    monkeypatch.setattr(SF.C, "load", spy_load)
    monkeypatch.setattr(SF.R, "load_block", spy_load_block)
    monkeypatch.setattr(SF.G, "check", spy_g_check)
    monkeypatch.setattr(SF.R, "check", spy_r_check)

    assert SF.main() == 0
    sf_lines = capsys.readouterr().out.splitlines()

    assert len(seen_validate_cmds) == 1
    assert set(seen_lean) == {"clean.lean", "seed1.lean", "seed2.lean", "seed5.lean"}
    assert clean_dir_listing == {"doc.lean", "rules.lean", "clean.lean"}
    assert len(set(seen_parents.values())) == 1
    assert seen_lean["clean.lean"].count("namespace Gen.Fixture") == 2
    assert 'internalRefs := [("body:3", "2999", 1)]' in seen_lean["seed1.lean"]
    assert 'internalRefs := [("body:3", "2", 2)]' in seen_lean["seed2.lean"]
    assert '    sectionLabel := "1999",\n' in seen_lean["seed5.lean"]

    assert "sectionCounts" not in loaded_by_name["golden.json"]["documents"]["F-1"]
    assert loaded_rules_ref[1]["defLinks"] == ["F-1-REC"]

    assert len(g_calls) == 5
    assert g_calls[0][1] is not None
    assert g_calls[1][1] is not None
    assert g_calls[1][1]["documents"][0]["references"][0]["target"] == "2999"
    assert g_calls[2][1] is not None
    assert g_calls[2][1]["documents"][0]["references"][0]["target"] == "2"
    assert g_calls[2][1]["documents"][0]["excluded"] == [{"reason": "seeded", "what": "section"}]
    assert g_calls[3][0]["documents"]["F-1"]["sectionCounts"] == 3
    assert "excluded" not in g_calls[3][1]["documents"][0] if g_calls[3][1] is not None else False
    assert g_calls[4][0]["documents"]["F-1"]["sectionCount"] == 4
    assert loaded_by_name["golden.json"]["documents"]["F-1"]["sectionCount"] == 3
    assert g_calls[4][1] is not None
    assert len(g_calls[4][1]["documents"][0]["sections"]) == 4
    assert g_calls[4][1]["documents"][0]["sections"][3]["label"] == "2"
    assert len(loaded_by_name["corpus.json"]["documents"][0]["sections"]) == 3

    assert len(r_calls) == 6
    assert r_calls[1][1][1]["quote"] == "A keeper may retain every record."
    assert " shall " in r_calls[2][1][1]["quote"]
    assert r_calls[2][1][0]["formula"] == {"lit": "0/0"}
    assert "formula" not in r_calls[3][1][0]
    assert r_calls[3][1][2]["overrides"][0]["words"] == ""
    assert r_calls[4][1][2]["overrides"][0]["words"] != ""
    assert r_calls[4][1][1]["id"] == "BADID"
    assert r_calls[5][1][1]["id"] == "F-2-1"
    assert r_calls[5][1][1]["defLinks"] == []

    assert sf_lines[0] == "OK      schema: fixture corpus.json validates  fixture: valid (1 documents, 3 sections)"
    assert sf_lines[1] == "OK      kernel: fixture data and rules check  "
    assert sf_lines[2] == "OK      golden: fixture expectations hold  "
    assert sf_lines[3] == "OK      checker: fixture rules pass  "
    assert sf_lines[4] == f"CAUGHT  kernel: broken internal reference  {'E' * 140}"
    assert sf_lines[5] == f"CAUGHT  kernel: wrong reference position  {'E' * 140}"
    assert sf_lines[6].startswith("CAUGHT  golden: broken reference in corpus.json  F-1 faults.internal extra:")
    assert sf_lines[7].startswith("CAUGHT  checker: wrong quote  F-2-1: quote is not a verbatim substring")
    assert sf_lines[8] == f"CAUGHT  kernel: rule section missing from document  {'E' * 140}"
    assert sf_lines[9].startswith("CAUGHT  checker: zero denominator  F-1-REC: bad formula node")
    assert sf_lines[10].startswith("CAUGHT  checker: empty override words  F-2-2: empty override words")
    assert sf_lines[11].startswith("CAUGHT  golden: unlisted exclusion reason  F-1 excludedCounts.seeded:")
    assert sf_lines[12].startswith("CAUGHT  checker: bad rule id format  BADID: rule id 'BADID'")
    assert sf_lines[13].startswith("CAUGHT  checker: missing defLink  F-2-1: uses defined term")
    assert sf_lines[14].startswith("CAUGHT  golden: unknown golden.json key  schema: documents/F-1:")
    assert sf_lines[15].startswith("CAUGHT  golden: duplicate section identity  F-1 duplicates extra:")
    assert sf_lines[16] == "seeded faults: 12 of 12 caught"

    def broken_baseline_run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        if cmd[:3] == ["lake", "env", "lean"]:
            return subprocess.CompletedProcess(cmd, 1, "B" * 150, "")
        return subprocess.CompletedProcess(cmd, 0, "ok\n", "")

    monkeypatch.setattr(SF.subprocess, "run", broken_baseline_run)
    monkeypatch.setattr(SF.G, "check", lambda *_a, **_kw: (1, ["G" * 150]))
    monkeypatch.setattr(SF.R, "check", lambda *_a, **_kw: (None, ["R" * 150]))
    assert SF.main() == 1
    bad_lines = capsys.readouterr().out.splitlines()
    assert f"BROKEN  kernel: fixture data and rules check  {'B' * 140}" in bad_lines
    assert f"BROKEN  golden: fixture expectations hold  {'G' * 140}" in bad_lines
    assert f"BROKEN  checker: fixture rules pass  {'R' * 140}" in bad_lines

    monkeypatch.setattr(SF.G, "check", real_g_check)
    monkeypatch.setattr(SF.R, "check", real_r_check)

    def missed_seed_run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        if cmd[:3] == ["lake", "env", "lean"]:
            return subprocess.CompletedProcess(cmd, 0, "", "")
        return subprocess.CompletedProcess(cmd, 0, "ok\n", "")

    monkeypatch.setattr(SF.subprocess, "run", missed_seed_run)
    assert SF.main() == 1
    missed_out = capsys.readouterr().out
    assert "MISSED  kernel: broken internal reference  " in missed_out
    assert "seeded faults: 9 of 12 caught" in missed_out

    monkeypatch.setattr(SF.subprocess, "run", fake_run)
    monkeypatch.setattr(SF.V, "validate", lambda _c: ["unexpected validation failure"])
    assert SF.main() == 1
    val_fail_out = capsys.readouterr().out
    assert "MISSED  golden: duplicate section identity  unexpected validation failure" in val_fail_out
    assert "seeded faults: 11 of 12 caught" in val_fail_out


def test_cli_subprocess_smoke() -> None:
    """Confirm CLI scripts run cleanly as standalone subprocesses."""
    repo_root = Path(__file__).resolve().parents[2]
    r = subprocess.run(
        [sys.executable, str(repo_root / "tools" / "validate_corpus.py"), str(repo_root / "tests" / "fixture" / "corpus.json")],
        check=False,
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    assert "fixture: valid (1 documents, 3 sections)" in r.stdout
    assert os.access(repo_root / "tools" / "check_contracts.py", os.X_OK)
