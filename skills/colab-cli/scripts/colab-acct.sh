#!/usr/bin/env bash
# Запуск colab от имени конкретного Google-аккаунта (у каждого свои юниты).
#   colab-acct.sh <acct> <аргументы colab...>
#   colab-acct.sh w1 usage                      # первый раз — вход по ссылке (код вводит Павел)
#   colab-acct.sh w1 run --timeout 0 job.py
# Токен аккаунта: /root/.colab/<acct>/python_keyring/keyring_pass.cfg (keyrings.alt берёт XDG_DATA_HOME).
# Сессии аккаунта: ~/.config/colab-cli/<acct>-sessions.json.
# СТАТУС: вход через oauth2 + файловый keyring проверен на одном аккаунте (13.11.2026);
# разделение аккаунтов через XDG_DATA_HOME живьём ещё не проверено.
set -euo pipefail
acct="${1:?usage: colab-acct.sh <acct> <colab args...>}"; shift
[[ "$acct" =~ ^[A-Za-z0-9_-]+$ ]] || { echo "плохое имя аккаунта" >&2; exit 2; }
dir="${COLAB_ACCT_DIR:-/root/.colab}/$acct"
mkdir -p "$dir" && chmod 700 "$dir"
export XDG_DATA_HOME="$dir"
exec /root/.local/bin/colab --auth=oauth2 --config "$HOME/.config/colab-cli/${acct}-sessions.json" "$@"
