# <id>: <outcome in one line>   (a whole brief stays under 15 lines)
ctx: <context cap, e.g. 250K>   Agent: <cheap-worker | strong-worker | implementer | verifier>
Read first: COMMON.md (rules every worker follows), then <area page>.
| Item | Value |
|---|---|
| Why | <one sentence: what this unblocks; the person's words with their date, if any> |
| Done when | <the check that proves it: command and expected output> |
| Scope | <files or areas you may change; everything else read-only> |
| Branch / base | <branch name> from <sha> |
| Limits | <budget: tokens, money, minutes; machines; heat> |
| Result file | <path>, one table per item, LAST line `VERDICT: DONE` or `VERDICT: PARTIAL <what is missing>` |
Start: a background subagent or one workflow for the whole outcome, inside the orchestrator's session. Row: `supra job add <id> <agent> <result file> <what>`.
