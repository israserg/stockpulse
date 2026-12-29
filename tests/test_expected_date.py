"""Black-box tests for the expected receipt date of low-stock rows."""
import uuid


def name():
    return f"Test {uuid.uuid4().hex[:8]}"


def receipt(odoo, product, scheduled, state="confirmed"):
    """A one-unit receipt: 'draft' (not confirmed), 'confirmed' or 'cancel'. -> picking id"""
    kind = odoo.call("stock.picking.type", "search_read", [("code", "=", "incoming")],
                     ["default_location_dest_id"], limit=1)[0]
    destination = kind["default_location_dest_id"][0]
    supplier = odoo.call("stock.location", "search", [("usage", "=", "supplier")], limit=1)[0]
    picking = odoo.call("stock.picking", "create", {
        "picking_type_id": kind["id"], "location_id": supplier, "location_dest_id": destination,
        "scheduled_date": scheduled,
        "move_ids": [(0, 0, {"product_id": product, "product_uom_qty": 1,
                             "location_id": supplier, "location_dest_id": destination})],
    })
    if state != "draft":
        odoo.call("stock.picking", "action_confirm", [picking])
        odoo.call("stock.picking", "write", [picking], {"scheduled_date": scheduled})
        if state == "cancel":
            odoo.call("stock.picking", "action_cancel", [picking])
    return picking


def row_for(odoo, product_name):
    rows = odoo.get("/stockpulse/api/low-stock").json()
    found = [row for row in rows if row["product"] == product_name]
    assert found
    return found[0]


def test_expected_date_is_earliest_open_receipt(odoo):
    title = name()
    product = odoo.product(title, on_hand=0, minimum=5)
    receipt(odoo, product, "2098-05-01 10:00:00")
    receipt(odoo, product, "2098-03-01 10:00:00")
    assert row_for(odoo, title)["expected_date"] == "2098-03-01 10:00:00"


def test_expected_date_empty_without_receipt(odoo):
    title = name()
    odoo.product(title, on_hand=0, minimum=5)
    row = row_for(odoo, title)
    assert "expected_date" in row
    assert row.get("expected_date", None) in ("", None, False)


def test_expected_date_ignores_draft_cancelled_and_deliveries(odoo):
    title = name()
    product = odoo.product(title, on_hand=0, minimum=5)
    receipt(odoo, product, "2098-01-01 10:00:00", state="draft")
    receipt(odoo, product, "2098-01-02 10:00:00", state="cancel")
    odoo.delivery(product, "2098-01-03 10:00:00")
    receipt(odoo, product, "2098-07-01 10:00:00")
    assert row_for(odoo, title)["expected_date"] == "2098-07-01 10:00:00"


def test_health_page_shows_expected_date(odoo):
    title = name()
    product = odoo.product(title, on_hand=0, minimum=5)
    receipt(odoo, product, "2098-03-01 10:00:00")
    text = odoo.get("/stockpulse/health").text
    assert title in text
    assert "2098-03-01 10:00:00" in text
