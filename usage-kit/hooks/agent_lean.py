#!/usr/bin/env python3
"""agent_lean: PreToolUse hook for Agent/Task. Cheaper subagents by default.

A subagent started with no type, or with general-purpose, gets the full tool set and a large
system prompt. This hook rewrites such a call to one of two small agent types shipped with the kit:
  lean-build   when the prompt asks for a change (edit, fix, write, add, commit ...)
  lean-search  otherwise (read-only search and reading)
It leaves the call alone when the prompt needs the web, MCP tools, skills or a browser.
Read-only analysis (audit, investigate, root cause, review) gets model "sonnet" instead of the
lean agents' default "haiku", because small models miss things in analysis work.
This is automation, not a guard: it never denies. Fail open. Off switch: USAGE_KIT_OFF=1.
"""
import json, os, re, sys

HEAVY = {None, "", "general-purpose"}
NEEDS_FULL = re.compile(r"https?://|\bweb\b(?!/)|\bWebFetch\b|\bWebSearch\b|\bmcp__|\bMCP\b|\bskill\b|\bbrowser\b|\bonline\b|\binternet\b", re.I)
ANALYSIS = re.compile(r"\b(?:audit|analy[sz]e|analysis|investigat\w*|root cause|trace|diagnos\w*|review|why)\b", re.I)
BUILDS = re.compile(r"\b(?:edit|write|fix|implement|build|create|add|change|refactor|commit|patch|install|update|rename|delete|remove|apply)\b", re.I)


def lean_type(ti):
    if ti.get("subagent_type") not in HEAVY:
        return None
    p = (ti.get("prompt") or "") + " " + (ti.get("description") or "")
    if NEEDS_FULL.search(p):
        return None
    return "lean-build" if BUILDS.search(p) else "lean-search"


def main():
    if os.environ.get("USAGE_KIT_OFF"):
        return 0
    d = json.load(sys.stdin)
    if d.get("tool_name") not in ("Agent", "Task"):
        return 0
    ti = d.get("tool_input") or {}
    new = lean_type(ti)
    if not new:
        return 0
    text = (ti.get("prompt") or "") + " " + (ti.get("description") or "")
    extra = {"model": "sonnet"} if new == "lean-search" and not ti.get("model") and ANALYSIS.search(text) else {}
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
        "permissionDecisionReason": "agent_lean: %s -> %s" % (ti.get("subagent_type") or "default", new),
        "updatedInput": {**ti, "subagent_type": new, **extra}}}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
