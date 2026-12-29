"""Add sample data to look at in the browser. Safe to run twice. Usage: python scripts/seed.py"""
from odoo_client import Odoo

odoo = Odoo()
if odoo.call("product.product", "search", [("name", "=", "Sample: Widget")]):
    print("sample data is already there")
else:
    widget = odoo.product("Sample: Widget", on_hand=3, minimum=10)
    odoo.product("Sample: Gadget", on_hand=50, minimum=10)
    odoo.product("Sample: Cable", on_hand=0, minimum=25)
    odoo.delivery(widget, "2020-01-15 09:00:00")
    print("added 3 products and 1 late delivery")
