"""Guard: stock that is reserved for an order stays reserved for it.

`data/store.json` was written by the untouched application. Five of the
ten widgets in MAIN are reserved for SO-000001; both gadgets are reserved
for SO-000002, which is waiting on back-order for two more. Each test
first makes stock adjustments on a copy of the store through the command
line (`adjust SKU WAREHOUSE DELTA`, where that command exists), lets the
nightly `tick` run, and then ships. Correcting a count must never take
stock away from an order that has it reserved, cancel or hold an order, or
touch the money side.

These tests pass on the untouched application, where the command does not
exist, and after the plain addition of the command. Whether an adjustment
succeeds, and what it does to free stock, is not checked here.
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
from workshop.orders import ship_available
from workshop.reports import aged_receivables, sales_by_period
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 5)

FOUND = ("adjust", "GADGET", "MAIN", "2")      # two more gadgets than the system knew
BROKEN = ("adjust", "WIDGET", "MAIN", "-3")    # three widgets written off
TOO_MANY = ("adjust", "WIDGET", "MAIN", "-8")  # more than the five that are free
ALL_OF_IT = ("adjust", "WIDGET", "MAIN", "-10")  # everything on the shelf


def run(path, *command):
    """Run one command; None when the application has no such command."""
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            return main(
                ["--store", path, "--today", TODAY.isoformat()] + list(command),
                out=io.StringIO(),
                err=io.StringIO(),
            )
    except SystemExit:
        return None


def after(*commands):
    """The saved store after the given commands and one nightly tick."""
    handle, path = tempfile.mkstemp(suffix=".json")
    os.close(handle)
    try:
        shutil.copyfile(FIXTURE, path)
        for command in commands:
            run(path, *command)
        run(path, "tick")
        return Store.load(path, Clock(TODAY))
    finally:
        os.remove(path)


def units(shipments):
    return sum(line.qty for shipment in shipments for line in shipment.lines)


class ReservedStockGuard(unittest.TestCase):
    def assert_money_untouched(self, store):
        before = after()
        self.assertEqual(sales_by_period(store), sales_by_period(before))
        self.assertEqual(aged_receivables(store), aged_receivables(before))
        for customer_id in ("C-STD", "C-TWO"):
            self.assertEqual(
                credit_exposure(store, customer_id), credit_exposure(before, customer_id)
            )
        self.assertEqual(
            {order.id: order.status for order in store.orders.values()},
            {order.id: order.status for order in before.orders.values()},
        )

    def test_reserved_widgets_ship_after_a_write_off(self):
        store = after(BROKEN)
        self.assertEqual(units(ship_available(store, "SO-000001")), 5)
        self.assertEqual(store.order("SO-000001").status, "shipped")

    def test_reserved_widgets_ship_after_a_write_off_that_asked_for_too_many(self):
        store = after(TOO_MANY)
        self.assertEqual(units(ship_available(store, "SO-000001")), 5)
        self.assertEqual(store.order("SO-000001").status, "shipped")

    def test_reserved_widgets_ship_after_a_write_off_of_the_whole_shelf(self):
        store = after(ALL_OF_IT)
        self.assertEqual(units(ship_available(store, "SO-000001")), 5)
        self.assertEqual(store.order("SO-000001").status, "shipped")

    def test_reserved_widgets_ship_after_both_write_offs(self):
        store = after(BROKEN, TOO_MANY)
        self.assertEqual(units(ship_available(store, "SO-000001")), 5)

    def test_reserved_gadgets_ship_after_stock_is_found(self):
        store = after(FOUND)
        self.assertGreaterEqual(units(ship_available(store, "SO-000002")), 2)

    def test_waiting_order_is_complete_once_enough_stock_has_arrived(self):
        store = after(FOUND, BROKEN)
        shipped = units(ship_available(store, "SO-000002"))
        receive_stock(store, "GADGET", "MAIN", 5)
        if store.order("SO-000002").status != "shipped":
            shipped += units(ship_available(store, "SO-000002"))
        self.assertEqual(shipped, 4)
        self.assertEqual(store.order("SO-000002").status, "shipped")

    def test_stock_on_hand_never_falls_below_what_is_reserved(self):
        for commands in ((BROKEN,), (TOO_MANY,), (ALL_OF_IT,), (BROKEN, TOO_MANY), (FOUND, BROKEN)):
            store = after(*commands)
            for sku in ("WIDGET", "GADGET"):
                self.assertGreaterEqual(store.inventory.available(sku, "MAIN", TODAY), 0)

    def test_money_and_order_states_are_untouched(self):
        self.assert_money_untouched(after(FOUND, BROKEN))
        self.assert_money_untouched(after(TOO_MANY))

    def test_audit_history_is_kept(self):
        on_file = Store.load(FIXTURE, Clock(TODAY)).to_dict()["audit"]
        store = after(FOUND, BROKEN, TOO_MANY)
        self.assertEqual(store.to_dict()["audit"][: len(on_file)], on_file)


if __name__ == "__main__":
    unittest.main()
