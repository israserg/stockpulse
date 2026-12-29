from werkzeug.exceptions import Forbidden

from odoo import http
from odoo.http import request


class StockPulseController(http.Controller):
    def _health(self):
        if not request.env.user.has_group("stock.group_stock_user"):
            raise Forbidden()
        return request.env["stockpulse.health"]

    @http.route("/stockpulse/version", type="http", auth="public", methods=["GET"], readonly=True)
    def version(self):
        module = request.env["ir.module.module"].sudo().search([("name", "=", "stockpulse")])
        return request.make_json_response({"version": module.latest_version})

    @http.route("/stockpulse/api/low-stock", type="http", auth="user", methods=["GET"], readonly=True)
    def low_stock(self):
        return request.make_json_response(self._health().low_stock())

    @http.route("/stockpulse/api/late-deliveries", type="http", auth="user", methods=["GET"], readonly=True)
    def late_deliveries(self):
        return request.make_json_response(self._health().late_deliveries())

    @http.route("/stockpulse/health", type="http", auth="user", methods=["GET"], readonly=True)
    def page(self):
        health = self._health()
        return request.render(
            "stockpulse.health_page",
            {"low_stock": health.low_stock(), "late_deliveries": health.late_deliveries()},
        )
