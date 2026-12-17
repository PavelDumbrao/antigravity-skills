#!/bin/bash
# Подключить аккаунт(ы) к flow2api, вытащив cookie из браузера, где открыт Flow.
#   connect_account.sh one   # один аккаунт (первый найденный профиль с сессией Flow)
#   connect_account.sh all   # все профили, где открыт Flow (мультиаккаунт = по профилю на аккаунт)
# Требует: ./f2a.env (run: f2a.sh env) с FLOW2API_URL/ADMIN_PASSWORD. Cookie в терминал не печатаются.
# ВАЖНО: авто-режим Claude блокирует чтение cookie-базы браузера — этот скрипт запускает ПОЛЬЗОВАТЕЛЬ.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; cd "$here"
set -a; source ./f2a.env; set +a
mode="${1:-one}"

if [ "$mode" = "all" ]; then
  python3 extract_all.py --out /tmp/f2a_accounts.json
  PAYLOAD=/tmp/f2a_accounts.json; MULTI=1
else
  python3 extract_cookies.py --out /tmp/f2a_cookies.json
  PAYLOAD=/tmp/f2a_cookies.json; MULTI=0
fi

TOKEN=$(curl -s -X POST "$FLOW2API_URL/api/admin/login" -H "Content-Type: application/json" \
  -d "{\"username\":\"admin\",\"password\":\"$FLOW2API_ADMIN_PASSWORD\"}" \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['token'])")

echo "Импорт (flow2api сам определит email по cookie)…"
MULTI=$MULTI PAYLOAD=$PAYLOAD FLOW2API_URL=$FLOW2API_URL TOKEN=$TOKEN python3 - <<'PY'
import json,os,urllib.request,urllib.error
multi=os.environ["MULTI"]=="1"; p=os.environ["PAYLOAD"]
data=json.load(open(p))
if multi:
    items=[{"google_cookies":x["google_cookies"],"is_active":True} for x in data]
else:
    items=[{"google_cookies":open(p).read(),"is_active":True}]
body=json.dumps({"tokens":items}).encode()
r=urllib.request.Request(os.environ["FLOW2API_URL"]+"/api/tokens/import",data=body,
  headers={"Content-Type":"application/json","Authorization":"Bearer "+os.environ["TOKEN"]})
try: print(json.dumps(json.load(urllib.request.urlopen(r,timeout=600)),ensure_ascii=False)[:900])
except urllib.error.HTTPError as e: print("HTTP",e.code,e.read().decode()[:900])
PY

echo "--- аккаунты ---"
curl -s "$FLOW2API_URL/api/tokens" -H "Authorization: Bearer $TOKEN" \
  | python3 -c "import sys,json;d=json.load(sys.stdin);ts=d if isinstance(d,list) else d.get('tokens',[]);print('accounts:',len(ts));[print(' ',t.get('id'),t.get('email'),'| active',t.get('is_active'),'| credits',t.get('credits')) for t in ts]"
