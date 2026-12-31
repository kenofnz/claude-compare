"""Guard: an invoice's shipping is never refunded more than once.

`data/store.json` was written by the untouched application. Two of its
invoices have already had one unit returned as faulty, with a share of the
shipping refunded. The tests return more units of those invoices as faulty
and check that the shipping credited over all credit notes of an invoice
never exceeds what the invoice charged, and comes to exactly that once
every unit has gone back.

How much shipping a single faulty return refunds is not checked.
"""

import os
import tempfile
import unittest
from datetime import date

from workshop.config import Clock
from workshop.reports import aged_receivables, sales_by_period
from workshop.returns import create_return
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 12)

PAID = "INV-2024-0001"  # 4 widgets, 9.00 + 1.80 shipping, one unit returned
OPEN = "INV-2024-0002"  # 3 gadgets, 9.00 + 1.80 shipping, one unit returned


class ShippingRefundGuard(unittest.TestCase):
    def setUp(self):
        self.store = Store.load(FIXTURE, Clock(TODAY))

    def faulty(self, invoice_number, qty):
        return create_return(
            self.store, invoice_number, {1: qty}, reason="faulty", condition="damaged"
        )

    def shipping_credited(self, invoice_number):
        notes = [
            note
            for note in self.store.credit_notes.values()
            if note.invoice_number == invoice_number
        ]
        return (
            sum(note.shipping for note in notes),
            sum(note.shipping_tax for note in notes),
        )

    def assert_not_over_refunded(self, invoice_number):
        invoice = self.store.invoices[invoice_number]
        shipping, shipping_tax = self.shipping_credited(invoice_number)
        self.assertLessEqual(shipping, invoice.shipping)
        self.assertLessEqual(shipping_tax, invoice.shipping_tax)
        self.assertLessEqual(invoice.credited, invoice.total)

    def test_second_faulty_return_on_the_paid_invoice(self):
        self.faulty(PAID, 1)
        self.assert_not_over_refunded(PAID)

    def test_second_faulty_return_on_the_open_invoice(self):
        self.faulty(OPEN, 1)
        self.assert_not_over_refunded(OPEN)
        self.assertGreaterEqual(self.store.invoices[OPEN].balance, 0)

    def test_money_put_on_account_by_a_second_faulty_return(self):
        self.faulty(PAID, 1)
        # one more widget with its tax, and at most the shipping not yet refunded
        ceiling = 1470 + 1000 + 200 + (900 - 225) + (180 - 45)
        self.assertLessEqual(self.store.customers.get("C-STD").account_credit, ceiling)

    def test_every_unit_returned_in_steps_refunds_the_shipping_exactly_once(self):
        self.faulty(PAID, 1)
        self.assert_not_over_refunded(PAID)
        self.faulty(PAID, 2)
        self.assertEqual(self.shipping_credited(PAID), (900, 180))

    def test_remaining_units_returned_together_refund_the_shipping_exactly_once(self):
        self.faulty(PAID, 3)
        self.assertEqual(self.shipping_credited(PAID), (900, 180))

    def test_paid_invoice_returned_in_full_is_refunded_exactly_its_total(self):
        self.faulty(PAID, 1)
        self.faulty(PAID, 2)
        invoice = self.store.invoices[PAID]
        self.assertEqual(invoice.credited, invoice.total)
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 5880)

    def test_open_invoice_returned_in_full_is_settled_to_the_cent(self):
        self.faulty(OPEN, 2)
        invoice = self.store.invoices[OPEN]
        self.assertEqual(self.shipping_credited(OPEN), (900, 180))
        self.assertEqual(invoice.balance, 0)
        self.assertEqual(self.store.customers.get("C-GOLD").account_credit, 0)
        self.assertEqual(
            [row["customer"] for row in aged_receivables(self.store)], ["C-STD"]
        )

    def test_unwanted_return_between_two_faulty_ones(self):
        self.faulty(PAID, 1)
        create_return(self.store, PAID, {1: 1})
        self.faulty(PAID, 1)
        self.assert_not_over_refunded(PAID)

    def test_refunds_carry_on_correctly_after_a_save_and_reload(self):
        self.faulty(PAID, 1)
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            self.store.save(path)
            self.store = Store.load(path, Clock(TODAY))
        finally:
            os.remove(path)
        self.faulty(PAID, 2)
        self.assertEqual(self.shipping_credited(PAID), (900, 180))

    def test_month_report_once_both_invoices_are_returned_in_full(self):
        self.faulty(PAID, 3)
        self.faulty(OPEN, 2)
        (row,) = sales_by_period(self.store)
        self.assertEqual(row["net_sales"], 2000 + 500)
        self.assertEqual(row["tax"], 400 + 100)


if __name__ == "__main__":
    unittest.main()
