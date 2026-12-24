import io
import json

import pytest
from fastapi.testclient import TestClient

import server


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(server, "DASHBOARD_USERNAME", "admin")
    monkeypatch.setattr(server, "DASHBOARD_PASSWORD", "test-password")
    monkeypatch.setattr(server, "ASKEVA_WEBHOOK_SECRET", "test-secret")
    server.init_db()
    test_client = TestClient(server.app)
    test_client.auth = ("admin", "test-password")
    return test_client


def inbound(message_id, text):
    message = {
        "from": "10000000000",
        "id": message_id,
        "timestamp": "1672531200",
        "type": "text",
        "text": {"body": text},
    }
    value = {
        "contacts": [{"wa_id": "10000000000", "profile": {"name": "Test Person"}}],
        "messages": [message],
    }
    return {
        "object": "whatsapp_business_account",
        "entry": [{"id": "1", "changes": [{"value": value}]}],
    }


def deliver(client, payload, token="test-secret"):
    return client.post(
        "/api/askeva/webhook",
        content=json.dumps(payload),
        headers={"X-Webhook-Token": token},
        auth=None,
    )


@pytest.mark.parametrize("path", ["/", "/app.js", "/styles.css", "/api/status"])
def test_frontend_and_status_are_served(client, path):
    assert client.get(path).status_code == 200


@pytest.mark.parametrize(
    "path", ["/.env", "/careflow.db", "/server.py", "/.git/config", "/app/config.py"]
)
def test_project_files_are_not_served(client, path):
    assert client.get(path).status_code == 404


def test_askeva_template_send_builds_request(client, monkeypatch):
    sent = []

    def fake_urlopen(request, timeout):
        sent.append(request)
        return io.BytesIO(b'{"status": "queued"}')

    monkeypatch.setattr(server, "ASKEVA_API_TOKEN", "test-token")
    monkeypatch.setattr(server, "urlopen", fake_urlopen)

    response = client.post(
        "/api/askeva/send-template", json={"to": "+10000000000", "template_name": "hello"}
    )

    assert response.json() == {"status": "queued"}
    assert sent[0].get_method() == "POST"
    saved = client.get("/api/askeva/messages").json()["messages"]
    assert [(m["direction"], m["text"]) for m in saved] == [("outbound", "Template: hello")]


def test_webhook_messages_reach_the_inbox_once(client):
    for payload in (inbound("m1", "first"), inbound("m2", "second"), inbound("m2", "second")):
        assert deliver(client, payload).status_code == 200

    saved = client.get("/api/askeva/messages").json()["messages"]

    assert sorted(m["text"] for m in saved) == ["first", "second"]
    assert saved[0]["name"] == "Test Person"
    assert saved[0]["received_at"] == "2023-01-01 00:00:00"


def test_webhook_rejects_wrong_or_unset_secret(client, monkeypatch):
    assert deliver(client, inbound("m1", "x"), token="wrong").status_code == 401
    monkeypatch.setattr(server, "ASKEVA_WEBHOOK_SECRET", "")
    assert deliver(client, inbound("m1", "x"), token="").status_code == 503


@pytest.mark.parametrize("path", ["/", "/api/askeva/messages", "/api/whatsapp/messages"])
def test_login_is_required(client, monkeypatch, path):
    assert client.get(path, auth=None).status_code == 401
    assert client.get(path, auth=("admin", "wrong")).status_code == 401
    monkeypatch.setattr(server, "DASHBOARD_PASSWORD", "")
    assert client.get(path).status_code == 503
