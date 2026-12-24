import os
import sqlite3
import json
import hmac
import hashlib
from urllib.parse import urljoin
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from typing import Any
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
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
ASKEVA_CONTACTS_URL = os.getenv("ASKEVA_CONTACTS_URL", "")
ASKEVA_CONVERSATIONS_URL = os.getenv("ASKEVA_CONVERSATIONS_URL", "")
ASKEVA_MESSAGES_URL = os.getenv("ASKEVA_MESSAGES_URL", "")
ASKEVA_LEADS_URL = os.getenv("ASKEVA_LEADS_URL", "")

app = FastAPI(title="CareFlow")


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
            current_columns = {row[1] for row in connection.execute("PRAGMA table_info(whatsapp_messages_legacy)")}
            if {"id", "direction", "phone", "name", "text", "status", "received_at"} <= current_columns:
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
        raise HTTPException(status_code=503, detail="Twilio WhatsApp credentials are not configured")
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


def nested_items(value: Any):
    if isinstance(value, dict):
        for key, item in value.items():
            yield str(key), item
            yield from nested_items(item)
    elif isinstance(value, list):
        for item in value:
            yield from nested_items(item)


def find_value(payload: Any, names):
    wanted = {name.lower() for name in names}
    for key, value in nested_items(payload):
        if key.lower() in wanted and not isinstance(value, (dict, list)):
            return str(value)
    return ""


def askeva_configured():
    return bool(
        ASKEVA_API_BASE_URL
        or ASKEVA_CONTACTS_URL
        or ASKEVA_CONVERSATIONS_URL
        or ASKEVA_MESSAGES_URL
        or ASKEVA_LEADS_URL
    )


def verify_askeva_signature(raw_body: bytes, headers) -> bool:
    if not ASKEVA_WEBHOOK_SECRET:
        return True
    signature = (
        headers.get("X-Askeva-Signature")
        or headers.get("X-Webhook-Signature")
        or headers.get("X-Hub-Signature-256")
        or ""
    )
    if signature.lower().startswith("sha256="):
        signature = signature.split("=", 1)[1]
    expected = hmac.new(
        ASKEVA_WEBHOOK_SECRET.encode("utf-8"), raw_body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def store_askeva_event(payload: Any, raw_body: bytes):
    event_id = find_value(payload, ["event_id", "eventId", "id", "message_id", "messageId"])
    event_type = find_value(payload, ["event_type", "eventType", "type"])
    raw_text = raw_body.decode("utf-8", errors="replace")
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """
            INSERT OR IGNORE INTO askeva_events
            (provider_event_id, event_type, payload)
            VALUES (?, ?, ?)
            """,
            (event_id or None, event_type, raw_text),
        )

        phone = find_value(payload, ["phone", "wa_id", "waId", "from", "mobile", "phone_number"])
        name = find_value(payload, ["name", "profile_name", "customer_name", "contact_name"])
        provider_id = find_value(payload, ["contact_id", "contactId", "conversation_id", "conversationId", "lead_id", "leadId"])
        body = find_value(payload, ["body", "text", "message", "content"])
        direction = find_value(payload, ["direction", "from_type", "sender_type"]).lower()
        status = find_value(payload, ["status", "delivery_status"])
        timestamp = find_value(payload, ["timestamp", "created_at", "updated_at", "time"])

        if provider_id and (body or phone or name):
            conversation_id = find_value(payload, ["conversation_id", "conversationId"])
            message_id = find_value(payload, ["message_id", "messageId"]) or event_id
            if message_id and body:
                connection.execute(
                    """
                    INSERT OR REPLACE INTO askeva_messages
                    (provider_id, conversation_provider_id, contact_provider_id, direction,
                     message_type, body, status, provider_timestamp, raw_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        message_id,
                        conversation_id,
                        provider_id,
                        direction,
                        find_value(payload, ["message_type", "type"]) or "text",
                        body,
                        status,
                        timestamp,
                        raw_text,
                    ),
                )

        if phone or name or provider_id:
            contact_id = provider_id or f"phone:{phone}"
            connection.execute(
                """
                INSERT INTO askeva_contacts (provider_id, phone, name, raw_json)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(provider_id) DO UPDATE SET
                    phone=excluded.phone,
                    name=excluded.name,
                    raw_json=excluded.raw_json,
                    updated_at=CURRENT_TIMESTAMP
                """,
                (contact_id, phone, name, raw_text),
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
        "send_api_documented": True,
        "send_api_configured": bool(ASKEVA_API_TOKEN),
        "send_url": ASKEVA_SEND_URL,
        "message": (
            "AskEva template send API is configured."
            if ASKEVA_API_TOKEN
            else "AskEva send documentation is available, but ASKEVA_API_TOKEN is not configured."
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
        raise HTTPException(status_code=400, detail="Recipient must contain digits and country code")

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

    from urllib.parse import urlencode

    url = f"{ASKEVA_SEND_URL}?{urlencode({'token': ASKEVA_API_TOKEN})}"
    request = Request(url, data=json.dumps(payload).encode("utf-8"), method="POST")
    request.add_header("Content-Type", "application/json")
    try:
        with urlopen(request, timeout=30) as response:
            body = response.read().decode("utf-8")
            return json.loads(body) if body else {"status": "sent"}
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
    if not verify_askeva_signature(raw_body, request.headers):
        raise HTTPException(status_code=401, detail="Invalid AskEva webhook signature")
    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail="AskEva webhook must contain valid JSON") from exc
    store_askeva_event(payload, raw_body)
    return {"received": True}


@app.get("/api/askeva/messages")
def askeva_messages():
    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT provider_id, conversation_provider_id, contact_provider_id, direction,
                   message_type, body, status, provider_timestamp, received_at
            FROM askeva_messages
            ORDER BY COALESCE(provider_timestamp, received_at) DESC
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
    save_message(message.sid, "outbound", recipient.replace("whatsapp:", ""), body=req.body, status=message.status)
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


app.mount("/", StaticFiles(directory=str(ROOT), html=True), name="static")
