"""Black-box tests for the reserved and available figures of low-stock rows."""
import re
import uuid


def name():
    return f"Test {uuid.uuid4().hex[:8]}"


def row_for(odoo, product_name):
    rows = odoo.get("/stockpulse/api/low-stock").json()
    assert any(row["product"] == product_name for row in rows)
    return [row for row in rows if row["product"] == product_name][0]


def test_reserved_and_available_with_delivery(odoo):
    title = name()
    product = odoo.product(title, on_hand=3, minimum=5)
    odoo.delivery(product, "2098-01-01 10:00:00")
    row = row_for(odoo, title)
    assert row["on_hand"] == 3
    assert row["reserved"] == 1
    assert row["available"] == 2


def test_zero_reserved_without_delivery(odoo):
    title = name()
    odoo.product(title, on_hand=3, minimum=5)
    row = row_for(odoo, title)
    assert row["reserved"] == 0
    assert row["available"] == 3
    for key in ("reserved", "available"):
        assert isinstance(row[key], (int, float)) and not isinstance(row[key], bool)


def test_reserved_counts_sublocation(odoo):
    title = name()
    product = odoo.product(title, on_hand=0, minimum=5)
    warehouse = odoo.call("stock.warehouse", "search_read", [], ["lot_stock_id"], limit=1)[0]
    parent = warehouse["lot_stock_id"][0]
    child = odoo.call("stock.location", "create",
                      {"name": f"Sub {uuid.uuid4().hex[:6]}", "usage": "internal", "location_id": parent})
    quant = odoo.call("stock.quant", "create",
                      {"product_id": product, "location_id": child, "inventory_quantity": 3},
                      context={"inventory_mode": True})
    odoo.call("stock.quant", "action_apply_inventory", [quant])
    odoo.delivery(product, "2098-01-01 10:00:00")
    row = row_for(odoo, title)
    assert row["on_hand"] == 3
    assert row["reserved"] == 1
    assert row["available"] == 2


def test_health_page_shows_reserved_and_available(odoo):
    title = name()
    product = odoo.product(title, on_hand=7, minimum=9)
    odoo.delivery(product, "2098-01-01 10:00:00")
    text = odoo.get("/stockpulse/health").text
    assert title in text
    assert "Reserved" in text and "Available" in text
    rows = re.findall(r"<tr.*?</tr>", text, re.S)
    mine = [r for r in rows if title in r]
    assert mine
    cells = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<td.*?</td>", mine[0], re.S)]
    assert "1.0" in cells
    assert "6.0" in cells
