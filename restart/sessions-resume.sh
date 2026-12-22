#!/bin/bash
# sessions-resume.sh: after a planned restart, start the sessions in list.tsv in tmux and answer the start-up questions, once.
# list.tsv, tab-separated: tmux name, folder, command. For example: main<TAB>/home/me/project<TAB>claude --continue
# The list is then renamed done-<time>.tsv, so an unplanned reboot starts nothing. A session that does not come up leaves its
# last screen lines in the log. It answers yes to "trust this folder": list only folders you trust.
# Config: RESUME_DIR, RESUME_PARK (see planned-restart.sh), RESUME_READY (text that shows a session is up), RESUME_WAIT (tries of
# 2 s each, default 60), RESUME_NET (address to wait for before starting; empty = do not wait).
set -u
D=${RESUME_DIR:-${XDG_STATE_HOME:-$HOME/.local/state}/diplomat/resume}; cd "$D" 2>/dev/null || exit 0; [ -s list.tsv ] || exit 0
READY=${RESUME_READY:-bypass permissions on|for shortcuts|accept edits on}; NET=${RESUME_NET-https://api.anthropic.com/}
note() { echo "$(date '+%F %T') $*" >> log; }
screen() { tmux capture-pane -p -t "=$1:" 2>/dev/null; }
pick() { # NAME SCREEN CHOICE: press Enter when the cursor is on CHOICE, else move down
  if grep -qi "❯ .*$3" <<<"$2"; then tmux send-keys -t "=$1:" Enter; else tmux send-keys -t "=$1:" Down; fi; }
settle() {
  local o i
  for ((i = 0; i < ${RESUME_WAIT:-60}; i++)); do
    o=$(screen "$1")
    if grep -qi "trust this folder" <<<"$o"; then pick "$1" "$o" yes
    elif grep -qi "resume full session" <<<"$o"; then pick "$1" "$o" "resume full session"
    elif grep -qE "$READY" <<<"$o"; then note "$1 is up"; return 0; fi
    sleep 2
  done
  note "$1 NOT up:"; screen "$1" | grep -v '^ *$' | tail -15 >> log; return 1
}
[ -n "${RESUME_PARK:-}" ] && [ -d parked ] && [ ! -e "$RESUME_PARK" ] && mv parked "$RESUME_PARK"
[ -n "$NET" ] && for ((i = 0; i < 60; i++)); do curl -s -o /dev/null -m 4 "$NET" && break; sleep 3; done
while IFS=$'\t' read -r name dir cmd; do
  [ -n "$cmd" ] || continue
  tmux has-session -t "=$name" 2>/dev/null || tmux new -d -s "$name" -x 180 -y 50 -c "$dir" "$cmd; exec bash -l" </dev/null
  note "started $name"
done < list.tsv
pids=(); while IFS=$'\t' read -r name _ cmd; do [ -n "$cmd" ] && { settle "$name" & pids+=($!); }; done < list.tsv
rc=0; for p in "${pids[@]}"; do wait "$p" || rc=1; done
mv list.tsv "done-$(date +%Y%m%d-%H%M%S).tsv"; exit $rc
