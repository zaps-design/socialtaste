#!/usr/bin/env bash
# Regenerate one README example: a clean temp project with only the skill installed, the example's
# input/ files and its request.md as the prompt, run headless in Claude Code. Writes
# examples/<id>/out/ (deliverables) and examples/<id>/run.log (heartbeat). The agent runs with permission
# prompts off, so only run requests you trust. The old out/ is replaced only when the run made slides.
#
#   tools/run_example.sh examples/04-one-photo-swipe
#
# Env: ST_MODEL (default claude-opus-5-5), ST_EFFORT (high), ST_WALL_MIN (45),
#      ST_PY_BIN (folder whose python has playwright, pillow and numpy; default: python3 on PATH)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
EX="$(cd "${1:?example dir}" && pwd)"
MODEL="${ST_MODEL:-claude-opus-5-5}"; EFFORT="${ST_EFFORT:-high}"; WALL_MIN="${ST_WALL_MIN:-45}"
RUN="$(mktemp -d "${TMPDIR:-/tmp}/st-example.XXXXXX")"; RUN="$(cd "$RUN" && pwd -P)"
mkdir -p "$RUN/.claude/skills" "$RUN/.tmp"
rsync -a "$ROOT/skills/socialtaste/" "$RUN/.claude/skills/socialtaste/"
[ -d "$EX/input" ] && rsync -a "$EX/input/" "$RUN/input/"
REQ="$(cat "$EX/request.md")"
PROMPT="$REQ

(Any files I mentioned are in input/. Put the finished slides in out/. Work unattended: nobody will answer questions, so make reasonable decisions yourself and finish.)"
[ -n "${ST_PY_BIN:-}" ] && export PATH="$ST_PY_BIN:$PATH"
export TMPDIR="$RUN/.tmp" PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/Library/Caches/ms-playwright}"
LOG="$RUN/agent.jsonl"; START=$(date +%s)
( cd "$RUN" && exec claude -p "$PROMPT" --model "$MODEL" --effort "$EFFORT" --max-turns 100 \
    --setting-sources project --settings '{"autoMemoryEnabled":false}' \
    --strict-mcp-config --mcp-config '{"mcpServers":{}}' \
    --tools "Bash,Read,Write,Edit,Glob,Grep,Skill,Agent" --permission-mode bypassPermissions \
    --no-session-persistence --output-format stream-json --verbose > "$LOG" 2> "$RUN/agent.stderr" ) &
PID=$!
while kill -0 $PID 2>/dev/null; do
  EL=$(( $(date +%s) - START ))
  PNGS=$( (find "$RUN/out" -maxdepth 1 -name 'slide-*.png' 2>/dev/null || true) | wc -l | tr -d ' ')
  MSGS=$(grep -c '"type":"assistant"' "$LOG" 2>/dev/null || true)
  echo "[$(date +%H:%M:%S)] $(basename "$EX") ${EL}s msgs=${MSGS:-0} pngs=$PNGS" | tee -a "$EX/run.log"
  [ $EL -gt $(( WALL_MIN * 60 )) ] && { echo "wall cap hit" | tee -a "$EX/run.log"; kill $PID; break; }
  sleep 30
done
wait $PID 2>/dev/null || true
[ -f "$RUN/out/slide-1.png" ] || { echo "no slides were made; $EX is unchanged, logs are in $RUN" >&2; exit 1; }
rm -rf "$EX/out" "$EX/work"
[ -d "$RUN/out" ] && rsync -a "$RUN/out/" "$EX/out/"
[ -f "$RUN/work/brief.json" ] && mkdir -p "$EX/work" && cp "$RUN/work/brief.json" "$EX/work/brief.json"
python3 - "$LOG" "$EX/run.log" <<'PY'
import json, sys
r = {}
for l in open(sys.argv[1], errors="replace"):
    try:
        d = json.loads(l)
    except Exception:
        continue
    if d.get("type") == "result":
        r = d
open(sys.argv[2], "a").write(f"RESULT turns={r.get('num_turns')} subtype={r.get('subtype')}\n{(r.get('result') or '')[:1500]}\n")
PY
echo "[$(date +%H:%M:%S)] $(basename "$EX") done -> $(ls "$EX/out" 2>/dev/null | wc -l | tr -d ' ') files" | tee -a "$EX/run.log"
rm -rf "$RUN"
