# Показывает, какой уровень Colab видит у аккаунта: баланс и список доступных ускорителей.
# Запуск на VPS (токены не печатаются):
#   PY=$(head -1 /root/.local/bin/colab | sed 's/^#!//'); $PY -I colab_tier.py
# Бесплатный уровень: eligibleGpus == ["T4"], L4/A100/H100/G4 в ineligibleGpus.
# Начисленные юниты Pro/Ultra: currentBalance > 0, L4/A100 переходят в eligibleGpus.
# Проверено 09.12.2026 (Pro): currentBalance 200, eligibleGpus [G4, A100, L4, T4], H100 в ineligibleGpus,
# eligibleTpus [V6E1, V5E1]. Официальный уровень (free/Pro/Pro+) отдаёт REST GET /v1beta/subscription, но ему нужен проект GCP.
import json

from colab_cli.auth import AuthProvider, get_credentials

s = get_credentials(provider=AuthProvider.OAUTH2)
r = s.get(
    "https://colab.research.google.com/tun/m/ccu-info",
    params={"authuser": "0"},
    headers={"Accept": "application/json", "X-Colab-Client-Agent": "colab-cli"},
    timeout=30,
)
body = r.text[4:].lstrip() if r.text.startswith(")]}'") else r.text
print(r.status_code)
print(json.dumps(json.loads(body), indent=1, ensure_ascii=False))
