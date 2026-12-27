# Functional requirements

## Scope and defaults

One household, configurable Grocy instance and IMAP mailbox, ICA Sweden. Default online store 1004219 (Maxi ICA Stormarknad Göteborg), editable per installation. Swedish locale, SEK, Europe/Stockholm. The operator owns all data. A small local admin UI and versioned API serve this integration.

## Import and reconciliation

- Allow a year or date range, defaulting to January 1 through today. Use the purchase or collection date for reports, not the mailbox arrival date. Offer a folder and sender filter, a preview, an import summary and a resumable cursor. Include previously read mail.
- Parse MIME text and HTML, Swedish decimals, Unicode spaces, quantities, pack sizes, product names, discounts, fees, bonus payments and order references. Prefer one representation per message. Preserve unmapped rows. Never treat missing values as zero.
- Distinguish order confirmation, picking notice, final receipt, cancellation and correction. A subject such as “din beställning är snart redo för upphämtning” indicates a picking notice. Show it as provisional. Allow explicitly labelled provisional estimates when final receipts are missing. Never count multiple versions of one order together.
- Reconcile gross merchandise less discounts plus fees against totals before payment. Separate vouchers from item discounts. Example: 2 × 30 kr less 10 kr plus 5 kr fee gives 55 kr. A 15 kr voucher leaves 40 kr to pay. Merchandise history records 50 kr.
- Quarantine ambiguous totals, identifiers or formats. Record a reason and allow reprocessing. Retain the original version for audit. Historical imports, including subsequent replays in live mode, cannot post stock or close shopping lines.

## Products, stock and pricing

Map many ICA variants to one Grocy product. Keep store product identifiers, EAN when present, receipt aliases, pack factor, preferred variant and allowed substitutions. Prefer an approved mapping or verified barcode. Suggest text matches for review. Never select the first search result automatically. Preview creation of missing Grocy products.

For live orders, default to explicit receipt confirmation. Allow opt-in automatic posting only for final, reconciled, unambiguous purchases. Handle rejected substitutions and partial deliveries. Use Grocy stock units and the corresponding unit price. For two 1.5 L packs at 48 kr net, post 3 L at 16 kr/L when the stock unit is litres. Use confirmed dates or flag missing dates. Estimated dates are planning aids. Record remote transaction references for reconciliation and explicit reversal. Keep order fees separate. Show comparable net unit price history per product and store.

## Forecast and suggestions

Purchase history estimates replenishment, not observed consumption. Include zero-purchase weeks within known coverage. Flag incomplete coverage and short histories. For regular items compare recent 4, 8 and 12 week rates. For intermittent items estimate the median interval since replenishment. Suppress automatic proposals for sporadic items with insufficient evidence. Use seasonal patterns only with repeated seasons.

Target quantity = max(0, demand over the selected horizon + safety stock − available stock − confirmed incoming quantities). Round up to whole packs and deduct equivalent outstanding shopping quantities before adding new lines. Avoid counting any incoming line twice. Example: 12 L demand + 1.5 L buffer − 3 L available requires seven 1.5 L packs, or five additional packs if two are already listed.

Offer confirmed stock, separately estimated stock and interval-only modes per product. Unknown stock is not zero. Explain confidence, history window, last purchase and calculation. Allow accept, edit, skip and already-at-home feedback. Preserve manual corrections. Write approved proposals to Grocy only once.

## Export and administration

Choose ICA shopping list or Handla Online cart on every export of selected open Grocy lines. Support optional split by line. List entries may use text. Cart lines require verified store-specific identifiers, availability and pack size. Review unavailable items, alternatives and any transfer to the store list. Preserve unrelated entries, show the delta and recheck before applying. Never submit an order. Track each destination independently.

Admin views cover connection status, import exceptions, mappings, price trends, forecasts, previews, confirmations and operation history. Only offer undo where an attributable change can be safely reversed. Require authentication for admin data and actions.

## Home Assistant OS and Family Hub

Use Home Assistant OS as the primary household frontend. Keep Grocy external and authoritative for stock. Preserve independent Compose operation. The Supervisor app exposes an admin panel via Ingress with no public port. Manual test imports must distinguish preview from persistence. Show final historical purchases, merchandise cost and import exceptions without changing inventory. Keep credentials inside server-side options. Do not send secrets to dashboards.

A later integration will expose household-safe summaries and explicit actions to Home Assistant. Reserve administration, export approval and receipt confirmation for authorized operators. Family cards should support Swedish mobile and tablet views. Keep calendars, chores, personal views and Mealie orchestration in the separate Family Hub project.

Beta 4 provides a local shared shopping list for offline household testing. The integration may display aggregate costs and update that list. Each user must verify the mode before editing. ICA and Grocy writes remain unavailable. A simulated delivery requires separate explicit confirmation of received quantities. Shared dashboard templates and the optional meal calculator are maintained separately.
