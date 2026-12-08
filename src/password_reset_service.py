"""A small nonprofit password-reset workflow using Infrai's REST surface."""

import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    """A business response returned by the API."""

    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class ResetReceipt:
    email: str
    request_id: str
    message_id: str


class InfraiClient:
    def __init__(self, key: str, base_url: str = "https://api.infrai.cc"):
        self.key = key
        self.base_url = base_url.rstrip("/")

    def _request(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        payload = __import__("json").dumps(body).encode("utf-8")
        request = Request(
            self.base_url + path,
            data=payload,
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
            method=method,
        )
        for attempt in range(3):
            try:
                with urlopen(request, timeout=15) as response:
                    status = response.status
                    raw = response.read()
                    retry_after = None
            except HTTPError as error:
                status = error.code
                raw = error.read()
                retry_after = error.headers.get("Retry-After")
            except URLError as error:
                raise RuntimeError(f"Infrai transport error: {error.reason}") from error

            envelope = __import__("json").loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                if status == 429 and attempt < 2:
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope
        raise RuntimeError("request retry budget exhausted")

    def reset_request(self, email: str) -> dict[str, Any]:
        return self._request("POST", "/v1/auth/password/reset_request", {"email": email})

    def send_reset_email(self, email: str, reset_link: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/v1/email/send",
            {
                "to": email,
                "subject": "Reset your donor portal password",
                "body": f"Use this link to choose a new password: {reset_link}",
            },
        )


def request_donor_reset(client: InfraiClient, email: str) -> ResetReceipt:
    """Request a reset and return the observable receipt."""
    reset = client.reset_request(email)
    data = reset.get("data") or {}
    metadata = reset.get("metadata") or {}
    request_id = str(metadata.get("request_id", data.get("request_id", "")))
    reset_link = data.get("reset_link") or data.get("url")
    if not reset_link:
        return ResetReceipt(email=email, request_id=request_id, message_id="")
    sent = client.send_reset_email(email, reset_link)
    sent_data = sent.get("data") or {}
    message_id = sent_data.get("message_id")
    if not message_id:
        raise ValueError("email response did not return message_id")
    return ResetReceipt(email=email, request_id=request_id, message_id=message_id)


def client_from_environment() -> InfraiClient:
    key = os.environ["INFRAI_API_KEY"]
    return InfraiClient(key)
