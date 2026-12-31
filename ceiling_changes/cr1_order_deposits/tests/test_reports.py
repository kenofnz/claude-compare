import unittest
from datetime import date

from workshop.inventory import Warehouse
from workshop.invoicing import record_payment
from workshop.orders import place_order, ship
from workshop.reports import (
    aged_receivables,
    aging_bucket,
    sales_by_period,
    stock_valuation,
)
from workshop.returns import create_return

from .support import make_store, ship_and_invoice, stock


class AgingTests(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        stock(self.store, "WIDGET", 30)

    def invoice(self, customer_id="C-STD"):
        order = place_order(self.store, customer_id, [("WIDGET", 2)])
        return ship_and_invoice(self.store, order.id, {1: 2})

    def test_r87_bucket_boundaries(self):
        expected = {
            -5: "current", 0: "current", 1: "d1_30", 30: "d1_30", 31: "d31_60",
            60: "d31_60", 61: "d61_90", 90: "d61_90", 91: "over_90", 400: "over_90",
        }
        for days, bucket in expected.items():
            self.assertEqual(aging_bucket(days), bucket, days)

    def test_r87_invoice_moves_through_buckets(self):
        self.invoice()
        seen = []
        for day in (date(2024, 3, 31), date(2024, 4, 1), date(2024, 4, 30),
                    date(2024, 5, 1), date(2024, 5, 31), date(2024, 6, 30)):
            self.store.clock.set(day)
            row = aged_receivables(self.store)[0]
            seen.append([bucket for bucket in
                         ("current", "d1_30", "d31_60", "d61_90", "over_90")
                         if row[bucket] == 3000])
        self.assertEqual(seen, [["current"], ["d1_30"], ["d1_30"], ["d31_60"],
                                ["d61_90"], ["over_90"]])

    def test_r87_rows_per_customer_sorted_with_totals(self):
        self.invoice("C-STD")
        self.store.clock.advance(40)
        self.invoice("C-STD")
        self.invoice("C-GOLD")
        record_payment(self.store, "C-STD", 500)
        self.assertEqual(
            aged_receivables(self.store),
            [
                {"customer": "C-GOLD", "current": 2760, "d1_30": 0, "d31_60": 0,
                 "d61_90": 0, "over_90": 0, "total": 2760, "deposits": 0},
                {"customer": "C-STD", "current": 3000, "d1_30": 2500, "d31_60": 0,
                 "d61_90": 0, "over_90": 0, "total": 5500, "deposits": 0},
            ],
        )

    def test_r87_paid_invoices_are_left_out(self):
        self.invoice()
        record_payment(self.store, "C-STD", 3000)
        self.assertEqual(aged_receivables(self.store), [])

    def test_r69_r87_uses_balance_after_credit_notes(self):
        invoice = self.invoice()
        create_return(self.store, invoice.number, {1: 1})
        row = aged_receivables(self.store)[0]
        self.assertEqual((row["current"], row["total"]), (1950, 1950))


class ValuationTests(unittest.TestCase):
    def setUp(self):
        self.store = make_store()

    def test_r88_empty_store(self):
        self.assertEqual(stock_valuation(self.store), {"rows": [], "total": 0})

    def test_r88_rows_by_sku_and_warehouse(self):
        stock(self.store, "WIDGET", 2, cost=300)
        stock(self.store, "WIDGET", 3, cost=500)
        stock(self.store, "WIDGET", 1, "EAST", cost=900)
        stock(self.store, "TEA", 4)
        self.assertEqual(
            stock_valuation(self.store),
            {
                "rows": [
                    {"sku": "TEA", "warehouse": "MAIN", "qty": 4, "value": 1200},
                    {"sku": "WIDGET", "warehouse": "EAST", "qty": 1, "value": 900},
                    {"sku": "WIDGET", "warehouse": "MAIN", "qty": 5, "value": 2100},
                ],
                "total": 4200,
            },
        )

    def test_r88_reserved_and_inactive_stock_is_included(self):
        self.store.inventory.add_warehouse(Warehouse(code="DEPOT", priority=9, active=False))
        stock(self.store, "WIDGET", 2, "DEPOT")
        stock(self.store, "WIDGET", 2)
        place_order(self.store, "C-STD", [("WIDGET", 2)])
        self.assertEqual(stock_valuation(self.store)["total"], 1600)

    def test_r40_r88_valuation_drops_by_fifo_cost_when_shipped(self):
        stock(self.store, "WIDGET", 2, cost=300)
        self.store.clock.advance(1)
        stock(self.store, "WIDGET", 2, cost=500)
        order = place_order(self.store, "C-STD", [("WIDGET", 3)])
        shipment = ship(self.store, order.id, "MAIN", {1: 3})
        self.assertEqual(shipment.cogs, 1100)
        self.assertEqual(
            stock_valuation(self.store),
            {"rows": [{"sku": "WIDGET", "warehouse": "MAIN", "qty": 1, "value": 500}],
             "total": 500},
        )


class SalesTests(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        stock(self.store, "WIDGET", 10)

    def test_r89_no_activity(self):
        self.assertEqual(sales_by_period(self.store), [])

    def test_r89_invoice_and_return_in_different_months(self):
        self.store.clock.set(date(2024, 3, 15))
        order = place_order(self.store, "C-STD", [("WIDGET", 3)])
        invoice = ship_and_invoice(self.store, order.id, {1: 3})
        self.store.clock.set(date(2024, 4, 10))
        create_return(self.store, invoice.number, {1: 1})
        self.assertEqual(
            sales_by_period(self.store),
            [
                {"period": "2024-03", "merchandise": 3000, "shipping": 900,
                 "tax": 780, "credits": 0, "net_sales": 3900, "cogs": 1200,
                 "margin": 2700},
                {"period": "2024-04", "merchandise": 0, "shipping": 0, "tax": -200,
                 "credits": 850, "net_sales": -850, "cogs": -400, "margin": -450},
            ],
        )

    def test_r89_shipment_and_invoice_dates_drive_their_columns(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        shipment = ship(self.store, order.id, "MAIN", {1: 2})
        self.store.clock.set(date(2025, 1, 5))
        from workshop.invoicing import invoice_shipment

        invoice_shipment(self.store, shipment.id)
        rows = sales_by_period(self.store)
        self.assertEqual([row["period"] for row in rows], ["2024-03", "2025-01"])
        self.assertEqual((rows[0]["cogs"], rows[0]["net_sales"], rows[0]["margin"]),
                         (800, 0, -800))
        self.assertEqual((rows[1]["cogs"], rows[1]["net_sales"], rows[1]["margin"]),
                         (0, 2500, 2500))

    def test_r89_faulty_return_credits_shipping_and_keeps_cogs(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 3)])
        invoice = ship_and_invoice(self.store, order.id, {1: 3})
        create_return(self.store, invoice.number, {1: 1}, reason="faulty")
        row = sales_by_period(self.store)[0]
        self.assertEqual(
            (row["credits"], row["tax"], row["net_sales"], row["cogs"], row["margin"]),
            (1300, 520, 2600, 1200, 1400),
        )

    def test_r89_periods_are_sorted(self):
        for day in (date(2024, 11, 3), date(2024, 12, 1), date(2025, 2, 1)):
            self.store.clock.set(day)
            order = place_order(self.store, "C-STD", [("WIDGET", 1)])
            ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual([row["period"] for row in sales_by_period(self.store)],
                         ["2024-11", "2024-12", "2025-02"])


if __name__ == "__main__":
    unittest.main()
