from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True)
class AskEvaWebhookEvent:
    event_id: str
    event_type: str
    payload: dict[str, Any]


class AskEvaClient(ABC):
    @abstractmethod
    def send_template(
        self, recipient: str, template_name: str, variables: dict[str, str]
    ) -> dict[str, Any]:
        """Send an approved AskEva template."""

    @abstractmethod
    def send_text(self, recipient: str, text: str) -> dict[str, Any]:
        """Send free-form text within provider policy."""

    @abstractmethod
    def list_contacts(self, cursor: str | None = None) -> dict[str, Any]:
        """List AskEva contacts when the official API confirms this operation."""

    @abstractmethod
    def list_leads(self, cursor: str | None = None) -> dict[str, Any]:
        """List AskEva leads when the official API confirms this operation."""

    @abstractmethod
    def update_tags(self, contact_ref: str, tags: list[str]) -> dict[str, Any]:
        """Update AskEva tags/attributes when the official API confirms this operation."""

    @abstractmethod
    def verify_webhook(self, payload: bytes, headers: dict[str, str]) -> bool:
        """Verify an AskEva webhook according to its confirmed contract."""

    @abstractmethod
    def parse_webhook_event(self, payload: bytes) -> AskEvaWebhookEvent:
        """Map an AskEva payload to the normalized CareFlow event."""


class MockAskEvaClient(AskEvaClient):
    def send_template(
        self, recipient: str, template_name: str, variables: dict[str, str]
    ) -> dict[str, Any]:
        return {
            "mock": True,
            "recipient": recipient,
            "template_name": template_name,
            "variables": variables,
        }

    def send_text(self, recipient: str, text: str) -> dict[str, Any]:
        return {"mock": True, "recipient": recipient, "text": text}

    def list_contacts(self, cursor: str | None = None) -> dict[str, Any]:
        return {"items": [], "next_cursor": None}

    def list_leads(self, cursor: str | None = None) -> dict[str, Any]:
        return {"items": [], "next_cursor": None}

    def update_tags(self, contact_ref: str, tags: list[str]) -> dict[str, Any]:
        return {"mock": True, "contact_ref": contact_ref, "tags": tags}

    def verify_webhook(self, payload: bytes, headers: dict[str, str]) -> bool:
        return True

    def parse_webhook_event(self, payload: bytes) -> AskEvaWebhookEvent:
        import json

        data = json.loads(payload)
        return AskEvaWebhookEvent(
            event_id=str(data.get("event_id", data.get("id", "fixture-event"))),
            event_type=str(data.get("event_type", data.get("type", "message"))),
            payload=data,
        )


class HttpAskEvaClient(AskEvaClient):
    def __init__(
        self,
        base_url: str,
        auth_header: str,
        auth_value: str,
        send_endpoint: str = "",
        contacts_endpoint: str = "",
        leads_endpoint: str = "",
        tags_endpoint: str = "",
        verify_token: str = "",
        webhook_secret: str = "",
        timeout_seconds: float = 15,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.auth_header = auth_header
        self.auth_value = auth_value
        self.send_endpoint = send_endpoint
        self.contacts_endpoint = contacts_endpoint
        self.leads_endpoint = leads_endpoint
        self.tags_endpoint = tags_endpoint
        self.verify_token = verify_token
        self.webhook_secret = webhook_secret
        self.timeout_seconds = timeout_seconds

    def _headers(self) -> dict[str, str]:
        return {self.auth_header: self.auth_value}

    def _post(self, endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not endpoint:
            raise NotImplementedError(
                "AskEva endpoint is not configured; confirm the official API contract."
            )
        url = endpoint if endpoint.startswith("http") else f"{self.base_url}/{endpoint.lstrip('/')}"
        response = httpx.post(
            url,
            headers=self._headers(),
            json=payload,
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()
        data: dict[str, Any] = response.json()
        return data

    def send_template(
        self, recipient: str, template_name: str, variables: dict[str, str]
    ) -> dict[str, Any]:
        # ASSUMPTION: confirm the send payload and endpoint with AskEva.
        return self._post(
            self.send_endpoint,
            {
                "recipient": recipient,
                "template_name": template_name,
                "variables": variables,
            },
        )

    def send_text(self, recipient: str, text: str) -> dict[str, Any]:
        # ASSUMPTION: confirm the send payload and endpoint with AskEva.
        return self._post(self.send_endpoint, {"recipient": recipient, "text": text})

    def list_contacts(self, cursor: str | None = None) -> dict[str, Any]:
        if not self.contacts_endpoint:
            raise NotImplementedError("AskEva contacts endpoint is not configured.")
        url = (
            self.contacts_endpoint
            if self.contacts_endpoint.startswith("http")
            else f"{self.base_url}/{self.contacts_endpoint.lstrip('/')}"
        )
        response = httpx.get(
            url,
            headers=self._headers(),
            params={"cursor": cursor} if cursor else None,
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()
        data: dict[str, Any] = response.json()
        return data

    def list_leads(self, cursor: str | None = None) -> dict[str, Any]:
        if not self.leads_endpoint:
            raise NotImplementedError("AskEva leads endpoint is not configured.")
        url = (
            self.leads_endpoint
            if self.leads_endpoint.startswith("http")
            else f"{self.base_url}/{self.leads_endpoint.lstrip('/')}"
        )
        response = httpx.get(
            url,
            headers=self._headers(),
            params={"cursor": cursor} if cursor else None,
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()
        data: dict[str, Any] = response.json()
        return data

    def update_tags(self, contact_ref: str, tags: list[str]) -> dict[str, Any]:
        if not self.tags_endpoint:
            raise NotImplementedError("AskEva tags endpoint is not configured.")
        return self._post(
            self.tags_endpoint,
            {"contact_ref": contact_ref, "tags": tags},
        )

    def verify_webhook(self, payload: bytes, headers: dict[str, str]) -> bool:
        if not self.webhook_secret:
            return True
        import hashlib
        import hmac

        signature = next(
            (
                value
                for key, value in headers.items()
                if key.lower() in {"x-askeva-signature", "x-webhook-signature"}
            ),
            "",
        )
        if signature.lower().startswith("sha256="):
            signature = signature.split("=", 1)[1]
        expected = hmac.new(
            self.webhook_secret.encode(), payload, hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(expected, signature)

    def parse_webhook_event(self, payload: bytes) -> AskEvaWebhookEvent:
        import json

        data = json.loads(payload)
        # ASSUMPTION: AskEva's official event identifiers and names must replace these fallbacks.
        return AskEvaWebhookEvent(
            event_id=str(data.get("event_id", data.get("id", ""))),
            event_type=str(data.get("event_type", data.get("type", "unknown"))),
            payload=data,
        )
