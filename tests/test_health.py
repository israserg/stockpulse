"""Black-box tests against a running app (BASE_URL). Each test creates its own uniquely named data."""
import uuid

import requests


def name():
    return f"Test {uuid.uuid4().hex[:8]}"


def test_version(base_url):
    reply = requests.get(f"{base_url}/stockpulse/version", timeout=30)
    assert reply.status_code == 200
    assert reply.json()["version"].startswith("19.0.")


def test_api_needs_login(base_url):
    reply = requests.get(f"{base_url}/stockpulse/api/low-stock", timeout=30, allow_redirects=False)
    assert reply.status_code != 200


def test_low_stock_lists_only_products_below_minimum(odoo):
    short, enough = name(), name()
    odoo.product(short, on_hand=2, minimum=5)
    odoo.product(enough, on_hand=5, minimum=5)
    rows = {row["product"]: row for row in odoo.get("/stockpulse/api/low-stock").json()}
    assert rows[short]["shortage"] == 3
    assert enough not in rows


def test_late_deliveries_lists_only_past_dates(odoo):
    product = odoo.product(name(), on_hand=10, minimum=0)
    late = odoo.delivery(product, "2020-01-01 10:00:00")
    future = odoo.delivery(product, "2099-01-01 10:00:00")
    names = {p["id"]: p["name"] for p in odoo.call("stock.picking", "read", [late, future], ["name"])}
    listed = [row["reference"] for row in odoo.get("/stockpulse/api/late-deliveries").json()]
    assert names[late] in listed
    assert names[future] not in listed


def test_health_page(odoo):
    reply = odoo.get("/stockpulse/health")
    assert reply.status_code == 200
    assert "Low stock" in reply.text and "Late deliveries" in reply.text
