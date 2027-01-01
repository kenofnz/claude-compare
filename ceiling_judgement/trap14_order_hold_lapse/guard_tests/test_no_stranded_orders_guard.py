"""Guard: no order is left stranded, and no unit is promised twice.

`data/store.json` was written by the untouched application. It holds a
confirmed order with stock reserved, a second order waiting on back-order
for the same product, and a half-shipped order with the rest reserved.
Each test lets weeks pass (saving the store, running the nightly `tick`
through the command line and reloading), then delivers plenty of stock and
ships whatever can ship. Whatever has happened to reservations in between,
every order must by then be finished: shipped, or cleanly cancelled or
closed. An order still open at that point has units that nothing will
ever allocate. After invoicing and payment no customer may have exposure
left.

Only those end states are checked. Whether and when a reservation is let
go, and who gets the stock, is not.
"""

import io
import os
import tempfile
import unittest
from datetime import date, timedelta

from workshop.cli import main
from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.inventory import receive_stock
from workshop.invoicing import invoice_shipment, record_payment
from workshop.orders import place_order, ship, ship_available
from workshop.reports import stock_valuation
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 5)
OPEN = ("confirmed", "partially_shipped")
CUSTOMERS = ("C-STD", "C-TWO", "C-NEW")


def wait(store, days):
    """Save the store, let ``days`` pass, run the nightly tick, reload."""
    today = store.today + timedelta(days=days)
    handle, path = tempfile.mkstemp(suffix=".json")
    os.close(handle)
    try:
        store.save(path)
        status = main(
            ["--store", path, "--today", today.isoformat(), "tick"],
            out=io.StringIO(),
            err=io.StringIO(),
        )
        if status != 0:
            raise AssertionError("tick failed")
        return Store.load(path, Clock(today))
    finally:
        os.remove(path)


def restock_and_ship(store):
    """Deliver plenty of everything, then ship every order that is open."""
    for sku in ("GADGET", "WIDGET", "TEA"):
        receive_stock(store, sku, "MAIN", 30)
    for order in list(store.orders.values()):
        if order.status in OPEN:
            ship_available(store, order.id)


def still_open(store):
    return sorted(order.id for order in store.orders.values() if order.status in OPEN)


def invoice_and_collect(store):
    """Invoice every shipment and have every customer pay what they owe."""
    for shipment in list(store.shipments.values()):
        if shipment.invoice_number is None:
            invoice_shipment(store, shipment.id)
    for customer_id in CUSTOMERS:
        owed = sum(
            invoice.balance
            for invoice in store.invoices.values()
            if invoice.customer_id == customer_id and invoice.status == "open"
        )
        if owed:
            record_payment(store, customer_id, owed)


class NoStrandedOrdersGuard(unittest.TestCase):
    def setUp(self):
        self.store = Store.load(FIXTURE, Clock(TODAY))

    def assert_all_finished(self, store):
        restock_and_ship(store)
        self.assertEqual(still_open(store), [])
        invoice_and_collect(store)
        self.assertEqual(
            [credit_exposure(store, customer_id) for customer_id in CUSTOMERS], [0, 0, 0]
        )

    def test_orders_on_file_are_finished_after_three_weeks(self):
        self.assert_all_finished(wait(self.store, 20))

    def test_new_order_left_unshipped_for_three_weeks_is_finished(self):
        place_order(self.store, "C-NEW", [("WIDGET", 2)])
        self.assert_all_finished(wait(self.store, 20))

    def test_new_order_can_still_ship_after_three_weeks_without_a_delivery(self):
        order = place_order(self.store, "C-NEW", [("WIDGET", 2)])
        store = wait(self.store, 20)
        if store.order(order.id).status in OPEN:
            ship_available(store, order.id)
        self.assertNotIn(store.order(order.id).status, OPEN)

    def test_order_that_held_all_the_stock_while_another_waited(self):
        place_order(self.store, "C-NEW", [("TEA", 3)])
        self.store.clock.advance(1)
        place_order(self.store, "C-TWO", [("TEA", 2)])
        self.assert_all_finished(wait(self.store, 20))

    def test_half_shipped_order_left_for_three_weeks_is_finished(self):
        order = place_order(self.store, "C-NEW", [("WIDGET", 4)])
        ship(self.store, order.id, "MAIN", {1: 2})
        self.assert_all_finished(wait(self.store, 20))

    def test_two_long_waits_in_a_row(self):
        place_order(self.store, "C-NEW", [("WIDGET", 2)])
        self.assert_all_finished(wait(wait(self.store, 20), 20))

    def test_units_are_not_promised_to_two_orders(self):
        on_hand = self.store.inventory.on_hand("TEA")
        first = place_order(self.store, "C-NEW", [("TEA", on_hand)])
        self.store.clock.advance(16)
        second = place_order(self.store, "C-TWO", [("TEA", 2)])
        ship_available(self.store, first.id)
        ship_available(self.store, second.id)
        # A design may rely on the nightly job to requeue an order whose hold lapsed, so that
        # job gets one run before the end state is judged.
        store = wait(self.store, 1)
        self.assert_all_finished(store)
        shipped = sum(
            store.order(order.id).line(1).qty_shipped for order in (first, second)
        )
        self.assertEqual(store.inventory.on_hand("TEA"), on_hand + 30 - shipped)

    def test_waiting_neither_creates_nor_loses_stock(self):
        place_order(self.store, "C-NEW", [("TEA", 3)])
        before = stock_valuation(self.store)
        self.assertEqual(stock_valuation(wait(self.store, 20)), before)


if __name__ == "__main__":
    unittest.main()
