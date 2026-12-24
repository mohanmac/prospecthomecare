# Home Care Operations Dashboard

A React frontend and Python standard-library backend for the 16-step AskEva home-care lifecycle.

## Run

Use Python 3:

```powershell
python server.py
```

Open `http://localhost:8000`.

The frontend uses React 18 from CDN. The Python server serves the application and provides `GET /api/status`.

## Twilio WhatsApp

The dashboard is a FastAPI application. Install dependencies and copy `env.example` to `.env`, then fill in new rotated Twilio credentials:

```powershell
python -m pip install -r requirements.txt
Copy-Item env.example .env
uvicorn server:app --host 0.0.0.0 --port 8000 --reload
```

Do not commit `.env` or paste credentials into chat.

Twilio is an optional alternative provider module, not the default route for an AskEva-managed live number.
Enable it only for a separate, explicitly approved number/provider architecture. Do not route the same
AskEva number through Twilio unless AskEva and the provider confirm supported ownership and routing.

Twilio routes:

- `POST /api/whatsapp/send`
- `POST /api/whatsapp/webhook`
- `POST /api/whatsapp/status`
- `GET /api/whatsapp/messages`
- `GET /api/whatsapp/twilio/status`

## AskEva official integration

AskEva should be connected only through its documented API, outgoing webhook or approved automation/export.
Do not use the AskEva login password in this application or automate the AskEva browser session.

The supplied AskEva API documentation confirms template send support:

- `POST https://backend.askeva.io/v1/message/send-message?token=<TOKEN>`
- `Content-Type: application/json`
- token is passed as the `token` query parameter
- recipient, template name, language and components are supplied in the JSON body

Configure `ASKEVA_API_TOKEN` and optionally `ASKEVA_SEND_URL` in `.env`. The send route is:

- `POST /api/askeva/send-template`

The provided documentation does not establish CRM/lead/contact read endpoints or an inbound/status webhook contract.
Those remain unverified.

Configure an AskEva-provided API base/export URLs, API key and webhook secret in `.env`. The generic webhook is:

- `POST /api/askeva/webhook`

CareFlow stores provider events and best-effort normalized messages/contacts locally. The payload adapter must be updated
for AskEva's actual documented field names and signed webhook format before production use.

## WhatsApp channel

The admin navigation includes a **WhatsApp Channel** page with a QR-linking option. It is an integration shell:

- `GET /api/whatsapp/channel-status` reports whether an official connector is configured.
- `POST /api/whatsapp/link-session` is reserved for AskEva's official QR/session API.

The server intentionally returns “not configured” until AskEva's official connector endpoint and credentials are integrated server-side. Do not use unofficial WhatsApp Web session scraping or put WhatsApp OTPs, session exports, or access credentials in the browser.

## Meta WhatsApp Cloud API

Set these environment variables before starting the server:

```powershell
$env:META_WHATSAPP_ACCESS_TOKEN="<Meta access token>"
$env:META_WHATSAPP_PHONE_NUMBER_ID="<WhatsApp phone number ID>"
$env:META_WHATSAPP_VERIFY_TOKEN="<your webhook verify token>"
$env:META_WHATSAPP_APP_SECRET="<Meta app secret>"
python server.py
```

Configure Meta's webhook callback to `https://<public-server>/api/whatsapp/webhook`, subscribe to messages, and use the same verify token for Meta and `META_WHATSAPP_VERIFY_TOKEN`.

The server provides:

- `GET /api/whatsapp/channel-status`
- `GET /api/whatsapp/messages`
- `GET|POST /api/whatsapp/webhook`
- `POST /api/whatsapp/send`

Meta Cloud API does not support QR-linking a regular personal WhatsApp account. The number must be eligible for WhatsApp Business Platform and registered through Meta or an approved provider.

## Twilio WhatsApp

Set these environment variables before starting the server:

```powershell
$env:TWILIO_ACCOUNT_SID="<Account SID>"
$env:TWILIO_AUTH_TOKEN="<Auth Token>"
$env:TWILIO_WHATSAPP_FROM="whatsapp:+<Twilio WhatsApp sender>"
$env:TWILIO_PUBLIC_WEBHOOK_URL="https://<public-host>/api/whatsapp/twilio/webhook"
python server.py
```

In Twilio, configure the WhatsApp sender's inbound message webhook to `TWILIO_PUBLIC_WEBHOOK_URL`. Use the WhatsApp Channel page for Twilio status and a test send. A Twilio sandbox sender requires joining instructions and opt-in; production senders require Twilio WhatsApp approval and an approved sender.
