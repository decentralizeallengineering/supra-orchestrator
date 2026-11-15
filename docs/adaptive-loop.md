# Adaptive task loop (design)

Task in; landed change or one clear handoff file out; no orchestrator turn between.

- A lead model reads the whole handoff and the code area each step and picks the move. There are no fixed rungs. Moves: feed (whole files to a cheap model with the lead's own instructions), diagnose, repack the context, hand to a strong editor, split the task, stop. Code only executes and measures. Every move is appended to a table (time, task, step, lead, move, args, result, tokens): the data that tells which moves work.
- Fixed, and only protective: the judge. Tests by script, in a container without network. The red test must pass; the suites must not be worse than trunk; the diff touches no protected path, no existing test, no symlink, no nested `.git`, and adds no code that mentions test-framework machinery (a patch that detects the test is refused).
- Model-facing trees are copies without closed paths, and their git directory lives outside the tree, with no fsmonitor and no hooks. Model-written code runs only in the container; model text is parsed, never executed.
- Bounded output back to a model: keep only FAILED and ERROR lines, assertion lines, test headers, the summary line and file:line locations; cut each line to 300 characters and the whole to 6000. Never raw stdout.
- One handoff file per task, under 60K characters, rebuilt each step: task, test, moves so far, diagnoses, notes. A fenced block from an old attempt is replaced by a placeholder when it was a patch that cheated.
- Spend rules: paid calls only through a meter with a floor; a rate window (requests and tokens per minute, Retry-After honored); after a failure no model request for 300 s, shared by all workers.
- Land: commit from current trunk (code commit, then tests commit), one independent review by a different model family than the author's, the merge tool's check, then submit. Never push.
- State per task in a file: a killed loop resumes. One lock file, one pid file. Restart only when no child (editor, review, merge check) runs.
