# Architecture proposal

Use a modular Python application with one SQLite database on a persistent local volume. Serve FastAPI and a small authenticated admin UI. Use one import worker with a database lease. Start with a CLI using the same application services. Docker Compose should work in Portainer without a separate broker.

## Data flow

1. Read-only IMAP adapter → MIME parser → normalized order revision → reconciliation → purchase history.
2. History + mapped products + Grocy snapshot → forecast → approved proposals → Grocy shopping list.
3. Grocy open lines → export preview → ICA list adapter or Handla cart adapter.
4. Confirmed live receipt → unit conversion → purchase operation → Grocy reconciliation.

The historical importer has no stock writer. Preview code cannot invoke a write adapter. A live import starts at an explicit cutover. Reject older orders and previously historical orders in the stock service even after restart.

## Storage and invariants

| Record | Key and purpose |
| --- | --- |
| mailbox_cursor | Account alias, folder, UIDVALIDITY and last durably processed UID. Re-scan on validity change. |
| message | Unique mailbox identity plus UID. Content digest catches copies. Store parsing outcome, not raw MIME by default. |
| orders | Unique retailer, store and order reference. Track origin and active revision. Missing references require review. |
| revisions, lines | Immutable normalized content digest per order, status, date, totals, line ordinal, item name, quantity, unit, prices and discounts. Preserve duplicate product lines. |
| mappings | Store variant and approved aliases → Grocy product, stock unit, conversion and preference. Version conversion changes. |
| suggestions | Product, cutoff, model, input snapshot, predicted quantity and feedback. Keep estimates separate from Grocy. |
| operations | Unique intent per order line or approved export delta and destination. Store pending, applied, uncertain, failed or reversed plus remote reference. |

Commit order revisions and import outcomes atomically before advancing the cursor. A correction supersedes the earlier statistical version. Flag already posted corrections for difference review. Persist intent before network writes. On timeout read remote state or stop for review. A local unique key alone cannot guarantee exactly-once remote delivery.

## Proposed API and operations

- GET /healthz returns basic readiness without credentials.
- POST /api/v1/imports previews or runs a bounded history import. GET /api/v1/imports/{id} returns status and exceptions.
- GET /api/v1/suggestions and GET /api/v1/prices expose the forecast and comparable unit costs.
- POST /api/v1/exports/preview and POST /api/v1/exports/{id}/apply bind approval to a snapshot. Reject stale or reused plans.
- POST /api/v1/receipts/{id}/confirm validates eligibility before queuing writes.

Use secrets mounted at runtime, private networking, redacted logs and encrypted transport. Keep ICA list and online sessions separate. Back up SQLite consistently before migrations and test restore. Validate the installed Grocy API and both ICA sessions with opt-in tests before enabling writes.

## Integration references

- [Grocy OpenAPI](https://github.com/grocy/grocy/blob/master/grocy.openapi.json)
- [ICA Handla store](https://handlaprivatkund.ica.se/stores/1004219)
- [Unofficial ICA CLI](https://github.com/mar-schmidt/ica-cli) for evaluation. Verify current behavior and license before reuse. A product URL number may differ from the cart identifier.

## Home Assistant deployment

The Dockerfile has separate ha and cli targets. Supervisor starts bridge.ha, reads /data/options.json and runs one Uvicorn process as UID 10001 with SQLite under /data/history. Only direct connections from the Supervisor Ingress proxy at 172.30.32.2 are accepted. Forwarded addresses are ignored. Relative requests retain the authenticated Ingress path. No host port, HA token or privileged mode is requested. The standalone admin retains Basic authentication and has no import endpoints enabled.

One process lock serializes manual imports. Preview uses a fresh in-memory database. Import scans again and commits per message, so a changing mailbox may differ from preview. One external HTTPS Grocy server can be checked via read-only product and quantity unit endpoints. No write adapters are wired. Future HACS traffic needs its own authenticated channel and authorization model. Do not relax the Ingress peer check to add it.

## Optional household endpoint

The exact /family/v1 path uses a separate bearer secret, disabled by default, within the isolated Supervisor network. The peer restriction for administrative Ingress routes remains in force. No host port is published. Do not expose this plaintext internal API on untrusted networks. Only aggregates and local list changes use the endpoint. Writes check the current demo mode and row version. The app does not synchronize this list to external accounts. The in-app demo uses local adapters and inventory tables. No receipt is inferred from an export or a historical import.
