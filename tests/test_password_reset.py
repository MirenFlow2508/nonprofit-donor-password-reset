import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from password_reset_service import ResetReceipt, request_donor_reset


class FakeClient:
    def __init__(self):
        self.calls = []

    def reset_request(self, email):
        self.calls.append(("reset", email))
        return {"ok": True, "data": {"request_id": "req-7", "reset_link": "https://reset.example/req-7"}}

    def send_reset_email(self, email, reset_link):
        self.calls.append(("email", email, reset_link))
        return {"ok": True, "data": {"message_id": "msg-9"}}


def test_donor_reset_requests_link_before_sending_receipt():
    client = FakeClient()
    result = request_donor_reset(client, "donor@example.org")

    assert result == ResetReceipt("donor@example.org", "req-7", "msg-9")
    assert client.calls == [
        ("reset", "donor@example.org"),
        ("email", "donor@example.org", "https://reset.example/req-7"),
    ]
