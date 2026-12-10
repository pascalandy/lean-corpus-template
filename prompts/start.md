# Start a corpus project

Use this to start a new project from this template. Give the agent the corpus and nothing else: links to the raw source, or the files themselves. The agent works out from the source what the corpus is, and runs every step of [METHOD.md](../METHOD.md) for you. It stops at three gates for your decisions.

Copy the fence, then put the corpus after "Corpus:".

```
Start a corpus project from the template
https://github.com/pascalandy/lean-corpus-template. You orchestrate: you
run each step of its METHOD.md with that step's prompt in prompts/, and
you stop at three gates for the human.

Corpus:

1. Create the project. Read enough of the corpus to name it, then create
   a private repository from the template and clone it where you keep
   projects:
     gh repo create lean-<short-name> \
       --template pascalandy/lean-corpus-template --private
   It stays private until the human approves the charter, because the
   licence is not known yet. Done when the clone exists.
2. In the clone, run `just remove-examples`, then `just check`. This
   deletes the examples and template-maintenance checks, and switches
   `justfile`, `.github/workflows/check.yml` and `AGENTS.md` to the
   corpus-project defaults. Done when `just check` exits 0. Commit.
3. Step 00, prompts/00-charter.md, with the corpus above. Gate 1: show the
   charter and stop. The human approves the scope, chooses the first rules
   block among the candidates, and says whether the repository becomes
   public.
4. Replace README.md with this project's own: what the corpus is, its
   source and licence, how to run it, and a pointer to NOTICE for the
   credits. Keep LICENSE and NOTICE, and review AGENTS.md for any
   project-specific rules.
5. Steps 01 to 04, in order. On a NOT DONE verdict, run the loop at the
   end of prompts/04-verify.md once: the new step 03 agent also reads
   adapters/<adapter-name>/VERIFICATION.md. Gate 2: show the judge's
   verdict from that file and the counts from results/<corpus-id>.json,
   then stop.
6. Step 05 for the block CHARTER.md records as chosen: fill the Block
   line of prompts/05-rules-block.md from CHARTER.md. Step 05 asks for
   step 06 readings in its section 6. Each time the step 05 agent hands
   one back because it cannot start it, run prompts/06-judge-block.md in
   a new agent, then start a new step 05 agent that continues at its
   section 6 with the verdicts. Gate 3: show the block's record in
   verifications/<block-id>/README.md, then stop.

Roles: run each step from 01 on, and each run of step 04, in its own new
agent, given only that step's prompt. The roles in CHARTER.md then stay
apart: the adapter author reads golden.json only when prompt 03 says so,
and never sees step 02's report. Judges (step 04 run 2 and step 06) come
from another model family than the author when you can start one;
otherwise label the run same-family (docs/judge.md) and say so at the
next gate. When you cannot start a separate agent, stop at that step and
tell the human which prompt to run in a fresh session.

Commit after each step, except step 02: its golden.json goes in with
the adapter of step 03. `just check` exits 0 before every commit.
```

To run the steps by hand instead, see [METHOD.md](../METHOD.md).
