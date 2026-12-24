# Changelog

## 0.4.0
- A file lock: 40 sessions that write at the same moment keep 40 rows. Before, most were lost.
- One place for asks: `supra order split|ask|score|intake` replaces `opsledger`. The `opsledger` command still works and says what replaced it; it goes in the next release.
- `ASKS.md` is no longer a template: `ORDERS.md` holds the asks. `supra init` never touches a file you already have.
- `supra audit` in a folder without `ORDERS.md` is an error with exit status 3. Before, it said "audit clean". `supra now` does the same in a folder without `ORDERS.md`, `jobs.tsv` and `now.d`; before, it wrote an empty page. A clean audit names the ledger and counts its orders.
- `supra order state <id> done` is refused while a split order has asks that are not DONE.

## 0.3.0
- diplomat, billet, opsledger, oldest-asks and flagboard now live here, each in its own folder, with their history.
- The usage kit moved to fleetwarden, next to the hooks it installs.

## 0.2.0
- `supra now`, `supra job`, `supra wake`: generated state page, job rows with the last VERDICT line of each result file, change log, per-turn `--since` hook, wake log.
- `hooks/boot_hook.py` and `BOOT.md`: a launcher-started session rebuilds itself from files; one wake-file waiter.
- `supra init` also writes `BRIEF.md`, `COMMON.md`, `LEDGER.md`, `ASKS.md`.
- docs: method, adaptive task loop, review findings to red tests.

## 0.1.0
- Orders, state and facts ledgers, `supra audit`, operating model, usage kit.
