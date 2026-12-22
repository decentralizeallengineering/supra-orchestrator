# Operating model for a fleet of coding agents

This is a way to run many Claude Code sessions on real products for weeks, with the person who owns the work away most of that time. It came out of a fleet that grew rules, guards and coordinating sessions faster than it shipped working software. Most of what follows is about stopping that pattern.

The short version: the person's own path is the only proof of done. Removing a rule takes the same authority as adding one. Every blocking mechanism has an expiry. Routine work is a script, not a session turn. Work happens in small, short contexts.

## 1. Goals and done

- **Progress has two forms only.** A goal that failed on the person's path now passes. Or something that protected no current requirement was removed: a test, script, branch, rule, hook, timer, agent or workload.
- **Not progress:** tests for code you did not change, adapting old tests to new schemas, tooling to manage tests, monitoring, rerunning suites with no code change, waiting, polling, and reports beyond the agreed format.
- **Done means the person's path.** Fix the path once and write it down. For a desktop product it might be: download the release zip from the public page, unpack it into a fresh profile, launch, read the version in the window, do one real action. A test suite that passes is not done.
- **A path check checks the result.** An action passes only if it checks what the person would see: the content of the output against what the goal asks. "Started", "responded" and "accepted a file" are not passes. Write the check from the goal text. Have someone who did not work on the recent changes write it. Change a check only in its own commit, citing the goal.
- **Label partial proof.** A pass against a stand-in service reads "DONE on stand-in, real service UNVERIFIED" until the real connection is confirmed. Give each product a one-command connection check that prints OK or the exact error.
- **Goals come from the person's words.** Each product has a GOALS file of user-visible behaviors. Each goal cites the person's words it came from. Scripts write status lines into it; they never write goal text. A status not produced on the person's path reads UNVERIFIED.

## 2. Shape: orchestrator, managers, workers

- **Orchestrator (one session).** Owns the goals, the hardware leases, the session list, the landing queue and the report to the person. It never writes code or tests and never debugs. It should stay under about a quarter of total spend. Routine turns belong in scripts or subagents, not in its context.
- **One manager per product, fresh each cycle.** A cycle is at most an hour. The manager starts by running the path check on main: that result, not the test suites, is the product's status. It picks the highest failing goal and sends out workers. It owns every reversible decision for its product, including sending branches to landing. It ends with one status line per goal and stops.
- **Workers.** Subagents, one task each, under an hour, then they end. Each gets the goal line with its source, the files, a test that reproduces the problem, and a model chosen by a ladder: the cheapest tier that can do the job, one step up only after a recorded failure. Many run in parallel when their files do not overlap. One writer per worktree, recorded in a `.owner` file; the worktree is deleted when the task ends.
- **No standing coordinator sessions.** Auditors, landers, translators and per-builder sessions turned into a coordination tax. Their knowledge goes into a RUNBOOK; their routine work becomes scripts.

## 3. Landing and red main

- **Landing is a script with a queue.** `land <branch>`: rebase on main, merge check, privacy and commit checks, protected tests, the suites of the products touched (all products if shared code changed), a dry-run build of the touched products. Pass: fast-forward main. Fail: the branch goes back to its manager. No agent waits on landing. It submits and ends, and the result lands in a file.
- **Test the built artifact before the fast-forward,** so main stays green by construction. Landing refuses a branch that ran no suite.
- **Revert first, debug second.** Any red on main (path, artifact tests, suites, shared guards) reverts the landing that caused it, within minutes. The fix happens on a branch.
- **Nothing waits.** A shared-code claim covers only the landing step itself, not editing. Prevent duplicate fixes at dispatch instead: one open task per failure class. A branch that meets a held claim requeues, and its manager moves to its next goal.

## 4. PASS, FAIL, INFRA

Every path run returns one of three results.

- **PASS:** the product did the thing and the result is correct.
- **FAIL:** the product got a fair test and did not do the thing.
- **INFRA:** the product never got a fair test: no IP, tunnel down, test machine error, stand-in down.

Run a preflight before starting the product (the test machine has an address, the stand-in answers its health check). INFRA never starts a manager, never triggers a revert and never counts toward a release. It retries at once on another test machine. Report the INFRA rate per test machine; a high rate is a problem with the test machine, not the product.

## 5. Tests

- A small protected set (privacy masking, data leaks, the core of the product) is never edited, weakened or deleted.
- Every other test stays until it fails at landing. When it fails: if it checks a behavior in GOALS, the code is wrong, so fix the code. If not, delete the test in its own commit and say why. Never reshape a test to pass.
- A commit that changes product code may not remove or weaken asserts in the same commit.
- New tests only to reproduce a regression just fixed or to guard a goal; the first line names the goal.
- Known load-sensitive tests (browser reloads, first-use flows) never run beside another gate. A red that passes on one solo rerun is logged as flaky, not fixed.
- Slow tests that have not failed in 30 days move to a nightly run.
- **Third-try rule.** After two failed fixes on one symptom, run the path check before writing more code. After five, mark the goal blocked with what is needed and move on.

## 6. Mechanisms versus automation

- **Automation does work:** a release train, a dispatcher, a report generator. It is welcome. Delete it if it did nothing useful in 30 days.
- **A mechanism blocks work:** a guard, hook, check or lock. Every mechanism states the incident behind it and a removal condition. It logs each time it fires. It expires after 30 days unless its log shows it prevented a real failure. A mechanism without these is void.
- **Fix repeats by removing first.** When a failure repeats, first remove or simplify what fails. A new mechanism is the last resort and carries the expiry.
- **Weekly balance.** If a week adds more blocking mechanisms than it removes, disable the newest ones that never fired until it no longer does.
- **Keep a short list mechanical.** A few things are not up for expiry: guards against destructive deletes, process kills by name and endless waits; hardware temperature limits; secrets never read; no force push; protected tests. Make the delete guard fail closed when sessions run without approval prompts.
- **Fix the tool, not the agent.** When agents keep doing something by hand that a guard forbids, the tool usually lacks a verb they need. Add the verb instead of another guard.

## 7. Hardware and time limits

- Nothing holds a GPU, VM, lease, lock wait or job longer than one hour. Put that maximum in the tools themselves.
- No lease renews automatically. A new lease requires that the last one produced a landed change or a saved checkpoint. Log every lease.
- Test machines start from a snapshot for each run and shut down after. None idle.
- Never wait on a lock longer than a few minutes: report it and move on.

## 8. Budgets and usage

- Budgets are ceilings, never targets. Unspent budget is good. Under the ceiling with no unmet goal means idle.
- Set per-session budgets from the last 7 days. Going over budget with no change in the path result ends the session.
- Cut cost by loading less and moving turns into small contexts, not by shrinking context windows or compacting early.
- Cheap defaults: small agent types for subagents, compact command output, slow self-wakeups (at least 15 minutes), routine work in scripts. [`usage-kit`](https://github.com/decentralizeallengineering/fleetwarden/tree/main/usage-kit) in fleetwarden has hooks for each of these.

## 9. Uncertainty and escalation

- Missing context is not a reason to stop. Write the assumption in one line, act, continue.
- Reversible decisions are never escalated. Tag everything before a big change and keep an off-machine bundle, so code, test and branch changes stay reversible.
- Escalate only when an action is irreversible and your assumption decides the outcome. State the decision and your recommendation. While the person is away, the default for an irreversible decision, or anything that spends money, is not to do it: mark the item blocked with what is needed and move on. Reversible decisions take their default after 3 days.
- Whoever answers an escalation answers in one line and does not take over the work.

## 10. Knowledge

- **RUNBOOK:** procedures only. It says where secrets live, never the secrets.
- **GOALS per product:** user-visible behaviors with sources and status lines.
- **One slim global instruction file** plus one role line per project. Old rules are a quarry, not a library: read them once to pull out the person's words and the procedures. Never load them automatically again.
- **Succession drill.** A fresh session with only those files must be able to push a dry run, read usage, take and release a lease, and run the path check for one product. Fix the RUNBOOK until it can.

## 11. Relapse check

Each orchestrator cycle, look for these signals:

- the orchestrator is over its share of spend;
- a product cycle has no change in its path result or goals;
- more test lines than product lines changed;
- a symptom is past two attempts without a path run;
- a rule or hook has no expiry;
- an agent is waiting on a lock, or a lease is past one hour;
- the rule or hook count is growing.

Respond in this order, without asking: revert the product to its last good main; remove rules and hooks added since then that lack an expiry; end stray agents; scope the work smaller; start a fresh manager.

## 12. Reporting

A report under 100 words in chat, with detail in one file that is overwritten each cycle. Per product: path result (split into real, stand-in and unverified passes), goals met and blocked, median hours from landing to release, INFRA rate per test machine, what landed and shipped, spend by session with the orchestrator's share, relapse signals and what was done about them.
