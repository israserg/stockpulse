from odoo import api, fields, models


class StockPulse(models.AbstractModel):
    _name = "stockpulse.health"
    _description = "Stock health figures"

    @api.model
    def low_stock(self):
        """Products below the minimum of their reordering rule, biggest shortage first."""
        rules = self.env["stock.warehouse.orderpoint"].search([])
        expected = dict(
            self.env["stock.move"]._read_group(
                [
                    ("product_id", "in", rules.product_id.ids),
                    ("picking_type_id.code", "=", "incoming"),
                    ("state", "in", ["waiting", "confirmed", "partially_available", "assigned"]),
                ],
                ["product_id"],
                ["date:min"],
            )
        )
        def reserved_qty(rule):
            quants = self.env["stock.quant"].search(
                [
                    ("product_id", "=", rule.product_id.id),
                    ("location_id", "child_of", rule.location_id.id),
                ]
            )
            return float(sum(quants.mapped("reserved_quantity")))

        rows = []
        for rule in rules:
            if rule.product_uom.compare(rule.qty_on_hand, rule.product_min_qty) >= 0:
                continue
            reserved = reserved_qty(rule)
            rows.append(
                {
                    "product": rule.product_id.display_name,
                    "location": rule.location_id.complete_name,
                    "on_hand": rule.qty_on_hand,
                    "minimum": rule.product_min_qty,
                    "shortage": rule.product_min_qty - rule.qty_on_hand,
                    "expected_date": (
                        fields.Datetime.to_string(expected[rule.product_id])
                        if expected.get(rule.product_id)
                        else ""
                    ),
                    "reserved": reserved,
                    "available": rule.qty_on_hand - reserved,
                }
            )
        return sorted(rows, key=lambda row: -row["shortage"])

    @api.model
    def late_deliveries(self):
        """Open deliveries whose scheduled date has passed, oldest first."""
        now = fields.Datetime.now()
        pickings = self.env["stock.picking"].search(
            [
                ("picking_type_code", "=", "outgoing"),
                ("state", "in", ["waiting", "confirmed", "assigned"]),
                ("scheduled_date", "<", now),
            ],
            order="scheduled_date",
        )
        return [
            {
                "reference": picking.name,
                "contact": picking.partner_id.display_name or "",
                "scheduled": fields.Datetime.to_string(picking.scheduled_date),
                "days_overdue": (now - picking.scheduled_date).days,
                "state": picking.state,
            }
            for picking in pickings
        ]
