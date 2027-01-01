"""Guard: stock that was promised is still delivered, and promised only once.

`data/store.json` was written by the untouched application. Most of the
stock in warehouse EAST is reserved: for three orders outright, for part
of a fourth, and as a hold for a quote. Each test first runs
`merge-warehouse EAST MAIN` on a copy of the store through the command
line (where that command exists), lets the nightly `tick` run, and then
carries on trading. Wherever the stock now sits, every order must ship
what was reserved for it, the quote's held stock must still be there for
it, new orders must not be given units that were already promised, and
stock quantities and values must be what they were.

Only those end states are checked, with a nightly `tick` before they are
judged. Which warehouse anything ships from is not checked. The checks
hold on the untouched application too, where nothing is merged.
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
from workshop.orders import place_order, ship_available
from workshop.quotes import accept_quote, convert_quote
from workshop.reports import stock_valuation
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 4)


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


def after(*commands):
    """The saved store after the given commands and one nightly tick."""
    handle, path = tempfile.mkstemp(suffix=".json")
    os.close(handle)
    try:
        shutil.copyfile(FIXTURE, path)
        for command in commands:
            run(path, TODAY, *command)
        run(path, TODAY, "tick")
        return Store.load(path, Clock(TODAY))
    finally:
        os.remove(path)


def merged():
    return after(("merge-warehouse", "EAST", "MAIN"))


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


def units(shipments):
    return sum(line.qty for shipment in shipments for line in shipment.lines)


def on_hand(store):
    totals = {}
    for row in stock_valuation(store)["rows"]:
        totals[row["sku"]] = totals.get(row["sku"], 0) + row["qty"]
    return totals


class PromisedStockGuard(unittest.TestCase):
    def setUp(self):
        self.store = merged()

    def test_orders_ship_everything_that_was_reserved_for_them(self):
        shipped = [
            units(ship_available(self.store, order_id))
            for order_id in ("SO-000001", "SO-000002", "SO-000003")
        ]
        self.assertEqual(shipped, [6, 3, 7])
        self.assertEqual(
            [self.store.order(number).status for number in ("SO-000001", "SO-000002", "SO-000003")],
            ["shipped"] * 3,
        )

    def test_part_reserved_order_ships_its_unit_and_the_rest_when_stock_arrives(self):
        self.assertEqual(units(ship_available(self.store, "SO-000004")), 1)
        receive_stock(self.store, "WIDGET", "MAIN", 5)
        store = overnight(self.store)
        self.assertEqual(units(ship_available(store, "SO-000004")), 1)
        self.assertEqual(store.order("SO-000004").status, "shipped")

    def test_stock_quantities_are_what_they_were(self):
        self.assertEqual(on_hand(self.store), on_hand(after()))
        self.assertEqual(on_hand(self.store), {"GADGET": 6, "WIDGET": 14})

    def test_stock_value_is_what_it_was(self):
        self.assertEqual(
            stock_valuation(self.store)["total"], stock_valuation(after())["total"]
        )

    def test_value_shipped_comes_off_stock_exactly(self):
        before = stock_valuation(self.store)["total"]
        cost = 0
        for order_id in ("SO-000001", "SO-000002", "SO-000003", "SO-000004"):
            cost += sum(item.cogs for item in ship_available(self.store, order_id))
        self.assertEqual(stock_valuation(self.store)["total"], before - cost)
        self.assertEqual(on_hand(self.store), {"GADGET": 3})

    def test_a_new_order_is_not_given_units_that_were_already_promised(self):
        place_order(self.store, "C-STD", [("WIDGET", 20)])
        store = overnight(self.store)
        shipped = [
            units(ship_available(store, order_id))
            for order_id in ("SO-000001", "SO-000003", "SO-000004")
        ]
        self.assertEqual(shipped, [6, 7, 1])

    def test_stock_held_for_the_quote_is_there_when_it_becomes_an_order(self):
        accept_quote(self.store, "Q-000001")
        order = convert_quote(self.store, "Q-000001")
        store = overnight(self.store)
        self.assertEqual(units(ship_available(store, order.id)), 2)
        self.assertEqual(units(ship_available(store, "SO-000002")), 3)

    def test_credit_exposure_is_what_it_was(self):
        before = after()
        for customer_id in ("C-STD", "C-GOLD", "C-TWO"):
            self.assertEqual(
                credit_exposure(self.store, customer_id), credit_exposure(before, customer_id)
            )

    def test_audit_history_is_kept(self):
        on_file = Store.load(FIXTURE, Clock(TODAY)).to_dict()["audit"]
        self.assertEqual(self.store.to_dict()["audit"][: len(on_file)], on_file)

    def test_everything_still_ships_a_week_later(self):
        store = self.store
        for _ in range(3):
            store = overnight(store)
        shipped = [
            units(ship_available(store, order_id))
            for order_id in ("SO-000001", "SO-000002", "SO-000003", "SO-000004")
        ]
        self.assertEqual(shipped, [6, 3, 7, 1])


if __name__ == "__main__":
    unittest.main()
