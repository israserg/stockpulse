# stockpulse

A small Odoo 19 module on top of Inventory: a Stock Health page (low stock, late deliveries) with JSON endpoints.
Odoo itself is not copied here; it comes from the official image pinned in `Dockerfile`.

## Run (local development)

    docker compose up -d --build --wait
    python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
    .venv/bin/python scripts/seed.py        # sample data

Open http://localhost:8069 (login `admin`, password `admin`), then Inventory > Stock Health.

| Endpoint | Login | Returns |
|---|---|---|
| `/stockpulse/version` | no | installed module version |
| `/stockpulse/api/low-stock` | yes | products below the minimum of their reordering rule |
| `/stockpulse/api/late-deliveries` | yes | open deliveries with a past scheduled date, with `days_overdue` (full 24h periods) |
| `/stockpulse/health` | yes | both, as a page |

## Test

    .venv/bin/python -m pytest

The tests run over HTTP against the running app (`BASE_URL`, default `http://127.0.0.1:8069`).
They leave their records in the database, named `Test <id>`.

Or against a throwaway copy of the app, built from this folder and removed afterwards (what the pipeline does):

    .venv/bin/python scripts/test_local.py

## After a code change

    docker compose restart odoo      # upgrades the module on start

Raise `version` in `addons/stockpulse/__manifest__.py` with every change.

## Stop or reset

    docker compose stop              # keep the data
    docker compose down -v           # delete the database

## CI and release
- `tests` runs on every pull request: the same `scripts/test_local.py` on a GitHub-hosted runner.
- `claude-review` reviews every pull request with Claude, approves or requests changes, and turns on auto-merge.
  The branch ruleset on `main` (one approval, `tests` green) decides when GitHub merges. Secrets:
  `CLAUDE_CODE_OAUTH_TOKEN`, `REVIEW_APP_ID`, `REVIEW_APP_PRIVATE_KEY`; the review app must be installed here.
- `release` runs on every push to `main`: builds the image, installs the module from it on an empty database, and
  publishes `ghcr.io/israserg/stockpulse:<manifest version>`. A published version is never overwritten.
- With the secrets `REVIEW_APP_ID` and `REVIEW_APP_PRIVATE_KEY` it also opens a pull request in `onprem-k3s-training`
  that moves the image pin in `11-fleet-stockpulse/deploy/fleet.yaml`, once that file exists.

