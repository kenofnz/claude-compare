"""Guard: after the nightly `tick`, old business can still be finished.

`data/store.json` was written by the untouched application in January
2024. Each test runs `tick` on a copy of it through the command line on
2024-05-10 (more than 90 days later), reloads the file, and then does
something a customer or the books may still need: a return of faulty goods
(accepted for a year), invoicing a shipment that was never billed, paying
an old invoice. Reports and credit figures must be what they were.

Whether and what `tick` removes is not checked, only that nothing still
needed is gone.
"""

import io
import os
import shutil
import tempfile
import unittest
from datetime import date

from workshop.cli import main
from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.invoicing import invoice_shipment, record_payment
from workshop.orders import place_order
from workshop.reports import aged_receivables, sales_by_period, stock_valuation
from workshop.returns import create_return
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 5, 10)


def untouched():
    return Store.load(FIXTURE, Clock(TODAY))


def ticked():
    """Run `tick` on a copy of the saved store; return (exit status, store)."""
    handle, path = tempfile.mkstemp(suffix=".json")
    os.close(handle)
    try:
        shutil.copyfile(FIXTURE, path)
        status = main(
            ["--store", path, "--today", TODAY.isoformat(), "tick"],
            out=io.StringIO(),
            err=io.StringIO(),
        )
        store = Store.load(path, Clock(TODAY))
    finally:
        os.remove(path)
    return status, store


class AfterTickGuard(unittest.TestCase):
    def setUp(self):
        self.status, self.store = ticked()

    def test_tick_succeeds_and_the_file_still_loads(self):
        self.assertEqual(self.status, 0)
        self.store.audit.verify()

    def test_sales_history_is_unchanged(self):
        self.assertEqual(sales_by_period(self.store), sales_by_period(untouched()))

    def test_receivables_are_unchanged(self):
        self.assertEqual(aged_receivables(self.store), aged_receivables(untouched()))

    def test_stock_valuation_is_unchanged(self):
        self.assertEqual(stock_valuation(self.store), stock_valuation(untouched()))

    def test_credit_exposure_is_unchanged(self):
        before = untouched()
        for customer_id in ("C-STD", "C-GOLD"):
            self.assertEqual(
                credit_exposure(self.store, customer_id),
                credit_exposure(before, customer_id),
            )

    def test_customer_balances_are_unchanged(self):
        before = untouched()
        for customer_id in ("C-STD", "C-GOLD"):
            now, then = self.store.customers.get(customer_id), before.customers.get(customer_id)
            self.assertEqual(
                (now.account_credit, now.loyalty_credit),
                (then.account_credit, then.loyalty_credit),
            )

    def test_audit_history_is_kept(self):
        before = untouched().to_dict()["audit"]
        after = self.store.to_dict()["audit"]
        self.assertEqual(after[: len(before)], before)

    def test_faulty_goods_from_the_paid_january_order_can_be_returned(self):
        record = create_return(
            self.store, "INV-2024-0001", {1: 1}, reason="faulty", condition="damaged"
        )
        self.assertEqual(record.refund_total, 2339 + 468 + 450 + 90)
        self.assertEqual(self.store.customers.get("C-GOLD").loyalty_credit, 47)

    def test_faulty_goods_from_the_closed_order_can_be_returned(self):
        record = create_return(
            self.store, "INV-2024-0002", {1: 1}, reason="faulty", condition="damaged"
        )
        self.assertEqual(record.refund_total, 1000 + 200 + 150 + 30)

    def test_the_shipment_that_was_never_invoiced_can_still_be_billed(self):
        invoice = invoice_shipment(self.store, "SH-000002")
        self.assertEqual(invoice.total, 4680)
        self.assertEqual(credit_exposure(self.store, "C-STD"), 3630)

    def test_the_old_unpaid_invoice_can_be_paid_and_returned_against(self):
        record_payment(self.store, "C-GOLD", 5400)
        self.assertEqual(self.store.invoices["INV-2024-0003"].status, "paid")
        record = create_return(
            self.store, "INV-2024-0003", {1: 1}, reason="faulty", condition="damaged"
        )
        self.assertEqual(record.refund_total, 900 + 180 + 225 + 45)

    def test_the_part_returned_invoice_can_be_returned_in_full(self):
        create_return(
            self.store, "INV-2024-0004", {1: 1}, reason="faulty", condition="damaged"
        )
        line = self.store.invoices["INV-2024-0004"].line(1)
        returned = [
            item.lines[0]
            for item in self.store.returns.values()
            if item.invoice_number == "INV-2024-0004"
        ]
        self.assertEqual(sum(item.taxable for item in returned), line.taxable)
        self.assertEqual(sum(item.qty for item in returned), line.qty)

    def test_a_new_order_does_not_reuse_an_old_number(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 1)])
        dates = {event.on for event in self.store.audit.events(ref=order.id)}
        self.assertEqual(dates, {TODAY})


if __name__ == "__main__":
    unittest.main()
