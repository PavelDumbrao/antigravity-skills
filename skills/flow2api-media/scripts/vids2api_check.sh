#!/usr/bin/env bash
# Проверка пула аккаунтов vids2api на Hostinger VPS (запуск с мака).
#   bash vids2api_check.sh            — статус всех аккаунтов + свежая квота с Google
#   bash vids2api_check.sh --speech   — то же + живой тест речи Fenrir (списывает 1 из ~999999)
# Видео и фото не генерирует (квота видео 500/мес, фото 30/мес — тратить только по делу).
# Секреты (api_key, пароль админки) читаются на VPS в переменные и НЕ печатаются.
set -euo pipefail

SPEECH=0
for arg in "$@"; do
  case "$arg" in
    --speech) SPEECH=1 ;;
    -h|--help) sed -n '2,6p' "$0"; exit 0 ;;
    *) echo "Неизвестный аргумент: $arg" >&2; exit 2 ;;
  esac
done

ssh -o BatchMode=yes -o ConnectTimeout=20 hostinger bash -s -- "$SPEECH" <<'REMOTE'
set +e
SPEECH="$1"
DB=/opt/vids2api/data/vids2api.db
API=http://127.0.0.1:8031
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

echo "== Контейнер =="
docker ps --format '{{.Names}} | {{.Status}}' | grep -i '^vids2api' || { echo "vids2api НЕ запущен"; exit 1; }

echo "== Аккаунты (БД vids2api) =="
sqlite3 -header -column "$DB" "SELECT id, email, status, is_active AS act, speech_enabled AS sp, video_enabled AS vid, consecutive_error_count AS cerr, substr(last_error,1,40) AS last_error, substr(last_used_at,1,16) AS last_used FROM accounts ORDER BY id;"

# Админ-сессия: refresh-quota пускает только по ней, API-ключ не подходит.
U=$(sqlite3 "$DB" "SELECT username FROM admin_config WHERE id=1;")
P=$(sqlite3 "$DB" "SELECT password FROM admin_config WHERE id=1;")
BODY=$(python3 -c 'import json,sys;print(json.dumps({"username":sys.argv[1],"password":sys.argv[2]}))' "$U" "$P")
unset P
LOGIN=$(curl -s -c "$TMP/cj" -o /dev/null -w '%{http_code}' -H 'Content-Type: application/json' --data "$BODY" "$API/api/admin/login")
unset BODY

echo "== Квота, свежая с Google (вход в админку: HTTP $LOGIN) =="
for id in $(sqlite3 "$DB" "SELECT id FROM accounts ORDER BY id;"); do
  curl -s -b "$TMP/cj" -X POST "$API/api/accounts/$id/refresh-quota" -o "$TMP/q.json"
  python3 - "$id" "$TMP/q.json" <<'PY'
import json, sys
acc, path = sys.argv[1], sys.argv[2]
try:
    q = json.load(open(path))["quota"]
    part = lambda k: f'{q[k]["available"]}/{q[k]["total"]}'
    print(f"аккаунт {acc}: видео {part('video')}, фото {part('image')}, речь {part('speech')}")
except Exception:
    print(f"аккаунт {acc}: квоту получить не удалось — {open(path).read()[:200]}")
PY
done

if [ "$SPEECH" = "1" ]; then
  K=$(sqlite3 "$DB" "SELECT api_key FROM admin_config WHERE id=1;")
  IK=$(cat /proc/sys/kernel/random/uuid)
  CODE=$(curl -s -o "$TMP/t.wav" -w '%{http_code}' \
    -H "Authorization: Bearer $K" -H 'Content-Type: application/json' -H "Idempotency-Key: $IK" \
    --data '{"model":"vids-speech","voice":"Fenrir","input":"Проверка связи. Раз, два, три."}' \
    "$API/v1/audio/speech")
  unset K
  echo "== Живой тест речи Fenrir: HTTP $CODE =="
  if file "$TMP/t.wav" | grep -q 'WAVE audio'; then
    echo "OK: $(stat -c %s "$TMP/t.wav") байт, $(file -b "$TMP/t.wav")"
  else
    echo "НЕ WAV, ответ: $(head -c 300 "$TMP/t.wav")"
  fi
fi
REMOTE
