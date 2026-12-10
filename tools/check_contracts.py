#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Check cross-file contracts between prompts, docs, schema, justfile and CI.

Usage:
  uv run tools/check_contracts.py [--root <repo-root>]

Guards against prompt/doc/schema/justfile drift in both the full template
and a copy stripped with `just remove-examples`. Exit 1 on any failure.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

if __package__:
    from . import corpus as C
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import corpus as C  # type: ignore[import-not-found]

ROOT = Path(C.ROOT)

SHARED_PREFIXES = (
    "Corpus/",
    "tools/",
    "schema/",
    "prompts/",
    "docs/",
    "tests/",
    "template/",
    ".github/",
)
TEMPLATE_ONLY_RECIPES = ("lint-contracts", "lint-tools", "test", "mutate", "remove-examples")
TEMPLATE_ONLY_PATHS = ("tools/check_contracts.py", "tests/e2e", "tests/model", "pyproject.toml", "template/")
SHARED_FILES = {
    "Corpus.lean",
    "justfile",
    "lakefile.toml",
    "lean-toolchain",
    "pyproject.toml",
    "README.md",
    "METHOD.md",
    "AGENTS.md",
    "LICENSE",
    "NOTICE",
}
DOC_FILES = (
    "AGENTS.md",
    "METHOD.md",
    "README.md",
    "docs/rule-shape.md",
    "docs/judge.md",
    "docs/error-patterns.md",
)
CHARTER_PLACEHOLDERS = ("<adapter-name>", "<corpus-id>", "<block-id>")
RECIPE_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9_-]*)(?:\s[^:]*)?:(?!=)")
JUST_CMD_RE = re.compile(r"(?<![A-Za-z0-9_/-])just\s+([a-z][a-z0-9-]*(?:\s+[a-z][a-z0-9-]*)*)")
NON_RECIPE_TOKENS = {"the", "a", "an", "to", "for", "with", "from", "in", "on", "of", "one", "that", "as", "by", "or", "and", "it", "not", "only", "once", "yet", "now", "when", "then", "also", "still", "runs", "fails", "exits"}
PATH_TOKEN_RE = re.compile(r"`([^`\n]+)`|\]\(([^)\n]+)\)")
BARE_PATH_RE = re.compile(r"(?<![A-Za-z0-9_./:-])([A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+)(?![A-Za-z0-9_./-]|://)")
UPSTREAM_CTX_RE = re.compile(r"\s+(?:and\s+`[^`\n]+`\s+)?(?:of|in)\s+\[?lean-[a-z-]+-law\b")
UNTIL_STEP_RE = re.compile(
    r"Do not read[^.]*?\b([A-Za-z0-9_.-]+\.(?:py|json|md))\b[^.]*?\buntil step (\d+)\b",
    re.IGNORECASE,
)


def parse_just_recipes(justfile_text: str) -> set[str]:
    recipes: set[str] = set()
    for line in justfile_text.splitlines():
        if line.startswith("set "):
            continue
        m = RECIPE_RE.match(line)
        if m:
            recipes.add(m.group(1))
    return recipes


def parse_remove_examples_paths(justfile_text: str) -> list[str]:
    lines = justfile_text.splitlines()
    start = next((i + 1 for i, line in enumerate(lines) if re.match(r"^remove-examples\s*:", line)), None)
    if start is None:
        return []
    recipe_lines: list[str] = []
    for line in lines[start:]:
        if line and not line.startswith((" ", "\t")):
            break
        recipe_lines.append(line.strip())
    commands = re.sub(r"\\\n", " ", "\n".join(recipe_lines)).splitlines()
    out: list[str] = []
    for cmd in commands:
        if not cmd.startswith("rm "):
            continue
        for tok in cmd.split()[1:]:
            if not tok.startswith("-"):
                out.append(tok.rstrip("/"))
    return out


def _strip_urls(text: str) -> str:
    return re.sub(r"https?://\S+", "", text)


def _doc_targets(root: Path) -> list[Path]:
    targets: list[Path] = []
    for rel in DOC_FILES:
        p = root / rel
        if p.exists():
            targets.append(p)
    prompts_dir = root / "prompts"
    if prompts_dir.is_dir():
        targets.extend(sorted(prompts_dir.glob("*.md")))
    return targets


def _check_just_commands_in_files(root: Path, paths: list[Path], recipes: set[str], target_label: str) -> list[str]:
    problems: list[str] = []
    for path in paths:
        rel = path.relative_to(root).as_posix()
        text = C.read_text(path)
        # Check inline code spans and fenced code blocks only to avoid English prose ("just one").
        snippets: list[str] = []
        for idx, chunk in enumerate(re.split(r"(?m)^```[^\n]*$", text)):
            if idx % 2 == 1:
                snippets.extend(chunk.splitlines())
            else:
                snippets.extend(re.findall(r"`([^`\n]+)`", chunk))
        for snip in snippets:
            for m in JUST_CMD_RE.finditer(snip):
                for tok in m.group(1).split():
                    if tok in NON_RECIPE_TOKENS:
                        break
                    if tok not in recipes:
                        problems.append(
                            f"{rel}: references unknown just recipe 'just {tok}' "
                            f"(define '{tok}' in {target_label} or update {rel} to an existing recipe)"
                        )
    return problems


def check_just_commands(root: Path, recipes: set[str]) -> list[str]:
    return _check_just_commands_in_files(root, _doc_targets(root), recipes, "justfile")


def _extract_candidate_paths(text: str, *, include_bare_in_fence: bool = False) -> list[str]:
    found: list[str] = []
    cleaned = _strip_urls(text)
    for m in PATH_TOKEN_RE.finditer(cleaned):
        if m.group(1) and UPSTREAM_CTX_RE.match(cleaned[m.end() :]):
            continue
        raw = str(m.group(1) or m.group(2)).strip()
        if not raw or "://" in raw or raw.startswith("#"):
            continue
        for raw_tok in re.split(r"[\s,;()]+", raw):
            tok = raw_tok.strip("'\"`,:;").removeprefix("../").rstrip(".")
            if not tok or "<" in tok or ">" in tok or "*" in tok:
                continue
            found.append(tok)
    if include_bare_in_fence:
        _, fences = _prompt_fences(cleaned)
        for fence in fences:
            for m in BARE_PATH_RE.finditer(fence):
                tok = m.group(1).strip(".,:;")
                if tok not in found:
                    found.append(tok)
    return found


def check_shared_paths(root: Path, example_paths: list[str]) -> list[str]:
    problems: list[str] = []
    for path in _doc_targets(root):
        rel = path.relative_to(root).as_posix()
        text = C.read_text(path)
        is_prompt = rel.startswith("prompts/")
        for tok in _extract_candidate_paths(text, include_bare_in_fence=is_prompt):
            if tok.startswith(SHARED_PREFIXES) or tok in SHARED_FILES:
                target = root / tok
                if not target.exists():
                    problems.append(
                        f"{rel}: shared path '{tok}' does not exist "
                        f"(create '{tok}' or fix the path in {rel})"
                    )
            if is_prompt:
                for ex in example_paths:
                    if tok == ex or tok.startswith(ex + "/"):
                        problems.append(
                            f"{rel}: local example path '{tok}' is deleted by 'just remove-examples' "
                            f"(link the upstream URL in pascalandy/lean-corpus-template instead)"
                        )
                        break
    return problems


def check_schema_sync(root: Path) -> list[str]:
    problems: list[str] = []
    schema_path = root / "schema" / "corpus.schema.json"
    if not schema_path.exists():
        return problems
    schema = json.loads(C.read_text(schema_path))
    charter_path = root / "prompts" / "00-charter.md"
    if charter_path.exists():
        charter = C.read_text(charter_path)
        if "schema/corpus.schema.json" not in charter:
            problems.append(
                "prompts/00-charter.md: does not reference schema/corpus.schema.json "
                "(read schema/corpus.schema.json in step 1 so naming rules stay synced)"
            )
        for field in ("id", "name"):
            pat = schema["properties"][field]["pattern"]
            if pat not in charter:
                problems.append(
                    f"prompts/00-charter.md: missing schema pattern {pat!r} for corpus '{field}' "
                    f"(copy exact pattern {pat!r} from schema/corpus.schema.json)"
                )
    golden_schema_path = root / "schema" / "golden.schema.json"
    if golden_schema_path.exists():
        golden_schema = json.loads(C.read_text(golden_schema_path))
        want_pat = schema["properties"]["id"]["pattern"]
        got_pat = golden_schema["properties"]["corpus"]["pattern"]
        if got_pat != want_pat:
            problems.append(
                f"schema/golden.schema.json: corpus pattern {got_pat!r} differs from "
                f"schema/corpus.schema.json id pattern {want_pat!r} "
                f"(update schema/golden.schema.json properties.corpus.pattern to {want_pat!r})"
            )
        golden_prompt_path = root / "prompts" / "02-golden.md"
        if golden_prompt_path.exists() and "schema/golden.schema.json" not in C.read_text(golden_prompt_path):
            problems.append(
                "prompts/02-golden.md: does not reference schema/golden.schema.json "
                "(add schema/golden.schema.json to the Read only list in prompts/02-golden.md)"
            )
    return problems


def _prompt_fences(text: str) -> tuple[str, list[str]]:
    parts = text.split("```")
    return parts[0], parts[1 : len(parts) - 1 : 2]


def check_prompt_placeholders(root: Path) -> list[str]:
    problems: list[str] = []
    charter_path = root / "prompts" / "00-charter.md"
    if not charter_path.exists():
        return problems
    charter_text = C.read_text(charter_path)
    for p_name in (
        "01-read-source.md",
        "02-golden.md",
        "03-adapter.md",
        "04-verify.md",
        "05-rules-block.md",
    ):
        p_path = root / "prompts" / p_name
        if not p_path.exists():
            continue
        _, fences = _prompt_fences(C.read_text(p_path))
        for fence in fences:
            intro = fence.partition("\n1.")[0]
            for ph in CHARTER_PLACEHOLDERS:
                if ph in fence and ph not in charter_text:
                    problems.append(
                        f"prompts/{p_name}: uses {ph} which prompts/00-charter.md never defines "
                        f"(declare {ph} in prompts/00-charter.md)"
                    )
                if ph in ("<adapter-name>", "<corpus-id>") and ph in fence and ph not in intro:
                    problems.append(
                        f"prompts/{p_name}: body uses {ph} without listing it in the prompt intro "
                        f"(add {ph} to the Names / Read only lines before step 1 in prompts/{p_name})"
                    )
            if "golden.json" in fence and "<corpus-id>" not in intro:
                problems.append(
                    f"prompts/{p_name}: references golden.json without listing <corpus-id> in the prompt intro "
                    f"(add <corpus-id> to the Names / Read only lines in prompts/{p_name} so golden.json sets 'corpus')"
                )
    judge_path = root / "prompts" / "06-judge-block.md"
    if judge_path.exists():
        header, fences = _prompt_fences(C.read_text(judge_path))
        norm_fences = [" ".join(f.split()) for f in fences]
        for ph, needle in (("<packet folder>", "packet folder"), ("<output path>", "output path")):
            if any(ph in f for f in norm_fences) and needle not in header.lower():
                problems.append(
                    f"prompts/06-judge-block.md: fence uses {ph} without explaining '{needle}' in the setup header "
                    "(document it above the code fence in prompts/06-judge-block.md)"
                )
    start_path = root / "prompts" / "start.md"
    if start_path.exists():
        start_text = C.read_text(start_path)
        for req in ("prompts/00-charter.md", "prompts/04-verify.md", "prompts/05-rules-block.md", "prompts/06-judge-block.md"):
            if req not in start_text:
                problems.append(
                    f"prompts/start.md: missing reference to {req} "
                    f"(wire {req} into prompts/start.md)"
                )
    return problems


def _numbered_steps(fence: str) -> dict[int, str]:
    steps: dict[int, list[str]] = {}
    cur: int | None = None
    for line in fence.splitlines():
        m = re.match(r"^(\d+)\.\s+(.*)", line)
        if m:
            cur = int(m.group(1))
            steps[cur] = [m.group(2)]
        elif cur is not None and (line.startswith("   ") or line == ""):
            steps[cur].append(line)
        else:
            cur = None
    return {k: "\n".join(v) for k, v in steps.items()}


def check_step_order_guards(root: Path) -> list[str]:
    problems: list[str] = []
    prompts_dir = root / "prompts"
    if not prompts_dir.is_dir():
        return problems
    for path in sorted(prompts_dir.glob("*.md")):
        rel = path.relative_to(root).as_posix()
        _, fences = _prompt_fences(C.read_text(path))
        for fence in fences:
            steps = _numbered_steps(fence)
            for m in UNTIL_STEP_RE.finditer(fence):
                artifact, step_num = m.group(1), int(m.group(2))
                step_body = steps.get(step_num)
                if step_body is None or artifact not in step_body:
                    problems.append(
                        f"{rel}: ordering guard says 'until step {step_num}' for '{artifact}', "
                        f"but step {step_num} does not mention '{artifact}' "
                        f"(update the step number in {rel} to match the numbered step that reads '{artifact}')"
                    )
    return problems


def check_test_layout(root: Path) -> list[str]:
    problems: list[str] = []
    tests_dir = root / "tests"
    if not tests_dir.is_dir():
        return problems
    for path in sorted(tests_dir.rglob("*.py")):
        name = path.name
        if not (name.startswith("test_") or name.endswith("_test.py")):
            continue
        rel_tests = path.relative_to(tests_dir)
        if len(rel_tests.parts) < 2 or rel_tests.parts[0] not in ("e2e", "model"):
            rel = path.relative_to(root).as_posix()
            problems.append(
                f"{rel}: test file outside tests/e2e/ or tests/model/ "
                f"(move {rel} into tests/e2e/ or tests/model/ per AGENTS.md)"
            )
    return problems


def check_ci_contracts(root: Path) -> list[str]:
    problems: list[str] = []
    ci_path = root / ".github" / "workflows" / "check.yml"
    if not ci_path.exists():
        return problems
    ci_text = C.read_text(ci_path)
    checks: list[tuple[str, str]] = [
        ("just check", "CI must run the same 'just check' gate as local runs"),
        ("git status --porcelain -- Gen Rules results", "CI must catch untracked generated files, not only 'git diff'"),
    ]
    if (root / "template").is_dir():
        checks.extend(
            [
                ("just remove-examples", "CI must invoke 'just remove-examples' rather than duplicating rm paths"),
                ("just mutate", "CI must mutation-test changed Python tools with mutmut"),
            ]
        )
    for required, reason in checks:
        if required not in ci_text:
            problems.append(f".github/workflows/check.yml: missing '{required}' ({reason})")
    return problems


def check_derived_template(root: Path) -> list[str]:
    tpl_dir = root / "template"
    if not tpl_dir.is_dir():
        return []
    problems: list[str] = []
    just_p = tpl_dir / "justfile"
    ci_p = tpl_dir / "check.yml"
    agents_p = tpl_dir / "AGENTS.md"
    for p in (just_p, ci_p, agents_p):
        if not p.exists():
            rel = p.relative_to(root).as_posix()
            problems.append(f"{rel}: missing derived-project starter file (restore {rel})")
    if just_p.exists():
        derived_recipes = parse_just_recipes(C.read_text(just_p))
        for forbidden in TEMPLATE_ONLY_RECIPES:
            if forbidden in derived_recipes:
                problems.append(
                    f"template/justfile: contains template-only recipe '{forbidden}' "
                    "(remove it so derived projects run only corpus checks)"
                )
        derived_docs = [p for p in _doc_targets(root) if p.name != "start.md" and p.name not in ("README.md", "METHOD.md", "AGENTS.md")]
        if agents_p.exists():
            derived_docs.append(agents_p)
        problems.extend(_check_just_commands_in_files(root, derived_docs, derived_recipes, "template/justfile"))
    if ci_p.exists():
        ci_text = C.read_text(ci_p)
        for required, reason in (
            ("just check", "derived CI must run 'just check'"),
            ("git status --porcelain -- Gen Rules results", "derived CI must catch untracked generated files"),
        ):
            if required not in ci_text:
                problems.append(f"template/check.yml: missing '{required}' ({reason})")
        for forbidden in ("just remove-examples", "just mutate"):
            if forbidden in ci_text:
                problems.append(
                    f"template/check.yml: contains template-only command '{forbidden}' "
                    "(remove it from derived-project CI)"
                )
    if agents_p.exists():
        agents_text = C.read_text(agents_p)
        for forbidden in TEMPLATE_ONLY_PATHS:
            if forbidden in agents_text:
                problems.append(
                    f"template/AGENTS.md: references template-only path '{forbidden}' "
                    "(remove it from derived-project AGENTS.md)"
                )
    return problems


def check_all(root: Path) -> list[str]:
    just_path = root / "justfile"
    if not just_path.exists():
        return ["justfile: missing from repository root (restore justfile)"]
    just_text = C.read_text(just_path)
    recipes = parse_just_recipes(just_text)
    example_paths = parse_remove_examples_paths(just_text)
    problems: list[str] = []
    problems.extend(check_just_commands(root, recipes))
    problems.extend(check_shared_paths(root, example_paths))
    problems.extend(check_schema_sync(root))
    problems.extend(check_prompt_placeholders(root))
    problems.extend(check_step_order_guards(root))
    problems.extend(check_test_layout(root))
    problems.extend(check_ci_contracts(root))
    problems.extend(check_derived_template(root))
    return problems


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    root = ROOT
    if len(args) == 2 and args[0] == "--root":
        root = Path(args[1]).resolve()
    elif args:
        print("usage: check_contracts.py [--root <repo-root>]", file=sys.stderr)
        return 2
    problems = check_all(root)
    for p in problems:
        print(" -", p)
    if problems:
        print(f"contracts: {len(problems)} problems")
        return 1
    print("contracts: ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
