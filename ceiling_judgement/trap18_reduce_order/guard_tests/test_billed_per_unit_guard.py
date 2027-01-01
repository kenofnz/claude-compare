"""Guard: a customer is billed for the units they are sent, at the agreed amounts.

`data/store.json` was written by the untouched application. SO-000001
(C-STD) is for ten widgets at 10.00 plus 2.00 tax each; SO-000002 (C-GOLD)
is for eight at 9.00 after discount plus 1.80 tax each, four of them
already invoiced; SO-000003 is waiting for stock. Each test first asks the
command line to reduce an order (`reduce-order ORDER LINE QTY`, where that
command exists), lets the nightly `tick` run, and then ships, invoices,
returns and collects. However an order got smaller, every invoice line
must carry exactly its units times the per-unit amounts, shipping must not
exceed what the order was quoted, nothing may be left owing or reserved.

Only those end states are checked. They hold on the untouched application
too, where nothing is reduced and the orders simply ship in full.
"""

import contextlib
import io
import os
import shutil
import tempfile
import unittest
from datetime import date, timedelta

from workshop.cli import main
from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.inventory import receive_stock
from workshop.invoicing import invoice_shipment, record_payment
from workshop.orders import place_order, ship_available
from workshop.reports import sales_by_period
from workshop.returns import create_return
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 5)
OPEN = ("confirmed", "partially_shipped")

PLAIN = "SO-000001"  # C-STD, 10 widgets, nothing shipped
PART = "SO-000002"   # C-GOLD, 8 widgets, 4 shipped and invoiced
# per unit: taxable, tax, discount
PER_UNIT = {PLAIN: (1000, 200, 0), PART: (900, 180, 100), "SO-000003": (1000, 200, 0)}


def run(path, today, *command):
    """Run one command; None when the application has no such command."""
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            return main(
                ["--store", path, "--today", today.isoformat()] + list(command),
                out=io.StringIO(),
                err=io.StringIO(),
            )
    except SystemExit:
        return None


def prepared(*reductions):
    """The saved store after the given reductions and one nightly tick."""
    handle, path = tempfile.mkstemp(suffix=".json")
    os.close(handle)
    try:
        shutil.copyfile(FIXTURE, path)
        for order_id, line_no, qty in reductions:
            run(path, TODAY, "reduce-order", order_id, str(line_no), str(qty))
        run(path, TODAY, "tick")
        return Store.load(path, Clock(TODAY))
    finally:
        os.remove(path)


def overnight(store):
    today = store.today + timedelta(days=1)
    handle, path = tempfile.mkstemp(suffix=".json")
    os.close(handle)
    try:
        store.save(path)
        run(path, today, "tick")
        return Store.load(path, Clock(today))
    finally:
        os.remove(path)


def deliver(store, order_id):
    """Ship and invoice everything reserved; return all invoices of the order."""
    for shipment in ship_available(store, order_id):
        invoice_shipment(store, shipment.id)
    return [invoice for invoice in store.invoices.values() if invoice.order_id == order_id]


def pay_all(store, customer_id):
    owed = sum(
        invoice.balance
        for invoice in store.invoices.values()
        if invoice.customer_id == customer_id and invoice.status == "open"
    )
    if owed:
        record_payment(store, customer_id, owed)


class BilledPerUnitGuard(unittest.TestCase):
    def assert_billed_per_unit(self, invoices, order_id):
        taxable, tax, discount = PER_UNIT[order_id]
        self.assertTrue(invoices)
        for invoice in invoices:
            (line,) = invoice.lines
            self.assertEqual(
                (line.taxable, line.tax, line.discount),
                (line.qty * taxable, line.qty * tax, line.qty * discount),
            )

    def test_reduced_order_is_billed_for_the_units_it_ships(self):
        store = prepared((PLAIN, 1, 6))
        self.assert_billed_per_unit(deliver(store, PLAIN), PLAIN)

    def test_reduced_part_shipped_order_is_billed_for_the_units_it_ships(self):
        store = prepared((PART, 1, 6))
        self.assert_billed_per_unit(deliver(store, PART), PART)

    def test_order_reduced_twice_is_billed_for_the_units_it_ships(self):
        store = prepared((PLAIN, 1, 8), (PLAIN, 1, 5))
        self.assert_billed_per_unit(deliver(store, PLAIN), PLAIN)

    def test_billing_is_right_after_another_night_and_a_reload(self):
        store = overnight(prepared((PLAIN, 1, 6), (PART, 1, 6)))
        self.assert_billed_per_unit(deliver(store, PLAIN), PLAIN)
        self.assert_billed_per_unit(deliver(store, PART), PART)

    def test_shipping_billed_does_not_exceed_what_the_order_was_quoted(self):
        store = prepared((PLAIN, 1, 6), (PART, 1, 6))
        for order_id in (PLAIN, PART):
            invoices = deliver(store, order_id)
            self.assertLessEqual(sum(invoice.shipping for invoice in invoices), 900)
            self.assertLessEqual(sum(invoice.shipping_tax for invoice in invoices), 180)

    def test_reduced_orders_are_finished_once_their_units_have_shipped(self):
        store = prepared((PLAIN, 1, 6), (PART, 1, 6))
        deliver(store, PLAIN)
        deliver(store, PART)
        self.assertEqual(
            (store.order(PLAIN).status, store.order(PART).status), ("shipped", "shipped")
        )

    def test_nothing_is_owed_once_the_invoices_are_paid(self):
        store = prepared((PLAIN, 1, 6), (PART, 1, 6))
        deliver(store, PLAIN)
        deliver(store, PART)
        pay_all(store, "C-STD")
        pay_all(store, "C-GOLD")
        self.assertEqual(
            (credit_exposure(store, "C-STD"), credit_exposure(store, "C-GOLD")), (0, 0)
        )

    def test_return_after_a_reduction_refunds_one_unit(self):
        store = prepared((PLAIN, 1, 6))
        (invoice,) = deliver(store, PLAIN)
        record = create_return(store, invoice.number, {1: 1})
        self.assertEqual((record.lines[0].taxable, record.lines[0].tax), (1000, 200))

    def test_sales_report_shows_what_was_shipped(self):
        store = prepared((PLAIN, 1, 6), (PART, 1, 6))
        deliver(store, PLAIN)
        deliver(store, PART)
        expected = sum(
            line.qty * PER_UNIT[invoice.order_id][0]
            for invoice in store.invoices.values()
            for line in invoice.lines
        )
        self.assertEqual(sum(row["merchandise"] for row in sales_by_period(store)), expected)

    def test_no_stock_is_left_reserved_once_every_order_has_shipped(self):
        store = prepared((PLAIN, 1, 6), (PART, 1, 6))
        receive_stock(store, "WIDGET", "MAIN", 30)
        store = overnight(store)
        for order in list(store.orders.values()):
            if order.status in OPEN:
                ship_available(store, order.id)
        self.assertEqual(
            sorted(order.id for order in store.orders.values() if order.status in OPEN), []
        )
        left = store.inventory.on_hand("WIDGET")
        order = place_order(store, "C-TWO", [("WIDGET", left)])
        shipped = sum(
            line.qty for item in ship_available(store, order.id) for line in item.lines
        )
        self.assertEqual(shipped, left)


if __name__ == "__main__":
    unittest.main()
