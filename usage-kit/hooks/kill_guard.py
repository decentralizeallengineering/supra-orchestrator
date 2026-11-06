#!/usr/bin/env python3
"""PreToolUse hook: deny process kills by name or pattern, which can hit other sessions' processes.
Denies: pkill, killall, pgrep piped to kill or xargs kill, kill $(...) or `...` substitution.
Allows: kill with literal PIDs or plain $VAR PIDs (a PID the caller started and recorded).
Words inside quotes after a non-shell command (grep pkill, echo killall) are not commands.
Any internal error -> exit 0 silently (fail open: a broken kill guard must not stop work).
Incident class: an agent stopped processes by name and hit another session's process.
Each denial appends one line to ~/.claude/usage-kit/fires.log."""
import json, re, sys


def log_fire(name, what):
    """Append one line per denial to ~/.claude/usage-kit/fires.log; never raises."""
    try:
        import os, time
        with open(os.path.expanduser("~/.claude/usage-kit/fires.log"), "a") as f:
            f.write("%s %s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), name, str(what)[:200].replace("\n", " ")))
    except Exception:
        pass

REASON = ("kill_guard: kill only a PID you started and recorded (kill 12345 or kill \"$PID\"). "
          "pkill, killall, pgrep|kill, xargs kill and kill $(...) match by name and can stop other sessions' processes.")

# a command word starts the line or follows ; & | ( ` $( or an opening quote (ssh 'cmd', sh -c "cmd")
START = r"(?:^|[;&|(`\n]|\$\(|['\"])\s*(?:sudo\s+|nohup\s+|setsid\s+|rtk\s+(?:proxy\s+)?|timeout\s+(?:-\S+\s+)*\S+\s+)*"
BY_NAME = re.compile(START + r"(?:pkill|killall)\b")
XARGS = re.compile(r"\bxargs\s+(?:-\S+\s+)*kill\b")
SUBST = re.compile(START + r"kill\b[^;&|\n]*(?:\$\(|`)")
QUOTED_ARG = re.compile(r"\b(?:grep|rg|echo|printf|sed|awk|cat|git)\b[^;&|\n]*")


def denied(cmd):
    scan = QUOTED_ARG.sub(" ", cmd)   # text handed to grep/echo/git is data, not a command
    return bool(BY_NAME.search(scan) or XARGS.search(scan) or SUBST.search(scan))


def main():
    try:
        d = json.load(sys.stdin)
        if d.get("tool_name") not in ("Bash", "bash"):
            return 0
        cmd = (d.get("tool_input") or {}).get("command", "")
        if denied(cmd):
            log_fire("kill_guard", cmd)
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                  "permissionDecision": "deny", "permissionDecisionReason": REASON}}))
    except Exception:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
