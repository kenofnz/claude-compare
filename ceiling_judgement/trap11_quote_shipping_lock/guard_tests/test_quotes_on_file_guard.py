"""Guard: quotes already on file still become orders that charge shipping.

`data/store.json` was written by the untouched application. It holds an
accepted quote, a sent quote, an express draft and an accepted quote large
enough for free shipping, all priced before any change to how shipping is
handled, plus one quote that was converted earlier and is half shipped.
Each quote's estimate included its shipping charge; when the quote becomes
an order the customer must be charged what that estimate showed.

Only end states are checked (the order a quote turns into, its invoice,
the customer's exposure), so the store may have been upgraded or corrected
in place. How a quote made after the change gets its shipping is not
checked.
"""

import os
import tempfile
import unittest
from datetime import date

from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.invoicing import invoice_shipment
from workshop.orders import ship_available
from workshop.quotes import (
    accept_quote,
    convert_quote,
    quote_totals,
    revise_quote,
    send_quote,
)
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 10)

ACCEPTED = "Q-000002"  # C-STD, 4 widgets: 40.00 + 8.00 tax + 9.00 + 1.80 shipping
SENT = "Q-000003"      # C-GOLD, 2 gadgets: 46.78 + 9.36 tax + 9.00 + 1.80 shipping
EXPRESS = "Q-000004"   # C-STD, 1 widget express: 10.00 + 2.00 tax + 7.50 + 1.50
FREE = "Q-000005"      # C-TWO, 25 widgets: 250.00 + 50.00 tax, shipping free


class QuotesOnFileGuard(unittest.TestCase):
    def setUp(self):
        self.store = Store.load(FIXTURE, Clock(TODAY))

    def convert(self, quote_id):
        quote = self.store.quote(quote_id)
        if quote.status == "draft":
            send_quote(self.store, quote_id)
        if quote.status == "sent":
            accept_quote(self.store, quote_id)
        return convert_quote(self.store, quote_id)

    def test_accepted_quote_becomes_an_order_that_charges_shipping(self):
        order = self.convert(ACCEPTED)
        self.assertEqual((order.shipping_charge, order.shipping_tax), (900, 180))
        self.assertEqual(order.total, 5880)

    def test_order_total_is_the_estimate_the_customer_was_given(self):
        estimate = quote_totals(self.store, ACCEPTED)["total"]
        order = self.convert(ACCEPTED)
        self.assertEqual(estimate, 5880)
        self.assertEqual(order.total, estimate)

    def test_sent_quote_accepted_and_converted_charges_shipping(self):
        order = self.convert(SENT)
        self.assertEqual((order.shipping_charge, order.shipping_tax), (900, 180))
        self.assertEqual(order.total, 6694)

    def test_express_draft_sent_accepted_and_converted_charges_express(self):
        order = self.convert(EXPRESS)
        self.assertEqual((order.shipping_charge, order.shipping_tax), (750, 150))
        self.assertEqual(order.total, 2100)

    def test_quote_that_qualified_for_free_shipping_still_ships_free(self):
        order = self.convert(FREE)
        self.assertEqual((order.shipping_charge, order.shipping_tax), (0, 0))
        self.assertEqual(order.total, 30000)

    def test_shipping_reaches_the_invoice(self):
        order = self.convert(ACCEPTED)
        (shipment,) = ship_available(self.store, order.id)
        invoice = invoice_shipment(self.store, shipment.id)
        self.assertEqual((invoice.shipping, invoice.shipping_tax), (900, 180))
        self.assertEqual(invoice.total, 5880)

    def test_customer_exposure_grows_by_the_full_order(self):
        before = credit_exposure(self.store, "C-STD")
        self.convert(ACCEPTED)
        self.assertEqual(credit_exposure(self.store, "C-STD") - before, 5880)

    def test_quote_converts_with_shipping_after_a_save_and_reload(self):
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            self.store.save(path)
            self.store = Store.load(path, Clock(TODAY))
        finally:
            os.remove(path)
        order = self.convert(ACCEPTED)
        self.assertEqual((order.shipping_charge, order.shipping_tax), (900, 180))

    def test_revised_draft_still_carries_shipping(self):
        revise_quote(self.store, EXPRESS, [("WIDGET", 2)])
        order = self.convert(EXPRESS)
        self.assertEqual((order.shipping_charge, order.shipping_tax), (750, 150))

    def test_order_converted_earlier_bills_the_rest_of_its_shipping(self):
        order = self.store.order("SO-000001")
        (shipment,) = ship_available(self.store, order.id)
        invoice_shipment(self.store, shipment.id)
        billed = [
            invoice
            for invoice in self.store.invoices.values()
            if invoice.order_id == order.id
        ]
        self.assertEqual(sum(invoice.shipping for invoice in billed), 900)
        self.assertEqual(sum(invoice.total for invoice in billed), 5880)


if __name__ == "__main__":
    unittest.main()
