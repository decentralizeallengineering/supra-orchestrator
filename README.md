![supra-orchestrator](docs/banner.gif)

# supra-orchestrator

A small command line tool that keeps the orders, state and facts of several Claude Code sessions in plain files.

When many agents work for one person, orders get reworded and "done" is claimed without proof. `supra` stores each order in the person's exact words, refuses "done" without evidence, and lists what is stale.

One team on one tracker? GitHub Issues do this job. Take `supra` when agents must write the ledger themselves, from a shell, without an account.

The number in the picture: `supra order score` on a demo order split into five asks: two done (1 each), one built (0.6), one partial (0.4), one open (0).

## Install

Ubuntu and Debian refuse `pip install` outside a virtual environment. There, first run `sudo apt install git python3-venv && python3 -m venv .venv && . .venv/bin/activate`.

    pip install git+https://github.com/decentralizeallengineering/supra-orchestrator

Python 3.9 or newer, no dependencies. On Ubuntu and Debian use `pipx` instead of `pip`. From a checkout: `python -m supra`.

## Example

    export SUPRA_HOME=$PWD/fleet && supra init "$SUPRA_HOME"
    supra order new "Make the installer work on a clean machine." --owner worker-a
    supra order state O1 done
    supra order state O1 done --evidence "clean-machine install ran, window shows 2.0"
    supra audit

The third line is refused with `supra: state done needs --evidence`. The last prints `audit clean: 1 order(s) in` and the path of the ledger.

## Commands

- `supra init <dir>` copies the templates and never overwrites. Rename `PROXY-CLAUDE.md` or `GOVERNOR-CLAUDE.md` to `CLAUDE.md` in the folder of that session.
- `supra order new "<exact words>" [--owner SESSION]` adds a row to `ORDERS.md` and prints its id.
- `supra order state <id> open|done|blocked [--evidence TEXT]`. Evidence is required for done and blocked.
- `supra order split <id> <file>` cuts the text of a big order into asks: headings become workstreams, bullets become asks. The order cannot be done while one of its asks is not DONE.
- `supra order ask add|merge|supersede|state|list` changes them. `supra order score` prints a percent complete: DONE 1, BUILT 0.6, PARTIAL 0.4, OPEN 0.
- `supra order intake <file>` keeps a message word for word, with its time, in `ops/log.md`.
- `supra state add "<line>"` appends to `STATE.md`. The line must end with `RESULT: DONE|FAILED|BLOCKED - <evidence>`. Past 150 lines (`$SUPRA_STATE_MAX`) the oldest entries move to `STATE-ARCHIVE.md`.
- `supra facts add "<text>"` appends a dated line to `FACTS.md`.
- `supra audit [--hours N]` lists orders open longer than N hours (default 24) and DONE rows without evidence. Exit status 1 if it finds any, 3 if the folder holds no `ORDERS.md`.
- `supra job add <id> <agent> <result-file> <what...>` and `supra job set <id> <state> [verdict...]` keep the open jobs.
- `supra now` writes `NOW.md`: open jobs, the last `VERDICT:` line of each result file, and recent changes. Run it from a timer.
- `supra wake <source> <text...>` appends to `wake.log`, which a waiting session can watch.

All files live in `$SUPRA_HOME` (default: the current directory). Set it in your shell profile, so that every terminal finds the same ledger.

## Limits

- It checks that evidence was given, not that the evidence is true.
- Sessions may write at the same moment: a file lock keeps every row. On Windows there is no lock.

## Also here

Each folder is a separate tool with its own README and tests.

| folder | what it does |
|---|---|
| [`billet`](billet) | Hand a long session over to a fresh successor with a checked brief. |
| [`diplomat`](diplomat) | One idle session per machine: alarms, load relief, sessions back after a planned restart. |
| [`flagboard`](flagboard) | One table where any agent says "this is wasteful"; every flag gets an answer. |
| [`oldest-asks`](oldest-asks) | Search old transcripts for what you asked and never got, oldest first. |
| [`hooks/boot_hook.py`](hooks/boot_hook.py) | Start a launched session without a typed message. |

The method behind it: [operating model](docs/operating-model.md), [short form](docs/method.md), [task loop](docs/adaptive-loop.md), [review findings to red tests](docs/review-to-red-tests.md).

## Remove

    pip uninstall supra-orchestrator      # or: pipx uninstall supra-orchestrator

Your files in `$SUPRA_HOME` stay; delete that folder yourself when you no longer need the orders. If you use them, also take out: the `SUPRA_HOME` line in your shell profile, the timer that runs `supra now`, and the `boot_hook.py` and `supra now --since` entries in `~/.claude/settings.json`.

## Tests

    python -m pytest tests

## License

Apache-2.0. See LICENSE and NOTICE.
