![supra-orchestrator](docs/banner.webp)

# supra-orchestrator

**Run many Claude Code sessions from one seat.** Your exact words in one ledger, a state for every ask, and nothing counts as done without evidence.

[![tests](https://img.shields.io/github/actions/workflow/status/decentralizeallengineering/supra-orchestrator/tests.yml?label=tests&labelColor=000000)](https://github.com/decentralizeallengineering/supra-orchestrator/actions) [![release](https://img.shields.io/github/v/release/decentralizeallengineering/supra-orchestrator?color=f0dfae&labelColor=000000)](https://github.com/decentralizeallengineering/supra-orchestrator/releases) [![python](https://img.shields.io/badge/python-3.9%2B-f0dfae?labelColor=000000)](https://github.com/decentralizeallengineering/supra-orchestrator#readme) [![license](https://img.shields.io/badge/license-Apache--2.0-f0dfae?labelColor=000000)](LICENSE)

![A ledger of five asks with state and evidence for each: 60 percent in hand](docs/result.png)

## How it works

Long-running fleets drift. Orders get paraphrased, workers report "done" for things the person cannot see working, and peers cite the person's wishes without proof. This keeps one ledger of the person's exact words, one short state file, and one append-only facts file.

Also:

- [`docs/operating-model.md`](docs/operating-model.md): the full operating model. An orchestrator, one manager per product, one-hour workers. Done means the person's path; runs return PASS, FAIL or INFRA; a red main is reverted first; every blocking mechanism has an incident and a 30-day expiry; budgets are ceilings.
- [`usage-kit`](https://github.com/decentralizeallengineering/fleetwarden/tree/main/usage-kit) (in fleetwarden): an installable set of Claude Code hooks and tools for one person on a plan. It shows the 5h and 7d meters, logs resets and spend per project, and nudges the model when a meter runs high. It also guards against wildcard deletes, kills by process name and endless waits. Its `install.sh` merges into `~/.claude/settings.json` without removing anything; `uninstall.sh` takes it out again.

- `supra now`, `supra job`, `supra wake`: a generated state page (`NOW.md`) with open jobs and the last `VERDICT:` line of each result file, the changes since the last turn, and a wake log that ends a background waiter. See [`supra/now.py`](supra/now.py) and `supra/templates/BOOT.md`.
- [`hooks/boot_hook.py`](hooks/boot_hook.py): a SessionStart hook that starts a launcher-made session without any typed message; the session rebuilds itself from `BOOT.md`.
- Brief kit in `supra init`: `BRIEF.md`, `COMMON.md` (finish and flag; fix and polish as you go; result file with a VERDICT line), `LEDGER.md`, `ASKS.md` as empty templates.
- [`docs/method.md`](docs/method.md), [`docs/adaptive-loop.md`](docs/adaptive-loop.md), [`docs/review-to-red-tests.md`](docs/review-to-red-tests.md): the method pages and two how-tos.

## Install

    pip install git+https://github.com/decentralizeallengineering/supra-orchestrator          # or run `python -m supra` from a checkout

Python 3.9 or newer, no dependencies.

## Rules

1. Every order quotes the person verbatim. `supra order new` refuses empty words and stores them unchanged, in quotes.
2. An order is DONE only when the person's own path shows it (their install, their button, their document). `order state ... done` requires `--evidence`; anything weaker is reported as "UNVERIFIED on the person's path".
3. A peer who writes that the person said something must attach the quote. No quote, no authority.

## Configure

All files live in `$SUPRA_HOME` (default: the current directory). `$SUPRA_STATE_MAX` sets the STATE.md line limit (default 150). `$SUPRA_NOW` (`YYYY-MM-DD HH:MM`) fixes the clock for tests.

`supra init <dir>` copies the templates without overwriting: `PROXY-CLAUDE.md`, `GOVERNOR-CLAUDE.md` (rename each to `CLAUDE.md` in that session's directory), `INTENT.md`, `ORDERS.md`, `STATE.md`, `FACTS.md`, `BOOT.md`, `BRIEF.md`, `COMMON.md`, `LEDGER.md`, `ASKS.md`.

## Commands

- `supra order new "<exact words>" [--owner SESSION]` adds a row (id, date, verbatim words, owner, state) and prints its id.
- `supra order state <id> open|done|blocked [--evidence TEXT]`; evidence is required for done and blocked.
- `supra state add "<line>"` appends to STATE.md. The line must end with `RESULT: DONE|FAILED|BLOCKED - <evidence>`. Past the limit, the oldest entries move to STATE-ARCHIVE.md.
- `supra facts add "<text>"` appends a dated line to FACTS.md. There is no edit or delete command.
- `supra job add <id> <agent> <result-file> <what...>` and `supra job set <id> <state> [verdict...]` write `jobs.tsv`. `supra now` rewrites `NOW.md` (run it every minute from a timer or cron), logs changed facts to `now-changes.tsv`; `supra now --since <statefile>` prints only the changes since its last call. Executables in `$SUPRA_HOME/now.d/` add sections.
- `supra wake <source> <text...>` appends a line to `wake.log`.
- `supra audit [--hours N]` lists orders open longer than N hours (default 24) and DONE rows without evidence. Exit status 1 if it finds anything.

## Example

    export SUPRA_HOME=$PWD/fleet && supra init "$SUPRA_HOME"
    supra order new "Make the installer work on a clean machine." --owner worker-a
    supra state add "Installer builds RESULT: DONE - pytest 12 passed, commit 1a2b3c4"
    supra order state O1 done --evidence "clean-machine install ran, window shows 2.0"
    supra audit
    supra job add j1 worker-a results/j1.md build the installer
    supra now --stdout      # state page: open jobs, last VERDICT line, changes

## Tools for the same job

Each folder is a separate tool with its own README and tests.

| folder | what it does |
|---|---|
| [`diplomat`](diplomat) | One idle session per machine: alarms, load relief, keeps sessions alive and brings them back after a planned restart. |
| [`billet`](billet) | Hand a long session over to a fresh successor with a checked brief. |
| [`opsledger`](opsledger) | Split a big order into separate asks, with evidence for each and a percent complete. |
| [`oldest-asks`](oldest-asks) | Find what you asked your agents for that was never delivered, oldest first. |
| [`flagboard`](flagboard) | One table where any agent says "this is wasteful"; every flag gets an answer. |

## Tests

    python -m pytest tests

## License

Apache-2.0. See LICENSE and NOTICE.
