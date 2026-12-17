#!/bin/bash
# Подключить Google-аккаунт к vids2api: перебирает профили браузера, где открыт Google Vids,
# и отправляет куки каждого на /api/extension/push, пока сервис не примет (найдёт документ Vids).
# Пароль Google НЕ нужен. Значения кук в терминал не печатаются.
# Запускать САМому Павлу (авто-режим Claude блокирует чтение базы кук).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; cd "$here"
set -a; source ./vids.env; set +a
EDITOR_URL="${1:-}"   # необязательная ссылка на существующий Vids-документ (обходит авто-поиск)

echo "Ищу профили с открытым Google Vids…"
python3 extract_google_cookies.py --host docs.google.com --list > /tmp/vids_cands.txt || true
if [ ! -s /tmp/vids_cands.txt ]; then
  echo "❌ Нет профиля, где открыт docs.google.com (Vids). Открой vids.new под нужным аккаунтом и повтори."; exit 2
fi
echo "Кандидаты (где открыт Vids):"; sed 's/^/  · /' /tmp/vids_cands.txt

push_one(){  # $1 browser  $2 profile
  python3 extract_google_cookies.py --host docs.google.com --browser "$1" --profile "$2" --out /tmp/vids_cookies.json >/dev/null 2>&1
  python3 - "$VIDS2API_URL" "$VIDS2API_PUSH_TOKEN" "${EDITOR_URL:-}" <<'PY'
import json,sys,urllib.request,urllib.error
url,tok=sys.argv[1],sys.argv[2]
editor=sys.argv[3] if len(sys.argv)>3 else ""
cookies=json.load(open('/tmp/vids_cookies.json'))
payload={'cookies':cookies,'remark':'<your-google-account>'}
if editor: payload['editor_url']=editor
body=json.dumps(payload).encode()
r=urllib.request.Request(url+'/api/extension/push',data=body,headers={'Content-Type':'application/json','X-Push-Token':tok})
try:
    d=json.load(urllib.request.urlopen(r,timeout=180)); print('OK '+json.dumps(d,ensure_ascii=False)[:500])
except urllib.error.HTTPError as e:
    print('ERR %d %s'%(e.code,e.read().decode()[:400]))
PY
}

ok=0
while IFS=$'\t' read -r b p; do
  [ -z "${b:-}" ] && continue
  echo "→ пробую $b/$p (нажми Allow в Keychain)…"
  out="$(push_one "$b" "$p")" || true
  echo "   $out"
  case "$out" in OK*) echo "✅ Подключено из $b/$p"; ok=1; break;; esac
done < /tmp/vids_cands.txt
[ "$ok" = 1 ] || echo "⚠️ Ни один профиль не принят (у аккаунтов нет документа Vids или сессия протухла)."
