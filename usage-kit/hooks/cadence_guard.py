#!/usr/bin/env python3
"""cadence_guard (the cadence floor): PreToolUse hook for ScheduleWakeup and CronCreate.

Every self-wakeup is a full turn that re-reads the whole context, so frequent ticks burn usage
while nothing happens. This hook:
  ScheduleWakeup  raises delaySeconds to the floor (default 900 s) when it is lower.
  CronCreate      denies a schedule whose minute field fires more often than the floor.
Floor: $USAGE_KIT_CADENCE_FLOOR seconds (default 900, minimum 60).
Incident class: a one-minute "pulse" cron ran 1440 turns a day and did nothing useful.
Fail open. Off switch: USAGE_KIT_OFF=1. Each change or denial appends one line to
~/.claude/usage-kit/fires.log.
"""
import json, os, re, sys, time


def floor():
    try:
        return max(60, int(os.environ.get("USAGE_KIT_CADENCE_FLOOR", "900")))
    except ValueError:
        return 900


def log_fire(what):
    try:
        with open(os.path.expanduser("~/.claude/usage-kit/fires.log"), "a") as f:
            f.write("%s cadence_guard %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), what[:200]))
    except Exception:
        pass


def cron_gap_ok(minute, secs):
    """True when the minute field ("7", "*/20", "7,37") never fires sooner than secs apart."""
    if re.fullmatch(r"\d{1,2}", minute):
        return True                      # once an hour
    m = re.fullmatch(r"\*/(\d+)", minute)
    if m:
        mins = list(range(0, 60, int(m.group(1)) or 60))
    else:
        parts = minute.split(",")
        if not all(x.isdigit() for x in parts):
            return False                 # "*", ranges: too frequent or unknown
        mins = sorted(int(x) for x in parts)
    gaps = [b - a for a, b in zip(mins, mins[1:])] + [mins[0] + 60 - mins[-1]]
    return min(gaps) * 60 >= secs


def main():
    if os.environ.get("USAGE_KIT_OFF"):
        return 0
    d = json.load(sys.stdin)
    name, ti = d.get("tool_name"), d.get("tool_input") or {}
    secs = floor()
    if name == "ScheduleWakeup":
        if ti.get("stop"):
            return 0
        if int(ti.get("delaySeconds") or 0) < secs:
            log_fire("wakeup %s s raised to %d s" % (ti.get("delaySeconds"), secs))
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                "permissionDecisionReason": "cadence_guard: delay raised to %d s" % secs,
                "updatedInput": {**ti, "delaySeconds": secs}}}))
        return 0
    if name == "CronCreate":
        spec = ti.get("cron") or ti.get("schedule") or "0 * * * *"
        if not cron_gap_ok(spec.split()[0], secs):
            log_fire("cron denied: %s" % spec)
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                "permissionDecisionReason": "cadence_guard: cron '%s' fires more often than every %d s; "
                "use a longer interval or wait on the event itself." % (spec, secs)}}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
