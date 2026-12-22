#!/bin/bash
# planned-restart.sh            restart this machine; the sessions in list.tsv come back by themselves (sessions-resume.service)
# planned-restart.sh SECONDS    full power-off instead, with the clock set to switch the machine on again after SECONDS
# Start it outside tmux (systemd-run --user, or ssh): it stops the tmux server.
# Config: RESUME_DIR (default ~/.local/state/diplomat/resume), RESUME_PARK (a scratch folder under /tmp to keep over the restart).
# Without a list.tsv no session is touched. RESTART_RUN replaces `sudo -n` (tests: echo).
set -u
D=${RESUME_DIR:-${XDG_STATE_HOME:-$HOME/.local/state}/diplomat/resume}; RUN=${RESTART_RUN:-sudo -n}; mkdir -p "$D"; cd "$D" || exit 1
if [ -n "${1:-}" ]; then
  case $1 in *[!0-9]*) echo "usage: planned-restart.sh [SECONDS]" >&2; exit 2;; esac
  $RUN rtcwake -m no -s "$1" || { echo "the clock alarm could not be set: not powering off" >&2; exit 1; }
fi
if [ -s list.tsv ]; then
  tmux kill-server 2>/dev/null; sleep "${RESTART_SETTLE:-4}"
  [ -n "${RESUME_PARK:-}" ] && [ -d "$RESUME_PARK" ] && [ ! -e parked ] && mv "$RESUME_PARK" parked
fi
if [ -n "${1:-}" ]; then what="power-off, wake in $1 s"; else what=restart; fi
echo "$(date "+%F %T") $what" >> log; sync
if [ -n "${1:-}" ]; then $RUN systemctl poweroff; else $RUN systemctl reboot; fi
