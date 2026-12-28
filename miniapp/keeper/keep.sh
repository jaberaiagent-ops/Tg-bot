# Keeps the bot alive (owner 2026-12-28: it must answer again within seconds). Sends no message.
#  - its process is gone (crash, or the container came up again): started after 2 seconds
#  - its pulse (bot.pulse, a line a second, see bot/pulse.py) stands still for 20 looks: ended and started
#  - the seller beside the bot (sellhelp.py) is gone: started
#  - the container itself is down: started
# The looking is done by one small shell inside the container, so a second costs next to nothing.
# Intended stop: touch agentbot/.hold (counts for 10 minutes).
# Also: the Hermes agent and its panel are not used any more, so after each start of the container they are
# put down once (the container itself must stay, the bot lives in it).
H=${H:-hermes-agent-buwz-hermes-agent-1}; off=""; down=0
G='
cd "${DIR:-/opt/data/agentbot}" || exit 3
PY=${PY:-/opt/hermes/.venv/bin/python}; T=${T:-1}; FROZEN=${FROZEN:-20}
say() { echo "$(date -u +%FT%TZ) $1"; }
runs() { [ -n "$1" ] && grep -q "$2" "/proc/$1/cmdline" 2>/dev/null; }
held() { [ -n "$(find .hold -mmin -10 2>/dev/null)" ]; }
startbot() {
  [ -n "$(find .start.lock -maxdepth 0 ! -newermt "30 seconds ago" 2>/dev/null)" ] && rmdir .start.lock
  sh start.sh 2>&1 | tail -3
  tries=$((tries+1)); [ "$tries" -gt 3 ] && sleep "$(( tries > 8 ? 15 : (tries-3)*3 ))"
}
echo $$ > .guard.pid; miss=0; same=0; last=; tries=0; good=0; hmiss=0; say "guard on"
while [ "$(cat .guard.pid 2>/dev/null)" = "$$" ]; do
  p=; read -r p 2>/dev/null < bot.pid
  runs "$p" "bot\.py" || p=$(pgrep -f "python -u bot\.py$" | head -1)
  if [ -n "$p" ]; then
    miss=0; good=$((good+1)); [ "$good" -ge 60 ] && tries=0
    a=; read -r a 2>/dev/null < bot.pulse
    case "$a" in
      "$p "*) if [ "$a" = "$last" ]; then same=$((same+1)); else same=0; last=$a; fi ;;
      *) same=0 ;;
    esac
    if [ "$same" -ge "$FROZEN" ]; then
      same=0; good=0
      if held; then say "stands still, on hold"; else say "bot $p stands still: starting it again"; startbot; fi
    fi
  else
    miss=$((miss+1)); good=0; same=0
    if [ "$miss" -ge 2 ]; then
      if held; then [ "$miss" -eq 2 ] && say "bot is gone, on hold"
      else say "bot is gone: starting it"; startbot; miss=0; fi
    fi
  fi
  if [ -f sellhelp.py ]; then
    q=; read -r q 2>/dev/null < sellhelp.pid
    if runs "$q" "sellhelp\.py"; then hmiss=0
    else
      hmiss=$((hmiss+1))
      if [ "$hmiss" -ge 5 ]; then
        hmiss=-25
        ( eval "$(grep "^export BINANCE_INSTANCE_ID=" start.sh)"; nohup "$PY" -u sellhelp.py >> sellhelp.log 2>&1 & echo $! > sellhelp.pid )
        say "seller started"
      fi
    fi
  fi
  sleep "$T"
done
say "another guard took over"
'
while :; do
  S=$(docker inspect -f '{{.State.Running}} {{.State.StartedAt}}' "$H" 2>/dev/null)
  case "$S" in
    true*)
      down=0
      if [ "$S" != "$off" ]; then
        docker exec -u 0 "$H" sh -c '/command/s6-svc -d /run/hermes-service/gateway-default && /command/s6-svc -d /run/service/dashboard' && off=$S && echo "Hermes agent and panel put down"
      fi
      docker exec -u 10000 -e HOME=/opt/data "$H" sh -c "$G" ;;
    *)
      down=$((down+1))
      [ $((down % 5)) -eq 0 ] && { echo "$(date -u +%FT%TZ) container not running: starting it"; docker start "$H"; } ;;
  esac
  sleep 1
done
