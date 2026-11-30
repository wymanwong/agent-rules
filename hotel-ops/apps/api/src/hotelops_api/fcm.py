"""FCM delivery helper.

When ``FCM_SERVER_KEY`` is set, posts to the legacy FCM HTTP endpoint.
Without a key, delivery stays in the local inbox stub (status ``stub``).
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any


FCM_ENDPOINT = "https://fcm.googleapis.com/fcm/send"


def fcm_server_key() -> str | None:
    raw = os.environ.get("FCM_SERVER_KEY", "").strip()
    return raw or None


def deliver_fcm(*, device_tokens: list[str], title: str, body: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
    """Attempt FCM send. Returns a delivery receipt dict."""
    key = fcm_server_key()
    if not key:
        return {
            "status": "stub",
            "detail": "FCM_SERVER_KEY unset — inbox only",
            "attempted": 0,
            "success": 0,
        }
    tokens = [t for t in device_tokens if t]
    if not tokens:
        return {
            "status": "stub",
            "detail": "no FCM device tokens registered",
            "attempted": 0,
            "success": 0,
        }

    payload = {
        "registration_ids": tokens[:1000],
        "notification": {"title": title, "body": body},
        "data": data or {},
        "priority": "high",
    }
    request = urllib.request.Request(
        FCM_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"key={key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            raw = response.read().decode("utf-8")
            parsed = json.loads(raw) if raw else {}
            success = int(parsed.get("success") or 0)
            failure = int(parsed.get("failure") or 0)
            return {
                "status": "sent" if success > 0 and failure == 0 else "partial" if success > 0 else "failed",
                "detail": "fcm http ok",
                "attempted": len(tokens),
                "success": success,
                "failure": failure,
                "multicast_id": parsed.get("multicast_id"),
            }
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:400]
        return {
            "status": "failed",
            "detail": f"http {exc.code}: {detail}",
            "attempted": len(tokens),
            "success": 0,
        }
    except Exception as exc:  # noqa: BLE001 — delivery must never crash fanout
        return {
            "status": "failed",
            "detail": str(exc)[:400],
            "attempted": len(tokens),
            "success": 0,
        }
