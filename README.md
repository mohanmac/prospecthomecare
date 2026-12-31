# CareFlow: Home Care Operations Dashboard

A React frontend and FastAPI backend for the 16-step AskEva home-care lifecycle.

## Run locally

Requires Python 3.12 or newer (CI and Docker use 3.12).

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

```bash
cp env.example .env
```

```bash
uvicorn server:app --reload
```

Set `DASHBOARD_PASSWORD` in `.env` first, then open http://localhost:8000 and sign in (user `admin`).
Providers without credentials report "not configured". On Windows, activate with `.venv\\Scripts\\Activate.ps1` and use `Copy-Item`.

## Run with Docker (local development)

Create `.env` as above, then:

```bash
docker compose up --build
```

The app is at http://localhost:8000 and reloads when you edit the code. Data is saved in
`careflow.db` in the project folder. Stop any locally run `uvicorn` first so that only one
server writes to it.

To receive AskEva webhooks, start the Cloudflare tunnel too. This makes the app reachable from
the internet, behind its password:

```bash
docker compose --profile tunnel up --build -d
```

```bash
docker compose logs tunnel | grep trycloudflare.com
```

Put that address plus `/api/askeva/webhook` in AskEva. It changes whenever the tunnel is
restarted. Stop everything with:

```bash
docker compose --profile tunnel down
```

PostgreSQL also starts, but the app does not use it yet. This setup is not meant for production.

## Checks

The same three checks run in CI:

```bash
pytest
```

```bash
ruff check .
```

```bash
mypy app
```

## Layout

- `server.py`: the running backend (API and frontend files)
- `index.html`, `app.js`, `styles.css`: the frontend (React 18 and Babel from CDN, no build step)
- `app/`: scaffold for the future architecture, not yet used by `server.py`
- `docs/`: [architecture](docs/architecture.md) and
  [open AskEva questions](docs/askeva_open_questions.md)

## Security

- Every route needs the dashboard login, except the AskEva webhook, which needs the
  `X-Webhook-Token` header to equal `ASKEVA_WEBHOOK_SECRET`.
- The login is one shared password over HTTP Basic: use it only over HTTPS outside your machine.
- Twilio's webhooks are behind the login too (put the credentials in the webhook URL); Twilio's
  signature is not verified.
- `DAILY_SEND_CAP` and `KILL_SWITCH` are not enforced yet.

## AskEva integration

Connect AskEva only through its documented API, outgoing webhook or approved automation/export.
Do not use the AskEva login password in this application or automate the AskEva browser session.

Set `ASKEVA_API_TOKEN` (and optionally `ASKEVA_SEND_URL`) in `.env` to send templates. The token
is passed to AskEva as the `token` query parameter.

- `GET /api/askeva/status`
- `POST /api/askeva/send-template`
- `POST /api/askeva/webhook`
- `GET /api/askeva/messages`
- `GET /api/askeva/leads`

### Receiving messages

In AskEva, open the **Webhook Message Configurations** tab and set:

- Webhook URL: `https://<public-host>/api/askeva/webhook`
- Header Key: `X-Webhook-Token`
- Header Value: the same value as `ASKEVA_WEBHOOK_SECRET`

The WhatsApp Inbox shows received messages and templates sent from this app, refreshing every
five seconds. Messages sent from AskEva itself, delivery/read status and older history are not
shown. Template sending is confirmed to work; the message format follows AskEva's sample data.
Contact/lead read APIs are unverified.

## Twilio WhatsApp (optional)

An alternative provider, not the route for an AskEva-managed live number. Do not route the same
number through both unless AskEva and the provider confirm it is supported.

Set `TWILIO_ACCOUNT_SID`, `TWILIO_API_KEY_SID`, `TWILIO_API_KEY_SECRET` and
`TWILIO_WHATSAPP_FROM` in `.env`. Point the sender's inbound webhook at
`https://<public-host>/api/whatsapp/webhook`.

- `GET /api/whatsapp/status`
- `GET /api/whatsapp/messages`
- `POST /api/whatsapp/send`
- `POST /api/whatsapp/webhook`
- `POST /api/whatsapp/status`

Never commit `.env`.
