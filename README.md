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
| `/stockpulse/api/late-deliveries` | yes | open deliveries with a past scheduled date |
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
