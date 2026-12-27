# One job: the bot's process is gone (server or container came up again, crash) -> start it.
# Also: the Hermes agent and its panel are not used any more, so after each start of the container they are
# put down once (the container itself must stay, the bot lives in it). Sends no message. Intended stop: touch agentbot/.hold (counts for 10 minutes).
H=${H:-hermes-agent-buwz-hermes-agent-1}; T=${T:-10}; miss=0; said=""; off=""
say() { [ "$1" = "$said" ] || { said="$1"; echo "$(date -u +%FT%TZ) $1"; }; }
while :; do
  if ! P=$(docker top "$H" -eo pid,args 2>/dev/null); then miss=0; say "container not running"
  elif echo "$P" | grep -q 'python -u bot\.py$'; then
    miss=0; say "bot is running"
    S=$(docker inspect -f '{{.State.StartedAt}}' "$H" 2>/dev/null)
    if [ -n "$S" ] && [ "$S" != "$off" ]; then
      docker exec -u 0 "$H" sh -c '/command/s6-svc -d /run/hermes-service/gateway-default && /command/s6-svc -d /run/service/dashboard' && off=$S && echo "Hermes agent and panel put down"
    fi
  else
    miss=$((miss+1)); say "bot process missing"
    if [ $miss -ge 3 ]; then
      miss=0
      docker exec -u 10000 -e HOME=/opt/data -w /opt/data/agentbot "$H" sh -c '
        [ -n "$(find .hold -mmin -10 2>/dev/null)" ] && { echo "on hold"; exit 0; }
        [ -n "$(find .start.lock -maxdepth 0 -mmin +2 2>/dev/null)" ] && rmdir .start.lock
        sh start.sh' 2>&1 | tail -3
      said=""
    fi
  fi
  sleep $T
done
