"""flag: one shared table where any agent or person says "this is wasteful". Raising a flag never stops the task.

  flag "what is wasteful" [--fix "what would be better"] [--who NAME] [--urgent] [--tag TAG]
  flag list [--all] [--urgent] [--tag TAG]     open flags, newest first (--all: closed ones too)
  flag close ID "what was done, or why not"    every flag gets an answer
  flag harvest FILE... [--who NAME]            collect the lines that start with FLAG: or FLAG URGENT: from agents' answers
  flag merge [FILE|-]                          add the rows of another board that this one lacks

The board is an append-only, tab-separated file: $FLAG_BOARD, default ~/.local/share/flagboard/flags.tsv. Keep it in a git
repository with `flags.tsv merge=union` in .gitattributes and several machines can write to it.
"""
import argparse
import datetime
import os
import re
import secrets
import socket
import sys

COLS = ["id", "time", "host", "who", "level", "state", "text", "fix"]
LINE = re.compile(r"^[\s>*-]*FLAG( URGENT)?:\s*(.{8,})$", re.I)


def board():
    return os.environ.get("FLAG_BOARD") or os.path.expanduser("~/.local/share/flagboard/flags.tsv")


def parse(lines):
    for line in lines:
        p = line.rstrip("\n").split("\t")
        if len(p) >= 7 and p[0] != "id":
            yield dict(zip(COLS, p + [""]))


def rows():
    try:
        with open(board(), encoding="utf-8", errors="replace") as f:
            return list(parse(f))
    except FileNotFoundError:
        return []


def append(r):
    path = board()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    line = "\t".join(" ".join(str(r.get(c, "")).split())[:1200] for c in COLS) + "\n"
    with open(path, "a", encoding="utf-8") as f:
        f.write(line if f.tell() else "\t".join(COLS) + "\n" + line)


def add(text, fix="", who="", urgent=False, state="open", fid=None):
    t = datetime.datetime.now(datetime.timezone.utc)
    fid = fid or t.strftime("%y%m%d-") + secrets.token_hex(3)
    append({"id": fid, "time": t.strftime("%Y-%m-%dT%H:%MZ"), "host": socket.gethostname(), "who": who or os.environ.get("FLAG_WHO", "unnamed"),
            "level": "URGENT" if urgent else "-", "state": state, "text": text, "fix": fix})
    return fid


def open_flags():
    all_rows = rows()
    closed = {r["id"] for r in all_rows if r["state"] == "closed"}
    return [r for r in all_rows if r["state"] == "open" and r["id"] not in closed]


def words(text):
    return set(re.findall(r"[a-z_][a-z0-9_.]{3,}", text.lower()))


def harvest(files, who):
    """One agent often repeats a flag in its next answer, in other words: a flag from the same source that shares a fifth of its
    words with an open one adds nothing. Files NAME-r1.txt, NAME-r2.txt are one source."""
    def source(path):
        return re.sub(r"-r\d+$", "", os.path.splitext(os.path.basename(path))[0])
    seen, new, repeat = {}, 0, 0
    for r in open_flags():
        if r["fix"].startswith("from "):
            seen.setdefault(source(r["fix"][5:]), []).append(words(r["text"]))
    for path in files:
        with open(path, encoding="utf-8", errors="replace") as f:
            found = [m for m in map(LINE.match, f.read().splitlines()) if m]
        for m in found:
            w, known = words(m[2]), seen.setdefault(source(path), [])
            if any(len(w & k) >= 0.2 * len(w | k) for k in known if w | k):
                repeat += 1
                continue
            known.append(w)
            add(m[2], "from " + os.path.basename(path), who or source(path), bool(m[1]))
            new += 1
    return new, repeat


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    commands = ("add", "list", "close", "harvest", "merge")
    if a and a[0] not in commands and a[0] not in ("-h", "--help"):
        a = ["add", *a]
    ap = argparse.ArgumentParser(prog="flag", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = {c: sp.add_parser(c) for c in commands}
    p["add"].add_argument("text")
    p["add"].add_argument("--fix", default="")
    for c in ("add", "close", "harvest"):
        p[c].add_argument("--who", default="")
    for c in ("add", "list"):
        p[c].add_argument("--urgent", action="store_true")
        p[c].add_argument("--tag", default="")
    p["list"].add_argument("--all", action="store_true")
    p["close"].add_argument("id")
    p["close"].add_argument("answer")
    p["harvest"].add_argument("files", nargs="+")
    p["merge"].add_argument("file", nargs="?", default="-")
    o = ap.parse_args(a)
    if o.cmd == "add":
        print(add(("[%s] " % o.tag if o.tag else "") + o.text, o.fix, o.who, o.urgent))
    elif o.cmd == "list":
        still = {r["id"] for r in open_flags()}
        answers = {r["id"]: r["text"] for r in rows() if r["state"] == "closed"}
        for r in reversed(rows()):
            if r["state"] != "open" or not (o.all or r["id"] in still) or (o.urgent and r["level"] != "URGENT"):
                continue
            if o.tag and not r["text"].startswith("[%s] " % o.tag):
                continue
            print("  ".join(x for x in (r["id"], r["time"], r["who"], "URGENT" if r["level"] == "URGENT" else "", r["text"],
                                        "| fix: " + r["fix"] if r["fix"] else "", "| closed: " + answers[r["id"]] if r["id"] in answers else "") if x))
    elif o.cmd == "close":
        if o.id not in {r["id"] for r in open_flags()}:
            print("flag: no open flag " + o.id, file=sys.stderr)
            return 1
        add(o.answer, who=o.who, state="closed", fid=o.id)
    elif o.cmd == "harvest":
        print("harvested %d, repeats skipped %d" % harvest(o.files, o.who))
    else:
        have, n = {(r["id"], r["state"]) for r in rows()}, 0
        src = sys.stdin if o.file == "-" else open(o.file, encoding="utf-8", errors="replace")
        for r in parse(src):
            if (r["id"], r["state"]) not in have:
                have.add((r["id"], r["state"]))
                append(r)
                n += 1
        print("merged %d" % n)
    return 0
