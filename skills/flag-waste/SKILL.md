---
name: flag-waste
description: Use when, during a task, you see something wasteful or backwards, such as a step done twice, a check that can pass without the work, a tool that fights you, a prompt that packs too much. Not for ordinary bugs in the task itself, which you fix or report normally.
---

# Flag waste on the board

Raising a flag never replaces or delays your task. Flag it, then finish the task.

With a shell:

    flag "what is wasteful" --fix "what would be better" --who YOURNAME

Add `--urgent` only for vast waste: a disk filling up, a loop spending tokens with no result.

Without a shell, end your final answer with one line per point, each on its own line:

    FLAG: <what is wasteful> -> <what would be better>
    FLAG URGENT: <the same, when the waste is vast>

Whoever started you collects them with `flag harvest ANSWER_FILE`.

A good flag names one thing, says what it costs and what would be better:

- `FLAG: the prompt packs 14 whole files and asks for full-file output -> send the file the change touches and accept a diff`
- `FLAG: the check passes when the file exists, not when it runs -> compare its output with the expected text`

When you settle one: `flag close ID "what was done, or why not"`. Every flag gets an answer.
