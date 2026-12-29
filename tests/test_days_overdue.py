"""Black-box tests for the days_overdue field of late deliveries."""
import re
import uuid
from datetime import datetime, timedelta, timezone

FORMAT = "%Y-%m-%d %H:%M:%S"


def ago(**delta):
    return (datetime.now(timezone.utc) - timedelta(**delta)).strftime(FORMAT)


def make(odoo, product, scheduled):
    picking = odoo.delivery(product, scheduled)
    return odoo.call("stock.picking", "read", [picking], ["name"])[0]["name"]


def row_for(odoo, reference):
    rows = odoo.get("/stockpulse/api/late-deliveries").json()
    found = [row for row in rows if row["reference"] == reference]
    assert len(found) == 1
    return found[0]


def new_product(odoo):
    return odoo.product(f"Test {uuid.uuid4().hex[:8]}", on_hand=10, minimum=0)


def test_days_overdue_counts_full_days(odoo):
    product = new_product(odoo)
    three = make(odoo, product, ago(days=3, hours=1))
    one = make(odoo, product, ago(hours=25))
    zero = make(odoo, product, ago(hours=2))
    for reference, expected in ((three, 3), (one, 1), (zero, 0)):
        row = row_for(odoo, reference)
        assert "days_overdue" in row
        assert isinstance(row["days_overdue"], int)
        assert row["days_overdue"] == expected


def test_existing_fields_unchanged(odoo):
    product = new_product(odoo)
    scheduled = ago(hours=25)
    reference = make(odoo, product, scheduled)
    future = make(odoo, product, "2099-01-01 10:00:00")
    row = row_for(odoo, reference)
    assert row["days_overdue"] == 1
    assert row["reference"] == reference
    assert "contact" in row and "state" in row
    assert row["scheduled"] == scheduled
    rows = odoo.get("/stockpulse/api/late-deliveries").json()
    assert not any(r["reference"] == future for r in rows)


def test_health_page_shows_days_overdue(odoo):
    product = new_product(odoo)
    scheduled = ago(days=5, hours=1)
    reference = make(odoo, product, scheduled)
    text = odoo.get("/stockpulse/health").text
    assert "Days overdue" in text
    match = re.search(rf"<tr>(?:(?!</tr>).)*?{re.escape(reference)}.*?</tr>", text, re.S)
    assert match
    assert re.search(rf"{re.escape(scheduled)}</td>\s*<td>5</td>", match.group(0))
