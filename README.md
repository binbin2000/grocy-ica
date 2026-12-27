# Home Assistant OS beta

Add `https://github.com/binbin2000/grocy-ica#beta` in the Home Assistant app store. Follow [the Swedish test guide](grocy-ica/DOCS.md). Grocy-ICA Beta builds on the host from the app directory. No registry login or configured accounts are required. The stable release instructions below concern the separate main channel.

For beta updates edit the root bridge sources, run `sh scripts/prepare-beta.sh`, increment the manifest prerelease number and update the changelog. Push to beta after review. CI checks the copied build context, tests the entrypoint and publishes amd64 and arm64 images at ghcr.io/binbin2000/grocy-ica-ha-beta with version, beta and SHA tags. Keep beta data separate from production.

# grocy-ica

A self-hosted bridge between Grocy and ICA Sweden. Plan the next shop from past purchases, choose an ICA shopping list or a Handla Online cart, and reconcile received goods with Grocy.

**Status — experimental.** M1 works with the synthetic layout below. M2–M6 are partial libraries and a read-only console. See [limitations](ROADMAP.md).

## Intended workflow

1. Import a calendar year of ICA Online mail into local purchase history. Review missing, ambiguous or corrected orders. Historical orders never increase current stock.
2. Connect store items to Grocy products and units. Review estimated weekly demand and edit the proposed shopping list.
3. Choose a destination on every export. Preview the changes, confirm additions, then check out personally in ICA if shopping online.
4. Review the picked items after collection. Post confirmed purchases once and close only matching, fulfilled shopping lines.

## Development

Start with [the first milestone](ROADMAP.md#m1--read-only-history). Read [requirements](SPECIFICATION.md), [architecture](ARCHITECTURE.md) and [contributor instructions](AGENTS.md). Stack: Python, FastAPI, SQLite and Docker Compose for Portainer. Use synthetic mail for development.

ICA connections are unofficial and require separate validation. The project is independent of ICA and Grocy. The general family dashboard and Mealie are separate projects.

### Local setup (Python 3.12 with Europe/Stockholm zone data)

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
mkdir -p receipts
python -c 'import runpy;open("receipts/example.eml","xb").write(runpy.run_path("tests/test_history.py")["mime"]())'
python -m bridge local receipts/example.eml --year 2025 --preview
python -m bridge local receipts/example.eml --year 2025
python -m bridge summary --year 2025 --provisional
```

Preview uses an empty in-memory database. Counts reflect the batch alone. Import summaries cover effective orders across stores in the selected inclusive purchase date range. Default is January 1 through today in Stockholm. Picking and confirmation estimates require --provisional. Monetary fields are integer öre. The fictional Kvitto body uses one row per field, including explicit zeroes if applicable.

```text
Order: EXAMPLE
Datum: 1 januari 2025
Vara: Mjölk 1,5 L | 2 | st | 30 kr | 10 kr
Avgift: 5 kr
Bonus: 15 kr
Totalt: 55 kr
Att betala: 40 kr
```

Each Vara has name, quantity, unit, price each and total line discount. For a future authorized local comparison, keep a single exported MIME file outside Git and run local with --preview and its purchase year. Check net 5000, fee 500, total 5500, bonus 1500 and due 4000 for the example, or compare the corresponding fields to the original. Unknown layouts require review. Never share raw mail. Add synthetic regression cases before reprocessing.

### Mailbox and containers

Supply IMAP_HOST (TLS port 993), IMAP_USER, IMAP_PASSWORD and IMAP_ALIAS (unique stable account label) through the process environment. Use a private secret manager. STORE defaults to 1004219. DATABASE defaults to history.sqlite locally. Example syntax for a future authorized deployment only

```sh
python -m bridge imap --folder INBOX --sender example@example.invalid --start 2025-01-01 --end 2025-12-31 --preview
```

Remove --preview to persist. Use --reprocess after parser changes. Run one importer at a time. Cursor is scoped by alias, folder, sender, store and date range. A changed range triggers a full scan, including read messages. Sender filtering is local after download. Use a small dedicated folder. No raw MIME is retained. Historical imports have no stock or shopping writer.

```sh
docker compose build
docker compose run --rm bridge local /mail/example.eml --year 2025
docker compose run --rm bridge summary --year 2025
# Set ADMIN_PASSWORD in the environment first
docker compose --profile admin up -d admin
```

Ensure UID 10001 can read the sample mount. Keep the console private on localhost port 8080, username admin. Require TLS for any proxy. Only healthz is public. Tests use synthetic inputs offline after installation. GitHub Actions also builds and smoke-tests the image. Successful pushes to main publish latest and sha-<full commit> at ghcr.io/binbin2000/grocy-ica. Tags starting with v publish the tag and SHA. The publish job needs packages write access via GITHUB_TOKEN.

### Recovery

Before upgrading, stop workers. Run python -m bridge backup /private/new.sqlite with DATABASE pointing to the existing database. For Compose use docker compose run --rm bridge backup /data/new.sqlite and copy the backup off the volume to encrypted storage. Restore to a fresh path with the same permissions, check PRAGMA integrity_check and compare summary totals before switching DATABASE. Keep the old copy until verified. A pending or uncertain operation may already have succeeded. Freeze writes, compare the remote transaction and quantities with the ledger and resolve discrepancies manually before resuming. Never delete an intent to retry it.

## Home Assistant OS (phase 1)

The experimental [Supervisor app](grocy-ica/DOCS.md) uses the same history services as Compose. Grocy stays on a separate server. The Swedish Ingress panel supports manual MIME and IMAP history previews, local persistence, reporting and an optional read-only Grocy connection check. No automatic import, HACS integration or family cards are enabled.

The app store reads repository.yaml and grocy-ica/config.yaml from the default branch. The current PR alone cannot install the app. A maintainer must release the matching version and ensure the GHCR package is accessible to Supervisor. The workflow builds the separate HA target for amd64 and arm64. A v0.1.0 release tag produces ghcr.io/binbin2000/grocy-ica-ha:0.1.0. Keep the manifest version in sync with release tags. Main builds also publish latest and commit tags. The standalone image retains its CLI entry point.

Local checks with fictional options

```sh
docker build --target ha -t grocy-ica-ha:test .
sh scripts/check-ha.sh
docker run --rm --network none -v "$PWD/tests:/app/tests:ro" --entrypoint python grocy-ica-ha:test -m pytest -q -p no:cacheprovider
```

The smoke check starts the actual app entrypoint, verifies direct HTTP access is rejected and checks storage as UID 10001. Tests simulate the trusted proxy and remote services. Supervisor installation, Ingress authentication in HA OS, ARM hardware and backup restoration in HA remain unverified.

### Beta 2 mapping rules

The synthetic Vara row accepts a sixth field containing a checksum-valid EAN-8 or EAN-13. Preserve leading zeros. Approval is manual, keyed by store and source unit plus either EAN or exact parsed alias. A new EAN never falls back to a text match. Products with active children are category headings. Aliases and conversions live in SQLite, independent of Grocy custom fields. Use HTTPS with a trusted certificate. Back up schema 2 before upgrading. See [the demo](grocy-ica/DOCS.md).

### Offline Supervisor demo

Enable demo_mode in the app options, save and restart. The default is off. Demo uses history.sqlite.demo with the existing schema, a fictional in-process product catalog and no mailbox access. The UI provides a built-in synthetic receipt. Switching back retains both databases independently. No demo records are promoted. See grocy-ica/DOCS.md for the test sequence.

### Beta 4 – Home Assistant companion integration

The app and component are separate installs. The app alone provides the local list and simulated shopping cycle. The optional component uses native sensor, button and todo entities. See [installation](INSTALL-HA.md). The component follows the HACS custom integration layout. The beta branch has not been published as a default-branch HACS release. Install from the supplied archive for now.

Run from the repository root with Python 3.12. The two HA smoke tests use a temporary configuration, simulated transport and Home Assistant Core 2024.12.5. They exercise config flow, registration, entity behavior, events and unloading. The normal pytest suite does not require Core.

```sh
python -m venv /tmp/haenv
/tmp/haenv/bin/pip install homeassistant==2024.12.5
PYTHONPATH=. /tmp/haenv/bin/python scripts/check_hass.py
PYTHONPATH=. /tmp/haenv/bin/python scripts/check_hass_load.py
```
