#!/bin/sh
# The check gate's entry point. hooks/hooks.json runs it on every Skill call, prompt
# expansion, Write, Edit and Stop, in every session where the plugin is enabled.
#
#   sh check_gate.sh start|record|stop    (the hook's JSON on stdin)
#
# record and stop exit before any Python starts when no session id in the input has a
# started-* marker in its state folder. That is the path of every session that never ran
# add-framework, add-advisor or find-potential-advisors. start starts Python only when the
# input names one of those skills.
#
# Otherwise it finds python3 or python, 3.9 or newer, and hands the input to check_gate.py.
# With no working Python: record exits; stop blocks once per session with CHECK NOT VERIFIED
# and allows every later stop; start warns when a gated skill starts.
#
# The state folder is ALIGNED_CHECK_STATE_DIR when set and not empty, else
# $HOME/.cache/aligned/check-gate, the same rule as skills/_shared/state_dir.py.
#
# POSIX sh only. External tools: cat, sed, grep. Always exits 0.

sub=${1:-}
case $sub in
  start|record|stop) ;;
  *) exit 0 ;;
esac

case $0 in
  */*) here=${0%/*} ;;
  *) here=. ;;
esac

input=$(cat)

if [ -n "${ALIGNED_CHECK_STATE_DIR:-}" ]; then
  state=$ALIGNED_CHECK_STATE_DIR
else
  state=${HOME:-}/.cache/aligned/check-gate
fi

PY=
find_python() {
  for py in python3 python; do
    if "$py" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; then
      PY=$py
      return 0
    fi
  done
  return 1
}

hand_off() {
  printf '%s\n' "$input" | "$PY" "$here/check_gate.py" "$sub"
  exit 0
}

if [ "$sub" = start ]; then
  # Every match in check_gate.py needs the bare skill name somewhere in the input.
  case $input in
    *add-framework*|*add-advisor*|*find-potential-advisors*) ;;
    *) exit 0 ;;
  esac
  if find_python; then
    hand_off
  fi
  case $input in
    *aligned:add-framework*|*aligned:add-advisor*|*aligned:find-potential-advisors*)
      printf '%s\n' '{"systemMessage":"The check gate can'"'"'t run on this machine: it needs Python 3.9 or newer, as python3 or python, and none was found. The checks for add-framework, add-advisor and find-potential-advisors will not run."}'
      ;;
  esac
  exit 0
fi

# Print the folder of the first session id on stdin (one per line) that has a start marker.
# The id rule matches check_gate.py's SAFE_ID.
marked_session() {
  while IFS= read -r sid; do
    case $sid in
      [A-Za-z0-9]*) ;;
      *) continue ;;
    esac
    case $sid in
      *[!A-Za-z0-9._-]*) continue ;;
    esac
    [ "${#sid}" -le 200 ] || continue
    for f in "$state/$sid"/started-*; do
      if [ -e "$f" ]; then
        printf '%s' "$state/$sid"
        return 0
      fi
    done
  done
  return 0
}

# record and stop: only an unescaped "session_id": "..." counts, as in nothing_owed().
sdir=$(printf '%s\n' "$input" \
  | grep -o '"session_id"[[:space:]]*:[[:space:]]*"[^"\]*"' \
  | sed 's/^.*"\([^"]*\)"$/\1/' \
  | marked_session)
[ -n "$sdir" ] || exit 0

if find_python; then
  hand_off
fi

[ "$sub" = stop ] || exit 0
[ -e "$sdir/no-python" ] && exit 0
if printf '' 2>/dev/null >"$sdir/no-python"; then
  printf '%s\n' '{"decision":"block","reason":"The check gate can'"'"'t run: no working Python 3.9 or newer was found. Start the reply with CHECK NOT VERIFIED and say so."}'
fi
exit 0
