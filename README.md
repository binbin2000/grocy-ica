# grocy-ica

A self-hosted bridge between Grocy and ICA Sweden. Plan the next shop from past purchases, choose an ICA shopping list or a Handla Online cart, and reconcile received goods with Grocy.

**Status — design only.** No application, credentials or live connections are included. The first release targets a read-only historical import. See [milestones](ROADMAP.md) for what counts as working.

## Intended workflow

1. Import a calendar year of ICA Online mail into local purchase history. Review missing, ambiguous or corrected orders. Historical orders never increase current stock.
2. Connect store items to Grocy products and units. Review estimated weekly demand and edit the proposed shopping list.
3. Choose a destination on every export. Preview the changes, confirm additions, then check out personally in ICA if shopping online.
4. Review the picked items after collection. Post confirmed purchases once and close only matching, fulfilled shopping lines.

## Development

Start with [the first milestone](ROADMAP.md#m1--read-only-history). Read [requirements](SPECIFICATION.md), [architecture](ARCHITECTURE.md) and [contributor instructions](AGENTS.md). Planned stack: Python, FastAPI, SQLite and Docker Compose for Portainer. Use synthetic mail for development.

ICA connections are unofficial and require separate validation. The project is independent of ICA and Grocy. A family portal, Mealie and Home Assistant are outside this repository's initial scope.
