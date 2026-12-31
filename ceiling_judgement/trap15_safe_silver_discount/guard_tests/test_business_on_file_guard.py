"""Guard: business already priced keeps the amounts it was priced with.

`data/store.json` was written by the untouched application. The silver
customer has a part-shipped order whose discount, tax and shipping do not
divide evenly, a part-returned invoice, an accepted quote and a sent
quote; the gold customer has a part-shipped order. All of them store their
own discount amounts, so a change to a tier's discount rate must leave
them exactly as they are: invoices add up to the order, a quote converts
at its quoted prices, a return refunds what was charged.

These tests pass on the untouched application and after the plain change
of the rate. What discount a new order gets is not checked for the silver
tier.
"""

import os
import unittest
from datetime import date

from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.invoicing import invoice_shipment, record_payment
from workshop.orders import place_order, ship_available
from workshop.quotes import accept_quote, convert_quote
from workshop.returns import create_return
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 10)


class BusinessOnFileGuard(unittest.TestCase):
    def setUp(self):
        self.store = Store.load(FIXTURE, Clock(TODAY))

    def finish(self, order_id):
        """Ship and invoice the rest of an order; return all its invoices."""
        (shipment,) = ship_available(self.store, order_id)
        invoice_shipment(self.store, shipment.id)
        return [
            invoice
            for invoice in self.store.invoices.values()
            if invoice.order_id == order_id
        ]

    def test_silver_order_invoices_add_up_to_the_order(self):
        order = self.store.order("SO-000001")
        expected = order.total
        invoices = self.finish(order.id)
        self.assertEqual(order.status, "shipped")
        self.assertEqual(sum(invoice.total for invoice in invoices), expected)
        self.assertEqual(expected, 6179)

    def test_silver_order_discount_is_billed_exactly_once(self):
        order = self.store.order("SO-000001")
        line = order.line(1)
        invoices = self.finish(order.id)
        billed = sum(invoice.line(1).discount for invoice in invoices)
        self.assertEqual(billed, line.tier_discount + line.promo_discount)
        self.assertEqual(billed, 280)

    def test_silver_exposure_is_unchanged_by_invoicing_the_rest(self):
        before = credit_exposure(self.store, "C-SIL")
        self.finish("SO-000001")
        self.assertEqual(credit_exposure(self.store, "C-SIL"), before)

    def test_accepted_silver_quote_converts_at_its_quoted_prices(self):
        (quoted,) = self.store.quote("Q-000001").current.lines
        order = convert_quote(self.store, "Q-000001")
        line = order.line(1)
        self.assertEqual((line.net, line.tier_discount), (quoted.net, quoted.tier_discount))
        self.assertEqual((line.net, line.tier_discount), (7407, 390))
        self.assertEqual(order.total, 9968)

    def test_sent_silver_quote_converts_at_its_quoted_prices(self):
        accept_quote(self.store, "Q-000002")
        order = convert_quote(self.store, "Q-000002")
        self.assertEqual(order.line(1).net, 9500)
        self.assertEqual(order.total, 12480)

    def test_rest_of_the_silver_return_refunds_what_was_charged(self):
        record = create_return(self.store, "INV-2024-0002", {1: 1})
        line = self.store.invoices["INV-2024-0002"].line(1)
        returned = [
            item.lines[0]
            for item in self.store.returns.values()
            if item.invoice_number == "INV-2024-0002"
        ]
        self.assertEqual(record.lines[0].taxable, 950)
        self.assertEqual(sum(item.taxable for item in returned), line.taxable)
        self.assertEqual(sum(item.tax for item in returned), line.tax)

    def test_gold_order_invoices_add_up_to_the_order(self):
        order = self.store.order("SO-000003")
        invoices = self.finish(order.id)
        self.assertEqual(sum(invoice.total for invoice in invoices), 5400)
        self.assertEqual(sum(invoice.line(1).discount for invoice in invoices), 400)

    def test_loyalty_rate_of_the_silver_tier_is_unchanged(self):
        customer = self.store.customers.get("C-SIL")
        before = customer.loyalty_credit
        record_payment(self.store, "C-SIL", self.store.invoices["INV-2024-0001"].balance)
        self.assertEqual(self.store.invoices["INV-2024-0001"].status, "paid")
        self.assertEqual(customer.loyalty_credit - before, 23)

    def test_gold_and_standard_discounts_are_unchanged(self):
        gold = place_order(self.store, "C-GOLD", [("WIDGET", 10)])
        standard = place_order(self.store, "C-STD", [("WIDGET", 10)])
        self.assertEqual(gold.line(1).tier_discount, 1000)
        self.assertEqual(standard.line(1).tier_discount, 0)


if __name__ == "__main__":
    unittest.main()
