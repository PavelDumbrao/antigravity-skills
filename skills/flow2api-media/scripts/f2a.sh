#!/bin/bash
# flow2api helper: tunnel + admin API shortcuts. Creds are pulled from the VPS .secrets.env
# (never printed). Requires: ssh alias `hostinger`, python3.
#   f2a.sh tunnel        # open SSH tunnel 127.0.0.1:8030 -> VPS
#   f2a.sh env           # write ./f2a.env (600) with URL/API_KEY/ADMIN_PASSWORD from VPS
#   f2a.sh tokens        # list connected accounts + credits
#   f2a.sh credits <id>  # refresh + show credits for a token id
#   f2a.sh captcha <m>   # set captcha method (personal | flow2api_team | yescaptcha | ...)
#   f2a.sh health
set -euo pipefail
VPS="${FLOW2API_SSH:-hostinger}"
REMOTE_DIR="${FLOW2API_REMOTE_DIR:-/opt/flow2api}"
URL="${FLOW2API_URL:-http://127.0.0.1:8030}"
here="$(cd "$(dirname "$0")" && pwd)"

login() {  # echoes admin bearer token
  : "${FLOW2API_ADMIN_PASSWORD:?source f2a.env first (run: f2a.sh env)}"
  curl -s -X POST "$URL/api/admin/login" -H "Content-Type: application/json" \
    -d "{\"username\":\"admin\",\"password\":\"$FLOW2API_ADMIN_PASSWORD\"}" \
    | python3 -c "import sys,json;print(json.load(sys.stdin)['token'])"
}

case "${1:-}" in
  tunnel)
    pgrep -f "8030:127.0.0.1:8030 $VPS" >/dev/null && { echo "tunnel already up"; exit 0; }
    ssh -f -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -L 127.0.0.1:8030:127.0.0.1:8030 "$VPS"
    curl -s -m 5 "$URL/health" >/dev/null && echo "tunnel up -> $URL" ;;
  env)
    ssh -o ConnectTimeout=20 "$VPS" "grep -E '^(FLOW2API_API_KEY|FLOW2API_ADMIN_PASSWORD)=' $REMOTE_DIR/.secrets.env" > "$here/f2a.env"
    echo "FLOW2API_URL=$URL" >> "$here/f2a.env"; chmod 600 "$here/f2a.env"
    echo "wrote $here/f2a.env (source it: set -a; . $here/f2a.env; set +a)" ;;
  health) curl -s "$URL/health"; echo ;;
  tokens)
    T=$(login); curl -s "$URL/api/tokens" -H "Authorization: Bearer $T" \
      | python3 -c "import sys,json;d=json.load(sys.stdin);ts=d if isinstance(d,list) else d.get('tokens',[]);print('accounts:',len(ts));[print(' ',t.get('id'),t.get('email'),'| active',t.get('is_active'),'| credits',t.get('credits'),'| ban',t.get('ban_reason')) for t in ts]" ;;
  credits)
    T=$(login); curl -s -X POST "$URL/api/tokens/$2/refresh-credits" -H "Authorization: Bearer $T" >/dev/null
    curl -s "$URL/api/tokens" -H "Authorization: Bearer $T" | python3 -c "import sys,json;d=json.load(sys.stdin);ts=d if isinstance(d,list) else d.get('tokens',[]);[print(t.get('id'),t.get('email'),'credits',t.get('credits')) for t in ts if str(t.get('id'))=='$2']" ;;
  captcha)
    T=$(login); curl -s -X POST "$URL/api/captcha/config" -H "Authorization: Bearer $T" \
      -H "Content-Type: application/json" -d "{\"captcha_method\":\"$2\"}"; echo ;;
  *) echo "usage: f2a.sh {tunnel|env|health|tokens|credits <id>|captcha <method>}"; exit 1 ;;
esac
