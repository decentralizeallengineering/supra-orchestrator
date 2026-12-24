"""State page for an orchestrator: one file of ground truth, rewritten by a script, zero model tokens.

Files in $SUPRA_HOME:
  jobs.tsv         append-only job rows (the last row per id wins); written by `supra job`
  now.d/<name>     optional executables; each prints lines that become a section "<name>" (a dead one is reported, not fatal)
  NOW.md           the page (written atomically; hand edits are overwritten)
  now-changes.tsv  one row per changed fact: time, key, old, new
  .now-state.json  the facts of the last run, to find the changes
  wake.log         one line per wake event; a waiter ends when a line is added

The page shows: changes in the last 3 hours, open jobs with the last VERDICT line of each result file, the newest ended jobs,
and every now.d section. A model reads the page instead of polling workers.
"""
import json
import os
import re
import subprocess
import tempfile
import time
from datetime import timedelta

from .cli import DATE_FMT, home, locked, no_ledger, now

JOB_COLS = ["id", "what", "agent", "state", "started", "updated", "result_file", "verdict"]
OPEN = ("running", "blocked")
ENDED_SHOWN = 12
CHANGES_SHOWN = 15


def cell(text, n=90):
    text = re.sub(r"\s+", " ", str(text or "")).replace("|", "/").strip()
    return text if len(text) <= n else text[:n - 3] + "..."


def stamp():
    return now().strftime(DATE_FMT)


# ---------- jobs ----------

def read_jobs(path):
    last = {}
    if not path.exists():
        return []
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not ln.strip() or ln.startswith(("id\t", "#")):
            continue
        f = ln.split("\t")
        row = dict(zip(JOB_COLS, f + [""] * (len(JOB_COLS) - len(f))))
        last[row["id"]] = row
    return list(last.values())


def verdict_of(path, base):
    """Last line that starts with VERDICT in a result file (reads the last 64 KB). 'no file' when it is missing."""
    if not path:
        return ""
    p = base / path
    try:
        size = p.stat().st_size
        with open(p, "rb") as fh:
            fh.seek(max(0, size - 65536))
            tail = fh.read().decode("utf-8", "replace")
    except OSError:
        return "no file"
    v = ""
    for ln in tail.splitlines():
        s = ln.strip().strip("`*> -")
        if s.upper().startswith("VERDICT"):
            v = s
    return v


@locked
def job_add(args):
    jobs = home() / "jobs.tsv"
    if any(r["id"] == args.id for r in read_jobs(jobs)):
        print("supra: job %s exists; use `supra job set`" % args.id)
        return 1
    t = stamp()
    row = [args.id, " ".join(args.what), args.agent, "running", t, t, args.result_file, ""]
    append_row(jobs, row)
    print("added", args.id)
    return 0


@locked
def job_set(args):
    jobs = home() / "jobs.tsv"
    cur = next((r for r in read_jobs(jobs) if r["id"] == args.id), None)
    if cur is None:
        print("supra: no job %s" % args.id)
        return 1
    cur["state"], cur["updated"] = args.state, stamp()
    if args.verdict:
        cur["verdict"] = " ".join(args.verdict)
    append_row(jobs, [cur[c] for c in JOB_COLS])
    print("set", args.id, args.state)
    return 0


def append_row(path, row):
    clean = [re.sub(r"[\t\r\n]+", " ", str(x)) for x in row]
    new = not path.exists() or path.stat().st_size == 0
    with open(path, "a", encoding="utf-8") as fh:
        if new:
            fh.write("\t".join(JOB_COLS) + "\n")
        fh.write("\t".join(clean) + "\n")


# ---------- sections from now.d ----------

def extra_sections(base):
    d = base / "now.d"
    out, errors = [], []
    if not d.is_dir():
        return out, errors
    for p in sorted(d.iterdir()):
        if not (p.is_file() and os.access(p, os.X_OK)):
            continue
        try:
            r = subprocess.run([str(p)], capture_output=True, text=True, timeout=20, cwd=str(base))
            lines = [x for x in r.stdout.splitlines() if x.strip()][:20]
        except Exception as e:
            errors.append("%s: %s" % (p.name, type(e).__name__))
            continue
        out.append((p.name, lines))
    return out, errors


# ---------- page and changes ----------

def build(base):
    jobs = read_jobs(base / "jobs.tsv")
    vt = {j["id"]: verdict_of(j["result_file"], base) for j in jobs}
    sections, errors = extra_sections(base)
    facts = {"job." + j["id"]: "%s | %s" % (j["state"], cell(vt[j["id"]], 80)) for j in jobs}
    for name, lines in sections:
        for i, ln in enumerate(lines):
            facts["%s.%d" % (name, i)] = cell(ln, 120)
    openj = [j for j in jobs if j["state"] in OPEN]
    ended = sorted((j for j in jobs if j["state"] not in OPEN), key=lambda j: j["updated"], reverse=True)

    out = ["## Jobs open: %d (verdict = last VERDICT line of the result file now)" % len(openj),
           "| id | state | agent | what | verdict in file |", "|---|---|---|---|---|"]
    for j in sorted(openj, key=lambda j: (j["state"] != "blocked", j["started"])):
        v = vt[j["id"]]
        flag = " (file says ended)" if j["state"] == "running" and re.match(r"VERDICT:?\s*(DONE|PARTIAL|FAIL|BLOCKED|PASS)", v, re.I) else ""
        out.append("| %s | %s%s | %s | %s | %s |" % (cell(j["id"], 24), j["state"], flag, cell(j["agent"], 14), cell(j["what"], 50), cell(v, 70) or "-"))
    out += ["", "## Jobs ended, newest %d" % ENDED_SHOWN]
    for j in ended[:ENDED_SHOWN]:
        out.append("- %s %s %s: %s" % (j["updated"][5:], cell(j["id"], 24), j["state"], cell(vt[j["id"]] or j["verdict"], 90)))
    for name, lines in sections:
        out += ["", "## " + name] + ["- " + cell(x, 200) for x in lines]
    return out, facts, errors


def diff_and_log(base, facts):
    statef, logf = base / ".now-state.json", base / "now-changes.tsv"
    try:
        old = json.loads(statef.read_text())
    except (OSError, ValueError):
        old = None
    rows = []
    if old is not None:
        for k in sorted(set(old) | set(facts)):
            a, b = old.get(k, ""), facts.get(k, "")
            if a != b:
                rows.append("%s\t%s\t%s\t%s\n" % (stamp(), k, cell(a, 120), cell(b, 120)))
    if rows:
        with open(logf, "a", encoding="utf-8") as fh:
            fh.writelines(rows)
    tmp = statef.with_name(statef.name + ".tmp")
    tmp.write_text(json.dumps(facts, sort_keys=True))
    os.replace(tmp, statef)


def change_rows(base):
    try:
        return (base / "now-changes.tsv").read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def fmt_change(row):
    f = row.split("\t")
    if len(f) < 4:
        return "- " + cell(row, 160)
    return "- %s %s: %s -> %s" % (f[0][5:], f[1], f[2] or "(none)", f[3] or "(gone)")


def cmd_now(args):
    base = home()
    if not any((base / n).exists() for n in ("ORDERS.md", "jobs.tsv", "now.d")):  # a page of nothing would look like "all quiet"
        return no_ledger()
    if args.since:
        return since(base, args.since)
    body, facts, errors = build(base)
    diff_and_log(base, facts)
    cutoff = (now() - timedelta(hours=3)).strftime(DATE_FMT)
    recent = [r for r in change_rows(base)[-400:] if r.split("\t")[0] >= cutoff]
    page = ["# NOW (generated %s by `supra now`; ground truth only; hand edits are overwritten)" % stamp()]
    if errors:
        page.append("Source errors: " + "; ".join(errors))
    page += ["", "## Changed in the last 3 h (newest first, %d; full log now-changes.tsv)" % len(recent)]
    page += [fmt_change(r) for r in reversed(recent[-CHANGES_SHOWN:])]
    page += [""] + body
    text = "\n".join(page) + "\n"
    if args.stdout:
        print(text, end="")
        return 0
    fd, tmp = tempfile.mkstemp(dir=str(base), prefix=".NOW.", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.chmod(tmp, 0o644)
    os.replace(tmp, base / "NOW.md")
    print("wrote %s (%d lines)" % (base / "NOW.md", text.count("\n")))
    return 0


def since(base, statef):
    """Per-turn hook body: print the change rows added since this hook last printed (at most 12), then remember the count."""
    statef = os.path.expanduser(statef)
    rows = change_rows(base)
    try:
        seen = json.load(open(statef)).get("n", 0)
    except (OSError, ValueError):
        seen = max(0, len(rows) - 5)
    if seen > len(rows):
        seen = 0
    new = rows[seen:]
    if new:
        print("[NOW changes since your last turn: %d; page NOW.md]" % len(new))
        for r in new[-12:]:
            print(fmt_change(r))
        if len(new) > 12:
            print("- (%d older rows in now-changes.tsv)" % (len(new) - 12))
    os.makedirs(os.path.dirname(os.path.abspath(statef)), exist_ok=True)
    tmp = statef + ".tmp"
    json.dump({"n": len(rows), "t": time.time()}, open(tmp, "w"))
    os.replace(tmp, statef)
    return 0


def cmd_wake(args):
    """Append one line to wake.log (one O_APPEND write). The log is the only wake channel: nothing types into a pane."""
    line = "%s %s %s\n" % (now().strftime("%H:%M"), args.source, re.sub(r"\s+", " ", " ".join(args.text))[:400])
    with open(home() / "wake.log", "a", encoding="utf-8") as fh:
        fh.write(line)
    print(line, end="")
    return 0
