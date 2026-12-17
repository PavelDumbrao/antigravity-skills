#!/usr/bin/env python3
"""Minimal zero-dependency YesCaptcha API client and balance CLI.

Reads API key from YESCAPTCHA_API_KEY env var (never hardcode keys).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


DEFAULT_BASE_URL = "https://api.yescaptcha.com"
SLOT_RETRY_ERRORS = {"ERROR_NO_SLOT_AVAILABLE", "ERROR_NO_SLOT_AVAILABLE_BLOCK"}


class YesCaptchaError(RuntimeError):
    """Raised when YesCaptcha returns an API or HTTP error."""


@dataclass(frozen=True)
class CaptchaSolution:
    token: str
    user_agent: str
    raw: dict[str, Any]


class YesCaptchaClient:
    """Lightweight sync YesCaptcha v1-style JSON client (stdlib only)."""

    def __init__(
        self,
        client_key: str | None = None,
        base_url: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.client_key = (client_key if client_key is not None else os.environ.get("YESCAPTCHA_API_KEY", "")).strip()
        if not self.client_key:
            raise ValueError("YESCAPTCHA_API_KEY is not set")
        self.base_url = (base_url or os.environ.get("YESCAPTCHA_BASE_URL") or DEFAULT_BASE_URL).strip().rstrip("/")
        self.timeout = timeout

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url}/{path.lstrip('/')}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                status = resp.status
                raw = resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            status = exc.code
            raw = exc.read().decode("utf-8", errors="replace")
            if status >= 500:
                raise YesCaptchaError(f"HTTP {status} from {url}") from exc
        except urllib.error.URLError as exc:
            raise YesCaptchaError(f"Network error calling {url}: {exc.reason}") from exc

        if status >= 500:
            raise YesCaptchaError(f"HTTP {status} from {url}")
        try:
            return json.loads(raw)
        except ValueError as exc:
            raise YesCaptchaError(f"Non-JSON response (HTTP {status}) from {url}: {raw[:200]}") from exc

    def get_balance(self) -> dict[str, Any]:
        data = self._post("/getBalance", {"clientKey": self.client_key})
        if data.get("errorId"):
            raise YesCaptchaError(f"getBalance error {data.get('errorCode')}: {data.get('errorDescription')}")
        return data

    def create_task(
        self,
        task: dict[str, Any],
        *,
        slot_backoff_seconds: tuple[float, ...] = (3.0, 6.0, 12.0),
    ) -> str:
        attempts = max(1, len(slot_backoff_seconds) + 1)
        last_err: dict[str, Any] = {}
        for idx in range(attempts):
            data = self._post("/createTask", {"clientKey": self.client_key, "task": task})
            task_id = str(data.get("taskId") or "").strip()
            if task_id and not data.get("errorId"):
                return task_id
            last_err = data
            code = str(data.get("errorCode") or "").strip()
            if code in SLOT_RETRY_ERRORS and idx < attempts - 1:
                time.sleep(slot_backoff_seconds[idx])
                continue
            break
        raise YesCaptchaError(
            f"createTask failed: {last_err.get('errorCode') or 'unknown'} - {last_err.get('errorDescription') or last_err}"
        )

    def get_task_result(self, task_id: str) -> dict[str, Any]:
        return self._post("/getTaskResult", {"clientKey": self.client_key, "taskId": task_id})

    def solve(
        self,
        task: dict[str, Any],
        *,
        poll_interval: float = 3.5,
        max_wait: float = 120.0,
    ) -> CaptchaSolution:
        task_id = self.create_task(task)
        deadline = time.monotonic() + max_wait
        while time.monotonic() < deadline:
            time.sleep(poll_interval)
            res = self.get_task_result(task_id)
            if res.get("errorId"):
                raise YesCaptchaError(
                    f"getTaskResult error {res.get('errorCode')}: {res.get('errorDescription')}"
                )
            if res.get("status") == "ready":
                sol = res.get("solution") or {}
                token = str(sol.get("gRecaptchaResponse") or sol.get("token") or sol.get("text") or "").strip()
                if not token:
                    raise YesCaptchaError(f"Task {task_id} ready but empty solution: {res}")
                return CaptchaSolution(
                    token=token,
                    user_agent=str(sol.get("userAgent") or "").strip(),
                    raw=res,
                )
        raise YesCaptchaError(f"Task {task_id} timed out after {max_wait:.0f}s")

    def solve_recaptcha_v3(
        self,
        *,
        website_url: str,
        website_key: str,
        page_action: str = "submit",
        task_type: str = "RecaptchaV3TaskProxylessM1S9",
        min_score: float | None = 0.9,
        user_agent: str = "",
        poll_interval: float = 3.5,
        max_wait: float = 120.0,
    ) -> CaptchaSolution:
        task: dict[str, Any] = {
            "type": task_type,
            "websiteURL": website_url,
            "websiteKey": website_key,
            "pageAction": page_action,
        }
        if min_score is not None:
            task["minScore"] = min_score
        if user_agent.strip():
            task["userAgent"] = user_agent.strip()
        return self.solve(task, poll_interval=poll_interval, max_wait=max_wait)

    def solve_turnstile(
        self,
        *,
        website_url: str,
        website_key: str,
        action: str = "",
        data: str = "",
        poll_interval: float = 3.5,
        max_wait: float = 120.0,
    ) -> CaptchaSolution:
        task: dict[str, Any] = {
            "type": "TurnstileTaskProxyless",
            "websiteURL": website_url,
            "websiteKey": website_key,
        }
        if action.strip():
            task["action"] = action.strip()
        if data.strip():
            task["data"] = data.strip()
        return self.solve(task, poll_interval=poll_interval, max_wait=max_wait)


def main() -> int:
    parser = argparse.ArgumentParser(description="YesCaptcha API helper CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("balance", help="Print current point balance from YESCAPTCHA_API_KEY")

    args = parser.parse_args()
    client = YesCaptchaClient()
    if args.cmd == "balance":
        info = client.get_balance()
        print(json.dumps(info, ensure_ascii=False))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
