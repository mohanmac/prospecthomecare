import base64
import binascii
import hashlib
import hmac
import json
import os
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request as UrlRequest
from urllib.request import urlopen

from dotenv import load_dotenv
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel

load_dotenv()

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "careflow.db"

ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
API_KEY_SID = os.getenv("TWILIO_API_KEY_SID", "")
API_KEY_SECRET = os.getenv("TWILIO_API_KEY_SECRET", "")
AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")

ASKEVA_API_BASE_URL = os.getenv("ASKEVA_API_BASE_URL", "")
ASKEVA_API_KEY = os.getenv("ASKEVA_API_KEY", "")
ASKEVA_API_TOKEN = os.getenv("ASKEVA_API_TOKEN", "")
ASKEVA_SEND_URL = os.getenv(
    "ASKEVA_SEND_URL",
    "https://backend.askeva.io/v1/message/send-message",
)
ASKEVA_WEBHOOK_SECRET = os.getenv("ASKEVA_WEBHOOK_SECRET", "")
ASKEVA_AUTH_HEADER = os.getenv("ASKEVA_AUTH_HEADER", "Authorization")
ASKEVA_AUTH_PREFIX = os.getenv("ASKEVA_AUTH_PREFIX", "Bearer")
ASKEVA_WEBHOOK_URL = os.getenv("ASKEVA_WEBHOOK_URL", "")
ASKEVA_CONTACTS_URL = os.getenv("ASKEVA_CONTACTS_URL", "")
ASKEVA_CONVERSATIONS_URL = os.getenv("ASKEVA_CONVERSATIONS_URL", "")
ASKEVA_MESSAGES_URL = os.getenv("ASKEVA_MESSAGES_URL", "")
ASKEVA_LEADS_URL = os.getenv("ASKEVA_LEADS_URL", "")

DASHBOARD_USERNAME = os.getenv("DASHBOARD_USERNAME", "") or "admin"
DASHBOARD_PASSWORD = os.getenv("DASHBOARD_PASSWORD", "")
ASKEVA_WEBHOOK_PATH = "/api/askeva/webhook"
ASKEVA_CAPTURE_PATH = "/webhooks/askeva"

app = FastAPI(title="CareFlow")


def valid_login(header: str) -> bool:
    scheme, _, encoded = header.partition(" ")
    if scheme.lower() != "basic":
        return False
    try:
        supplied = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError):
        return False
    return hmac.compare_digest(supplied, f"{DASHBOARD_USERNAME}:{DASHBOARD_PASSWORD}".encode())


@app.middleware("http")
async def require_login(request: Request, call_next):
    if (
        request.method == "POST"
        and (
            request.url.path == ASKEVA_WEBHOOK_PATH
            or request.url.path.startswith(ASKEVA_CAPTURE_PATH + "/")
        )
    ):
        return await call_next(request)
    if not DASHBOARD_PASSWORD:
        return JSONResponse(
            {"detail": "Set DASHBOARD_PASSWORD in .env, then restart the server."},
            status_code=503,
        )
    if not valid_login(request.headers.get("Authorization", "")):
        return Response(status_code=401, headers={"WWW-Authenticate": 'Basic realm="CareFlow"'})
    return await call_next(request)


class SendRequest(BaseModel):
    to: str
    body: str


class AskEvaTemplateSendRequest(BaseModel):
    to: str
    template_name: str
    language_code: str = "en"
    language_policy: str = "deterministic"
    components: list[dict[str, Any]] = []


def init_db():
    with sqlite3.connect(DB_PATH) as connection:
        table = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='whatsapp_messages'"
        ).fetchone()
        if table:
            columns = {row[1] for row in connection.execute("PRAGMA table_info(whatsapp_messages)")}
            if "sid" not in columns:
                connection.execute(
                    "ALTER TABLE whatsapp_messages RENAME TO whatsapp_messages_legacy"
                )
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS askeva_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                provider_event_id TEXT,
                event_type TEXT,
                payload TEXT NOT NULL,
                received_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS askeva_events_raw (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL,
                received_at TEXT DEFAULT CURRENT_TIMESTAMP,
                headers TEXT,
                body_json TEXT,
                signature_ok INTEGER,
                processed_at TEXT,
                error TEXT
            );
            CREATE UNIQUE INDEX IF NOT EXISTS idx_askeva_event_provider_id
                ON askeva_events(provider_event_id)
                WHERE provider_event_id IS NOT NULL;

            CREATE TABLE IF NOT EXISTS askeva_contacts (
                provider_id TEXT PRIMARY KEY,
                phone TEXT,
                name TEXT,
                lead_status TEXT,
                tags TEXT,
                assigned_agent TEXT,
                raw_json TEXT,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS askeva_conversations (
                provider_id TEXT PRIMARY KEY,
                contact_provider_id TEXT,
                phone TEXT,
                name TEXT,
                unread INTEGER DEFAULT 0,
                last_message TEXT,
                last_active TEXT,
                lead_status TEXT,
                assigned_agent TEXT,
                raw_json TEXT,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS askeva_messages (
                provider_id TEXT PRIMARY KEY,
                conversation_provider_id TEXT,
                contact_provider_id TEXT,
                direction TEXT,
                message_type TEXT,
                body TEXT,
                status TEXT,
                provider_timestamp TEXT,
                raw_json TEXT,
                received_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS askeva_leads (
                provider_id TEXT PRIMARY KEY,
                contact_provider_id TEXT,
                phone TEXT,
                name TEXT,
                stage TEXT,
                status TEXT,
                source TEXT,
                tags TEXT,
                assigned_agent TEXT,
                raw_json TEXT,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS whatsapp_messages (
                sid TEXT PRIMARY KEY,
                direction TEXT NOT NULL,
                phone TEXT,
                name TEXT,
                body TEXT,
                status TEXT,
                raw_json TEXT,
                received_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        legacy_exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='whatsapp_messages_legacy'"
        ).fetchone()
        if legacy_exists:
            current_columns = {
                row[1]
                for row in connection.execute("PRAGMA table_info(whatsapp_messages_legacy)")
            }
            required = {"id", "direction", "phone", "name", "text", "status", "received_at"}
            if required <= current_columns:
                connection.execute(
                    """
                    INSERT OR IGNORE INTO whatsapp_messages
                    (sid, direction, phone, name, body, status, received_at)
                    SELECT id, direction, phone, name, text, status, received_at
                    FROM whatsapp_messages_legacy
                    """
                )


init_db()


def configured():
    return bool(ACCOUNT_SID and API_KEY_SID and API_KEY_SECRET)


def twilio_client():
    if not configured():
        raise HTTPException(
            status_code=503, detail="Twilio WhatsApp credentials are not configured"
        )
    try:
        from twilio.rest import Client

        return Client(API_KEY_SID, API_KEY_SECRET, ACCOUNT_SID)
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="The Twilio package is not installed") from exc


def save_message(sid, direction, phone="", name="", body="", status="received", raw_json=""):
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """
            INSERT OR REPLACE INTO whatsapp_messages
            (sid, direction, phone, name, body, status, raw_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (sid, direction, phone, name, body, status, raw_json),
        )


def askeva_configured():
    return bool(
        ASKEVA_WEBHOOK_SECRET
        or ASKEVA_WEBHOOK_URL
        or ASKEVA_API_BASE_URL
        or ASKEVA_CONTACTS_URL
        or ASKEVA_CONVERSATIONS_URL
        or ASKEVA_MESSAGES_URL
        or ASKEVA_LEADS_URL
    )


def message_text(message: dict[str, Any]) -> str:
    kind = message.get("type", "text")
    content = message.get(kind) or {}
    if kind == "interactive":
        content = content.get("button_reply") or content.get("list_reply") or {}
    if not isinstance(content, dict):
        return ""
    keys = ("body", "text", "title", "caption")
    return next((str(content[key]) for key in keys if content.get(key)), "")


def utc_time(timestamp: Any) -> str | None:
    try:
        return datetime.fromtimestamp(int(timestamp), UTC).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def incoming_messages(payload: Any):
    for entry in payload.get("entry") or []:
        for change in entry.get("changes") or []:
            value = change.get("value") or {}
            names = {
                contact.get("wa_id"): (contact.get("profile") or {}).get("name", "")
                for contact in value.get("contacts") or []
            }
            for message in value.get("messages") or []:
                yield message, names.get(message.get("from"), "")


def store_askeva_event(payload: Any, raw_body: bytes):
    raw_text = raw_body.decode("utf-8", errors="replace")
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """
            INSERT OR IGNORE INTO askeva_events (provider_event_id, event_type, payload)
            VALUES (?, ?, ?)
            """,
            (hashlib.sha256(raw_body).hexdigest(), str(payload.get("object", "")), raw_text),
        )
        for message, name in incoming_messages(payload):
            message_id, phone = message.get("id"), message.get("from")
            if not message_id or not phone:
                continue
            connection.execute(
                """
                INSERT OR IGNORE INTO askeva_messages
                (provider_id, contact_provider_id, direction, message_type, body, status,
                 provider_timestamp, raw_json)
                VALUES (?, ?, 'inbound', ?, ?, 'received', ?, ?)
                """,
                (
                    message_id,
                    phone,
                    message.get("type", "text"),
                    message_text(message),
                    utc_time(message.get("timestamp")),
                    raw_text,
                ),
            )
            connection.execute(
                """
                INSERT INTO askeva_contacts (provider_id, phone, name)
                VALUES (?, ?, ?)
                ON CONFLICT(provider_id) DO UPDATE SET
                    name=COALESCE(NULLIF(excluded.name, ''), name),
                    updated_at=CURRENT_TIMESTAMP
                """,
                (phone, phone, name),
            )


def save_sent_template(recipient: str, template_name: str, response: Any):
    try:
        message_id = str(response["messages"][0]["id"])
    except (KeyError, IndexError, TypeError):
        message_id = f"local-{uuid.uuid4()}"
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """
            INSERT OR IGNORE INTO askeva_messages
            (provider_id, contact_provider_id, direction, message_type, body, status)
            VALUES (?, ?, 'outbound', 'template', ?, 'sent to AskEva')
            """,
            (message_id, recipient, f"Template: {template_name}"),
        )


@app.get("/")
def index():
    return FileResponse(ROOT / "index.html")


@app.get("/api/status")
def status():
    return {
        "status": "connected" if configured() else "not_configured",
        "platform": "Twilio WhatsApp",
        "stages": 16,
    }


@app.get("/api/askeva/status")
def askeva_status():
    return {
        "status": "configured" if askeva_configured() else "not_configured",
        "provider": "AskEva",
        "configured": askeva_configured(),
        "webhook": "/api/askeva/webhook",
        "webhook_url": ASKEVA_WEBHOOK_URL or None,
        "webhook_secret_configured": bool(ASKEVA_WEBHOOK_SECRET),
        "send_api_documented": True,
        "send_api_configured": bool(ASKEVA_API_TOKEN),
        "send_url": ASKEVA_SEND_URL,
        "message": (
            "AskEva webhook is configured."
            if ASKEVA_WEBHOOK_SECRET
            else (
                "AskEva template send API is configured."
                if ASKEVA_API_TOKEN
                else "AskEva send documentation is available, but ASKEVA_API_TOKEN is not configured."
            )
        ),
    }


@app.post("/api/askeva/send-template")
def send_askeva_template(req: AskEvaTemplateSendRequest):
    if not ASKEVA_API_TOKEN:
        raise HTTPException(
            status_code=503,
            detail="ASKEVA_API_TOKEN is not configured",
        )

    recipient = req.to.strip().replace("+", "").replace(" ", "")
    if not recipient.isdigit():
        raise HTTPException(
            status_code=400, detail="Recipient must contain digits and country code"
        )

    payload: dict[str, Any] = {
        "to": recipient,
        "type": "template",
        "template": {
            "language": {
                "policy": req.language_policy,
                "code": req.language_code,
            },
            "name": req.template_name,
        },
    }
    if req.components:
        payload["template"]["components"] = req.components

    url = f"{ASKEVA_SEND_URL}?{urlencode({'token': ASKEVA_API_TOKEN})}"
    request = UrlRequest(url, data=json.dumps(payload).encode("utf-8"), method="POST")
    request.add_header("Content-Type", "application/json")
    try:
        with urlopen(request, timeout=30) as response:
            body = response.read().decode("utf-8")
            result = json.loads(body) if body else {"status": "sent"}
        save_sent_template(recipient, req.template_name, result)
        return result
    except HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        raise HTTPException(
            status_code=502,
            detail=f"AskEva send failed ({exc.code}): {error_body}",
        ) from exc
    except (URLError, OSError) as exc:
        raise HTTPException(status_code=502, detail=f"AskEva send failed: {exc}") from exc


@app.post("/api/askeva/webhook")
async def askeva_webhook(request: Request):
    raw_body = await request.body()
    if not ASKEVA_WEBHOOK_SECRET:
        raise HTTPException(status_code=503, detail="ASKEVA_WEBHOOK_SECRET is not configured")
    token = request.headers.get("X-Webhook-Token", "")
    if not hmac.compare_digest(token.encode(), ASKEVA_WEBHOOK_SECRET.encode()):
        raise HTTPException(status_code=401, detail="Invalid webhook token")
    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=400, detail="AskEva webhook must contain valid JSON"
        ) from exc
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="AskEva webhook must be a JSON object")
    store_askeva_event(payload, raw_body)
    return {"received": True}


def capture_askeva_event(request: Request, kind: str, raw_body: bytes):
    sensitive_headers = {"authorization", "cookie", "x-webhook-token"}
    headers = {
        key: ("<redacted>" if key.lower() in sensitive_headers else value)
        for key, value in request.headers.items()
    }
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """
            INSERT INTO askeva_events_raw
            (kind, headers, body_json, signature_ok)
            VALUES (?, ?, ?, 1)
            """,
            (kind, json.dumps(headers), raw_body.decode("utf-8", errors="replace")),
        )


def validate_capture_secret(path_secret: str):
    if not ASKEVA_WEBHOOK_SECRET:
        raise HTTPException(status_code=503, detail="ASKEVA_WEBHOOK_SECRET is not configured")
    if not hmac.compare_digest(path_secret.encode(), ASKEVA_WEBHOOK_SECRET.encode()):
        raise HTTPException(status_code=401, detail="Invalid webhook secret")


@app.post("/webhooks/askeva/messages/{path_secret}")
async def capture_askeva_messages(request: Request, path_secret: str):
    validate_capture_secret(path_secret)
    capture_askeva_event(request, "message", await request.body())
    return {"received": True}


@app.post("/webhooks/askeva/reports/{path_secret}")
async def capture_askeva_reports(request: Request, path_secret: str):
    validate_capture_secret(path_secret)
    capture_askeva_event(request, "report", await request.body())
    return {"received": True}


@app.get("/api/askeva/messages")
def askeva_messages():
    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT m.provider_id, m.contact_provider_id AS phone, c.name, m.direction,
                   m.message_type, m.body AS text, m.status,
                   COALESCE(m.provider_timestamp, m.received_at) AS received_at
            FROM askeva_messages m
            LEFT JOIN askeva_contacts c ON c.provider_id = m.contact_provider_id
            ORDER BY COALESCE(m.provider_timestamp, m.received_at) DESC
            LIMIT 500
            """
        ).fetchall()
        return {"messages": [dict(row) for row in rows]}


@app.get("/api/askeva/leads")
def askeva_leads():
    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT provider_id, contact_provider_id, phone, name, stage, status, source,
                   tags, assigned_agent, updated_at
            FROM askeva_leads
            ORDER BY updated_at DESC LIMIT 500
            """
        ).fetchall()
        return {"leads": [dict(row) for row in rows]}


@app.get("/api/whatsapp/twilio/status")
@app.get("/api/whatsapp/status")
def twilio_status():
    return {
        "status": "connected" if configured() else "not_configured",
        "provider": "Twilio",
        "configured": configured(),
        "from": WHATSAPP_FROM,
        "message": (
            "Twilio WhatsApp credentials are configured."
            if configured()
            else "Configure TWILIO_ACCOUNT_SID, TWILIO_API_KEY_SID and TWILIO_API_KEY_SECRET."
        ),
    }


@app.get("/api/whatsapp/messages")
def messages():
    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT sid, direction, phone, name, body, status, received_at
            FROM whatsapp_messages
            ORDER BY received_at DESC LIMIT 500
            """
        ).fetchall()
        return {
            "messages": [
                {
                    "id": row["sid"],
                    "direction": row["direction"],
                    "phone": row["phone"],
                    "name": row["name"],
                    "message_type": "text",
                    "text": row["body"],
                    "status": row["status"],
                    "received_at": row["received_at"],
                }
                for row in rows
            ]
        }


@app.post("/api/whatsapp/send")
@app.post("/api/whatsapp/twilio/send")
def send_message(req: SendRequest):
    recipient = req.to if req.to.startswith("whatsapp:") else f"whatsapp:{req.to}"
    try:
        message = twilio_client().messages.create(
            from_=WHATSAPP_FROM,
            to=recipient,
            body=req.body,
        )
    except Exception as exc:
        if isinstance(exc, HTTPException):
            raise
        raise HTTPException(status_code=502, detail=f"Twilio send failed: {exc}") from exc
    save_message(
        message.sid,
        "outbound",
        recipient.replace("whatsapp:", ""),
        body=req.body,
        status=message.status,
    )
    return {"sid": message.sid, "status": message.status}


@app.post("/api/whatsapp/webhook")
async def incoming(
    From: str = Form(...),
    Body: str = Form(""),
    ProfileName: str = Form(""),
    MessageSid: str = Form(""),
):
    phone = From.replace("whatsapp:", "")
    save_message(MessageSid or f"in-{phone}", "inbound", phone, ProfileName, Body)
    twiml = (
        "<Response><Message>"
        "Thanks for contacting CareFlow! A coordinator will reach out shortly."
        "</Message></Response>"
    )
    return Response(content=twiml, media_type="application/xml")


@app.post("/api/whatsapp/status")
async def delivery_status(
    MessageSid: str = Form(...),
    MessageStatus: str = Form(...),
):
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            "UPDATE whatsapp_messages SET status = ? WHERE sid = ?",
            (MessageStatus, MessageSid),
        )
    return Response(status_code=204)


@app.get("/app.js")
def app_js():
    return FileResponse(ROOT / "app.js")


@app.get("/styles.css")
def styles_css():
    return FileResponse(ROOT / "styles.css")
