# Delivery plan

All stages are planned. Record automated results separately from live verification.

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

Complete the admin UI, audit log and backup/restore runbook. Verify persistent state after Compose restart, private access, redaction and recovery of uncertain writes. Keep portal integrations separate.
