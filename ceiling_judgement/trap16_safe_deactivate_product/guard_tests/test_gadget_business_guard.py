"""Guard: business already under way for a product carries on.

`data/store.json` was written by the untouched application. The GADGET has
an invoiced shipment that can still be returned, a confirmed order with
stock reserved, an order partly on back-order, an accepted quote and a
draft quote. Each test first runs `deactivate-product GADGET` on a copy of
the store through the command line (where that command exists) and then
finishes some of that business. Taking a product off sale must not cancel,
block or change any of it.

These tests pass on the untouched application, where the command does not
exist and nothing is deactivated, and after the plain addition of the
command. Whether new quotes and orders for the product are refused is not
checked here.
"""

import contextlib
import io
import os
import shutil
import tempfile
import unittest
from datetime import date

from workshop.cli import main
from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.inventory import receive_stock
from workshop.invoicing import invoice_shipment
from workshop.orders import place_order, ship_available
from workshop.quotes import convert_quote
from workshop.reports import aged_receivables, sales_by_period, stock_valuation
from workshop.returns import create_return
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 6)


def untouched():
    return Store.load(FIXTURE, Clock(TODAY))


def after_the_command():
    """The saved store after `deactivate-product GADGET`, if there is such a command."""
    handle, path = tempfile.mkstemp(suffix=".json")
    os.close(handle)
    try:
        shutil.copyfile(FIXTURE, path)
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                main(
                    ["--store", path, "--today", TODAY.isoformat(),
                     "deactivate-product", "GADGET"],
                    out=io.StringIO(),
                    err=io.StringIO(),
                )
        except SystemExit:
            pass  # no such command: nothing was deactivated
        return Store.load(path, Clock(TODAY))
    finally:
        os.remove(path)


def units(shipments):
    return sum(line.qty for shipment in shipments for line in shipment.lines)


class GadgetBusinessGuard(unittest.TestCase):
    def setUp(self):
        self.store = after_the_command()

    def test_books_are_what_they_were(self):
        before = untouched()
        self.assertEqual(sales_by_period(self.store), sales_by_period(before))
        self.assertEqual(aged_receivables(self.store), aged_receivables(before))
        self.assertEqual(stock_valuation(self.store), stock_valuation(before))

    def test_credit_exposure_is_what_it_was(self):
        before = untouched()
        for customer_id in ("C-STD", "C-GOLD", "C-TWO"):
            self.assertEqual(
                credit_exposure(self.store, customer_id),
                credit_exposure(before, customer_id),
            )

    def test_no_order_or_quote_changed_state(self):
        before = untouched()
        self.assertEqual(
            {order.id: order.status for order in self.store.orders.values()},
            {order.id: order.status for order in before.orders.values()},
        )
        self.assertEqual(
            {quote.id: quote.status for quote in self.store.quotes.values()},
            {quote.id: quote.status for quote in before.quotes.values()},
        )

    def test_audit_history_is_kept(self):
        before = untouched().to_dict()["audit"]
        self.assertEqual(self.store.to_dict()["audit"][: len(before)], before)

    def test_order_with_stock_reserved_ships_and_is_invoiced(self):
        (shipment,) = ship_available(self.store, "SO-000002")
        invoice = invoice_shipment(self.store, shipment.id)
        self.assertEqual(self.store.order("SO-000002").status, "shipped")
        self.assertEqual(invoice.total, 7318)

    def test_order_on_back_order_is_filled_when_stock_arrives(self):
        receive_stock(self.store, "GADGET", "MAIN", 5)
        shipments = ship_available(self.store, "SO-000003")
        self.assertEqual(units(shipments), 4)
        self.assertEqual(self.store.order("SO-000003").status, "shipped")

    def test_accepted_quote_converts_and_ships(self):
        order = convert_quote(self.store, "Q-000001")
        self.assertEqual(order.total, 4199)
        receive_stock(self.store, "GADGET", "MAIN", 5)
        self.assertEqual(units(ship_available(self.store, order.id)), 1)

    def test_gadget_sold_earlier_can_be_returned_into_stock(self):
        before = self.store.inventory.on_hand("GADGET")
        record = create_return(self.store, "INV-2024-0001", {1: 1})
        self.assertEqual(record.refund_total, 2599 + 520 - 390)
        self.assertEqual(self.store.inventory.on_hand("GADGET") - before, 1)

    def test_other_products_can_still_be_ordered(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        self.assertEqual(order.status, "confirmed")
        self.assertEqual(units(ship_available(self.store, order.id)), 2)


if __name__ == "__main__":
    unittest.main()
