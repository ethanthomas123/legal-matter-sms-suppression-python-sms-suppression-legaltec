"""Legal matter SMS decisions and a small Infrai transport."""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: dict[str, Any], status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class MatterIntake:
    matter_id: str
    client_name: str
    phone: str


@dataclass(frozen=True)
class SignedDocumentDelivery:
    matter_id: str
    phone: str
    document_name: str
    signed_url: str


@dataclass(frozen=True)
class DeadlineFollowUp:
    matter_id: str
    phone: str
    deadline: str


@dataclass(frozen=True)
class SmsDecision:
    allowed: bool
    reason: str


class InfraiSmsClient:
    def __init__(self, api_key: str | None = None, opener=urlopen) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.opener = opener

    def send(self, phone: str, message: str) -> dict[str, Any]:
        payload = {
            "messages": [{"to": phone, "body": message}],
            "idempotency_key": str(uuid.uuid4()),
        }
        request = Request(
            "https://api.infrai.cc/v1/sms/batch/send",
            data=json.dumps(payload).encode(),
            method="POST",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )
        for attempt in range(3):
            try:
                response = self.opener(request)
                status = response.status
                envelope = json.loads(response.read().decode())
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode())
                if status == 429 and attempt < 2:
                    time.sleep(float(error.headers.get("Retry-After", 2**attempt)))
                    continue
                if status >= 500:
                    raise
                self._raise_envelope(envelope, status)
            except URLError:
                if attempt < 2:
                    time.sleep(2**attempt)
                    continue
                raise
            self._raise_envelope(envelope, status)
            return envelope["data"]
        raise RuntimeError("send did not complete")

    @staticmethod
    def _raise_envelope(envelope: dict[str, Any], status: int) -> None:
        if not envelope.get("ok"):
            error = envelope.get("error") or {}
            raise InfraiError(error.get("code", "REQUEST_FAILED"), error, status)
        if status >= 400:
            raise InfraiError("REQUEST_FAILED", {"status": status}, status)


class LegalSmsService:
    def __init__(self, client: InfraiSmsClient, suppressed: set[str] | None = None) -> None:
        self.client = client
        self.suppressed = suppressed or set()

    def decide(self, phone: str, opted_out: bool) -> SmsDecision:
        if opted_out:
            return SmsDecision(False, "recipient opted out")
        if phone in self.suppressed:
            return SmsDecision(False, "recipient is suppressed")
        return SmsDecision(True, "recipient is eligible")

    def send_matter_intake(self, intake: MatterIntake, opted_out: bool) -> SmsDecision:
        decision = self.decide(intake.phone, opted_out)
        if decision.allowed:
            self.client.send(intake.phone, f"{intake.client_name}, your matter {intake.matter_id} is ready for intake.")
        return decision

    def send_signed_document(self, delivery: SignedDocumentDelivery, opted_out: bool) -> SmsDecision:
        decision = self.decide(delivery.phone, opted_out)
        if decision.allowed:
            self.client.send(delivery.phone, f"Signed document: {delivery.document_name} {delivery.signed_url}")
        return decision

    def send_deadline_follow_up(self, follow_up: DeadlineFollowUp, opted_out: bool) -> SmsDecision:
        decision = self.decide(follow_up.phone, opted_out)
        if decision.allowed:
            self.client.send(follow_up.phone, f"Matter {follow_up.matter_id} has a deadline on {follow_up.deadline}.")
        return decision
