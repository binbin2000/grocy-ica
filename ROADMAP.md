Beta 3 — offline Supervisor demo. Synthetic product mapping, isolated persistence, disabled remote clients and mode changes covered by tests/test_ha.py.

Beta 2 — verified synthetic hierarchy, EAN mapping, aliases, price conversion and demo cleanup. Production Grocy and ICA formats remain unverified.

Beta channel — local Supervisor build and GHCR mirror. Synthetic test sequence in tests/test_ha.py covers receipt, replay, correction and review. HA OS hardware verification pending.

# Delivery plan

**Synthetic verification only.** Run python -m pytest -q. No live integration has been validated.

- M1 CLI and migration implemented for fictional receipts. Real layouts, bounded downloads and a worker lease remain open. Corrections follow ingestion order.
- M2 versioned aliases, explicit factors, mock-tested Grocy reads and price reports implemented. Barcode review, preference and creation workflows remain open.
- M3 three modes, chronological backtest and feedback functions implemented. Callers must supply coverage and disjoint incoming and listed amounts. Scheduling, seasonality and integration with Grocy remain open.
- M4 separate live staging, cutoff and intent tracking tested with fakes. Requires trusted reconciled input. Live intake, reversal, correction resolution and shopping line closure remain open.
- M5 simulated list and cart deltas only. Real adapters, sessions, split selection UI and availability validation against ICA remain open.
- M6 read-only Swedish console, backup CLI and recovery notes implemented. Write endpoints, full audit and operator workflows remain open.

## M1 — Read-only history

Build a runnable Python CLI, SQLite migrations, read-only IMAP adapter and offline MIME import. Provide preview, year or date range, local history import, summary, documented configuration example, Compose and offline CI. Do not depend on a live mailbox. Use fictional messages until a real format can be validated locally.

Acceptance tests

- Parse HTML and plain text alternatives once. Handle Swedish dates, decimal commas, nonbreaking spaces, discounts, fees and vouchers. Reconcile the worked example in SPECIFICATION.md.
- Reimport a copied message with a different UID and resume after interruption without double counting. Keep two legitimate identical lines. Handle UIDVALIDITY changes.
- A confirmation followed by picking notice and final receipt yields one effective order. A corrected receipt replaces its statistical contribution. Unknown layouts are reported without stopping the batch.
- Test the year boundary in Stockholm. Preview persists no purchases or cursor changes. Neither preview nor import changes mailbox flags, Grocy or ICA.
- Run tests on a clean database and after restart. Document how to compare totals locally with one real message without committing it.

## M2 — Product mapping and prices

Add authenticated admin/API access, Grocy read adapter and mapping review. Two different milk pack sizes map to the same litre-based product. Unknown variants require review. Compare net prices per unit, excluding order fees.

## M3 — Forecast and shopping proposals

Implement the three stock modes and review controls. Reproduce the seven-pack and five-pack examples. Backtest chronologically using only data available at each cutoff. Report quantity error per product and missed purchase weeks against a simple trailing-average baseline. Retrying approval must not duplicate Grocy lines.

## M4 — Live receipts

Add a separate live cutover, confirmation and optional automatic posting. Test partial receipt, substitution, correction, missing dates and crash after remote success. Historical orders remain ineligible. Verify stock and price units against a disposable Grocy instance.

## M5 — ICA destinations

Implement shopping list first, then online cart. Test separate login expiry, unknown IDs, out-of-stock products, existing lines, repeated exports, stale previews and manual additions. Demonstrate both destinations with fake clients. Record a separately authorized live smoke test for each before claiming compatibility. No checkout.

## M6 — Deployment and recovery

Complete the admin UI, audit log and backup/restore runbook. Verify persistent state after Compose restart, private access, redaction and recovery of uncertain writes. Keep the general family dashboard separate.

## Family Hub delivery phases

These phases describe deployment and user experience. The M1–M6 acceptance criteria above still apply.

1. Supervisor app, Ingress, GHCR and independent Compose. Implemented for synthetic tests. Release, HA OS installation and restore validation pending.
2. HACS integration with authenticated sensors, actions and events.
3. Shared Grocy shopping list and Swedish Lovelace cards.
4. ICA list and cart approval, receipt review and inventory reconciliation.
5. External Mealie meal planning and ingredient calculation.
6. Separate Family Hub dashboard for calendars, chores and reminders.
7. Personal views, spending reports and opt-in notifications.

Beta 4 adds a Home Assistant custom component, local shared list and simulated exports. Family Hub templates and Mealie preview are delivered separately. Live validation remains open. Never enable checkout or automatic payment.
