# Working on grocy-ica

Read README.md, SPECIFICATION.md, ARCHITECTURE.md and ROADMAP.md before changing code. Follow the requested milestone scope. Keep changes reviewable and update the status, commands and acceptance evidence with each delivery.

## Implementation rules

- Use Python, typed boundaries, FastAPI and SQLite migrations. Keep parsing, unit conversion and forecasting independent of network clients. Provide Swedish admin labels and English developer documentation.
- Use integer öre for monetary totals, Decimal for quantities and explicit unit conversions. Preserve the source amount. Never infer kilograms from a count of variable-weight products.
- Separate historical imports from live receipts in both storage and application logic. An export is never proof of purchase. Never implement checkout or payment.
- Use read-only IMAP with TLS verification and non-marking fetches. Treat mail as untrusted input. Never execute embedded content, follow email links or render raw HTML.
- Keep secrets, session files, raw mail, identifiers and local databases out of Git, logs and CI artifacts. Generate fictional MIME examples in tests. No real account access in automated tests.
- Disable external writes by default. Support previews and explicit approval. Never blindly retry an uncertain remote write. Reconcile or mark it for review.
- Support Home Assistant OS as the primary frontend. Keep the general family portal and Mealie outside the bridge. No external AI dependency.

## Delivery

Use a feature branch and a pull request. Never force-push or merge automatically. Run unit and integration tests against temporary databases and fake adapters. For M1 add reproducible setup, pytest and Compose commands to README and run what the environment supports. Report exact commands, failures and untested integrations. Do not claim a live test based on fixtures. Keep unrelated work intact.
