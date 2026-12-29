"""Small HTTP client for a running Odoo, used by the tests and the sample data script."""
import os

import requests

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:8069").rstrip("/")


class Odoo:
    def __init__(self, login=os.environ.get("ODOO_LOGIN", "admin"), password=os.environ.get("ODOO_PASSWORD", "admin")):
        self.session = requests.Session()
        self.rpc("/web/session/authenticate", db=os.environ.get("ODOO_DB", "stockpulse"), login=login, password=password)

    def rpc(self, path, **params):
        reply = self.session.post(BASE_URL + path, json={"jsonrpc": "2.0", "params": params}, timeout=60)
        reply.raise_for_status()
        body = reply.json()
        if "error" in body:
            raise RuntimeError(body["error"]["data"]["message"])
        return body.get("result")

    def call(self, model, method, *args, **kwargs):
        return self.rpc(f"/web/dataset/call_kw/{model}/{method}", model=model, method=method, args=list(args), kwargs=kwargs)

    def get(self, path):
        return self.session.get(BASE_URL + path, timeout=60)

    def product(self, name, on_hand, minimum):
        """A storable product with a quantity in stock and a manual reordering rule. -> product id"""
        product = self.call("product.product", "create", {"name": name, "type": "consu", "is_storable": True})
        warehouse = self.call("stock.warehouse", "search_read", [], ["lot_stock_id"], limit=1)[0]
        location = warehouse["lot_stock_id"][0]
        if on_hand:
            quant = self.call("stock.quant", "create",
                              {"product_id": product, "location_id": location, "inventory_quantity": on_hand},
                              context={"inventory_mode": True})
            self.call("stock.quant", "action_apply_inventory", [quant])
        self.call("stock.warehouse.orderpoint", "create",
                  {"product_id": product, "location_id": location, "product_min_qty": minimum,
                   "product_max_qty": minimum, "trigger": "manual"})
        return product

    def delivery(self, product, scheduled):
        """A confirmed delivery of one unit. -> picking id"""
        kind = self.call("stock.picking.type", "search_read", [("code", "=", "outgoing")],
                         ["default_location_src_id"], limit=1)[0]
        source = kind["default_location_src_id"][0]
        customers = self.call("stock.location", "search", [("usage", "=", "customer")], limit=1)[0]
        picking = self.call("stock.picking", "create", {
            "picking_type_id": kind["id"], "location_id": source, "location_dest_id": customers,
            "scheduled_date": scheduled,
            "move_ids": [(0, 0, {"product_id": product, "product_uom_qty": 1,
                                 "location_id": source, "location_dest_id": customers})],
        })
        self.call("stock.picking", "action_confirm", [picking])
        self.call("stock.picking", "write", [picking], {"scheduled_date": scheduled})
        return picking
