# Review findings to red tests

A review finding is a claim. A test that fails on the current code is proof; a test that passes after the fix is the stock the review leaves behind.

1. One branch per finding, one commit, one test file. Base: a detached checkout of the trunk, so every red run is against the same code.
2. The test drives the program from outside: its own entry points, the fake model, the same door a user or a tool call uses. No patching of the code under test, no private names. A test that pins the mechanism breaks when the mechanism improves; a test that pins behaviour does not.
3. Run it red in a box like the judge's (container, no network, tree read-only). Record per finding: branch, file, the exact red line (`5 failed (...)`, and which cases already pass), and the id it was queued under.
4. Not reproducible on trunk: write the green run into the result and drop the finding, with what the reviewer must say to show it.
5. A fix that would conflict with an existing test on trunk: stop and report; never reshape a trunk test to fit a finding.
6. Not testable without a real resource (a full disk, a 1 GiB folder, a 10-minute wait, a runtime the box lacks): list it as "not written" with the reason and what would make it testable (an injectable limit, a clock hook).
7. The result table: finding | branch | test file | red line on trunk | queue id. The last line is `VERDICT: DONE <n> queued`.
