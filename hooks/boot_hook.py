#!/usr/bin/env python3
"""boot_hook.py: SessionStart hook that starts the first turn of a session a launcher started, with no typed message.

Settings entry (async + asyncRewake; matcher "startup|resume"):
  {"type": "command", "command": "python3 /path/to/boot_hook.py", "async": true, "asyncRewake": true}

Launcher side (a keepalive script, a systemd unit):
  tok=$(python3 boot_hook.py arm fresh)        # writes the one-shot token file, prints the token
  SUPRA_BOOT_TOKEN=$tok claude ...             # same token in the environment of the session it starts

The hook fires only when the environment token equals the file token and the file is under 10 minutes old. It renames
the file (consumed, so a worker that inherits the variable never fires), prints the boot text on stderr and exits 2.
Claude Code: an asyncRewake hook that exits 2 wakes the model at once even when the session is idle; the text arrives as a
system reminder marked "[machine: boot]", not as words of the person. The text only points at the boot page; the page
(supra/templates/BOOT.md) holds the steps, so a fresh session rebuilds itself from files.

Environment: SUPRA_BOOT_PAGE (path the text names, default BOOT.md), SUPRA_BOOT_TOKEN_FILE (default
~/.claude/state/supra-boot-token), SUPRA_BOOT_LOG (fire log, default ~/.claude/hook-fires.log).
Modes: fresh (new session), continue (session restarted with --continue), drill (reply BOOTED, nothing else).
"""
import json
import os
import secrets
import sys
import time

TOKF = os.environ.get("SUPRA_BOOT_TOKEN_FILE", os.path.expanduser("~/.claude/state/supra-boot-token"))
LOGF = os.environ.get("SUPRA_BOOT_LOG", os.path.expanduser("~/.claude/hook-fires.log"))
PAGE = os.environ.get("SUPRA_BOOT_PAGE", "BOOT.md")
MAX_AGE = 600
TEXT = {
    "fresh": "[machine: boot] This session was started fresh by the launcher, not by the person. Read %s and do what it says.",
    "continue": "[machine: boot] This session was restarted with --continue by the launcher, not by the person. Read NOW.md, the tail of STATE.md, re-arm the wake.log waiter (%s step 3), then continue the open work.",
    "drill": "[machine: boot drill] Reply with the single word BOOTED and do nothing else.",
}


def log(msg):
    try:
        with open(LOGF, "a") as fh:
            fh.write("%s boot_hook %s\n" % (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), msg))
    except OSError:
        pass


def arm(mode):
    tok = secrets.token_hex(8)
    os.makedirs(os.path.dirname(TOKF), exist_ok=True)
    with open(TOKF, "w") as fh:
        fh.write("%s %s\n" % (tok, mode))
    print(tok)
    return 0


def main():
    try:
        src = json.load(sys.stdin).get("source")
    except (ValueError, OSError):
        src = None
    tok = os.environ.get("SUPRA_BOOT_TOKEN", "")
    if not tok:
        return 0
    try:
        st = os.stat(TOKF)
        want, mode = (open(TOKF).read().split() + ["fresh"])[:2]
    except (OSError, ValueError):
        log("skip: no token file (%s)" % src)
        return 0
    if want != tok or time.time() - st.st_mtime > MAX_AGE:
        log("skip: token mismatch or stale (%s)" % src)
        return 0
    os.replace(TOKF, TOKF + ".used")
    text = TEXT.get(mode, TEXT["fresh"])
    sys.stderr.write((text % PAGE if "%s" in text else text) + "\n")
    log("fire: %s %s" % (mode, src))
    return 2


if __name__ == "__main__":
    if sys.argv[1:2] == ["arm"]:
        sys.exit(arm(sys.argv[2] if len(sys.argv) > 2 else "fresh"))
    try:
        rc = main()
    except Exception:
        rc = 0       # a hook must never break session start
    sys.exit(rc)
