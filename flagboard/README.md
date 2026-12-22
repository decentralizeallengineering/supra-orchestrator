# flagboard

One shared table where any agent or person says "this is wasteful". Agents notice waste all the time: a step done twice, a check that passes without the work, a prompt that packs fourteen files for a one-line change. They mention it in the middle of an answer and it is lost. flagboard gives it a place, and every flag gets an answer. Standard library only.

```
pip install "git+https://github.com/decentralizeallengineering/supra-orchestrator#subdirectory=flagboard"
```

## 30-second tour

```
$ flag "the check passes when the file exists, not when it runs" --fix "compare its output" --who builder
261222-4be1f0
$ flag list
261222-4be1f0  2026-12-22T22:41Z  builder  the check passes when the file exists, not when it runs  | fix: compare its output
$ flag close 261222-4be1f0 "the check now runs the file"
```

## Agents without a shell

Ask them to end their answer with lines like `FLAG: <what is wasteful> -> <what would be better>`, then collect:

```
$ flag harvest answers/*.txt
harvested 3, repeats skipped 2
```

An agent often repeats its complaint in the next round, in other words. A flag from the same source (`job-r1.txt` and `job-r2.txt` are one source) that shares a fifth of its words with an open one is skipped. Once the flag is closed, a repeat is news again.

`skills/flag-waste` is a Claude Code skill that teaches this. Copy it to `~/.claude/skills/`.

## Several machines

The board is an append-only, tab-separated file, `$FLAG_BOARD` (default `~/.local/share/flagboard/flags.tsv`). Put it in a git repository with this line in `.gitattributes`, and every machine can write to it:

```
flags.tsv merge=union
```

`flag merge FILE` adds the rows of another board that this one lacks, for example from a container.

License: Apache-2.0.
