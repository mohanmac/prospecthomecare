# AskEva integration open questions

The public AskEva documentation linked from this project is marketing/onboarding documentation
and does not contain an API reference. Do not treat community-package hints or this project
configuration as confirmed.

## Contract questions for AskEva support

1. Which plans/accounts include external API, webhook or export access?
2. What is the official API base URL and API specification/OpenAPI link?
3. What authentication is used (header name, key/token or OAuth), and how are tenants/WABAs identified?
4. Which endpoints exist for contacts, leads, conversations, message history/media and pagination?
5. Which updated-since cursor/filter and backfill/resync methods are supported?
6. What are the official inbound webhook verification and delivery event names?
7. What is the exact webhook payload and signature/HMAC format, if any?
8. Is there replay/redelivery behavior and an event/message ID for deduplication?
9. What are rate limits, messaging tiers and wallet-balance behavior?
10. Which template categories, languages, variables and send types are supported?
11. How are template send errors (especially insufficient balance) represented?
12. Which tags/attributes/stages can be updated externally?
13. Is Google Sheet/CRM export available, and what is its synchronization delay/schema?
14. Is sandbox/test WABA access available?

## Known but unverified hints

The following details come only from an unofficial community package and must not be used
without written AskEva confirmation:

- Send base hinted as `https://backend.askeva.io/v1/message/send-message`.
- Token-based authentication may exist; exact header name and format are unknown.
- Webhooks may follow a Meta/WhatsApp verification and message/status pattern.
- Send payload hints include text, variables, media, carousel and authentication recipients.

All HTTP adapter configuration remains assumptions until confirmed.
