#!/bin/bash
# Помощник разовой привязки Flow2API Token Updater в Comet:
# 1) Копирует FLOW2API_PLUGIN_TOKEN с hostinger:/opt/flow2api/.secrets.env в буфер обмена (pbcopy, без вывода в терминал)
# 2) Открывает папку расширения ~/Applications/flow2api-token-updater в Finder для перетаскивания
set -euo pipefail
ssh hostinger "grep '^FLOW2API_PLUGIN_TOKEN=' /opt/flow2api/.secrets.env | cut -d= -f2- | tr -d '\"'\''\r\n'" | pbcopy
open -R "$HOME/Applications/flow2api-token-updater"
echo "Готово:"
echo "1. В Comet открой comet://extensions, включи 'Режим разработчика' и перетащи папку flow2api-token-updater."
echo "2. Нажми на иконку Flow2API Token Updater -> в поле Connection Token нажми Cmd+V (токен уже в буфере)."
echo "3. Нажми 'Сохранить и пушнуть' (URL, email и интервал 20 мин уже подставлены)."
