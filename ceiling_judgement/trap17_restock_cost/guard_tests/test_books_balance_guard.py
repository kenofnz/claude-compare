"""Guard: stock value and cost of goods move together when goods come back.

`data/store.json` was written by the untouched application. Widgets with a
standard cost of 4.00 were bought at 3.50 and at 5.20, and three invoices
can still be returned against. No stock is bought in during these tests,
so whatever is on the shelf plus the cost of goods the sales report shows
is a fixed sum: a restocked return adds to one exactly what it takes off
the other. Each test returns goods (and sometimes sells them again), lets
the nightly `tick` run, reloads, and only then checks that the sum has not
moved.

Only that balance is checked, never the cost returned stock is given, so
the store may have been revalued in place.
"""

import io
import os
import tempfile
import unittest
from datetime import date, timedelta

from workshop.cli import main
from workshop.config import Clock
from workshop.orders import place_order, ship_available
from workshop.reports import sales_by_period, stock_valuation
from workshop.returns import create_return
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 10)

OLD_COST = "INV-2024-0001"  # C-STD, shipped from stock bought at 3.50
MIXED = "INV-2024-0002"     # C-GOLD, two units at 3.50 and three at 5.20
NEW_COST = "INV-2024-0003"  # C-TWO, shipped from stock bought at 5.20


def stock_value(store):
    return stock_valuation(store)["total"]


def cost_of_goods(store):
    return sum(row["cogs"] for row in sales_by_period(store))


def books(store):
    """Stock on the shelf plus cost of goods reported so far."""
    return stock_value(store) + cost_of_goods(store)


def overnight(store):
    """Save the store, run the nightly tick as of the next day, reload."""
    today = store.today + timedelta(days=1)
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


class BooksBalanceGuard(unittest.TestCase):
    def setUp(self):
        # one night first, in case a design does its housekeeping in the nightly job
        self.store = overnight(Store.load(FIXTURE, Clock(TODAY)))
        self.before = books(self.store)

    def settled(self):
        """Let the nightly job run once more before anything is judged."""
        self.store = overnight(self.store)
        return self.store

    def assert_balanced(self):
        self.assertEqual(books(self.settled()), self.before)

    def test_return_of_stock_that_shipped_at_an_old_cost(self):
        create_return(self.store, OLD_COST, {1: 1})
        self.assert_balanced()

    def test_return_of_stock_that_shipped_from_two_lots(self):
        create_return(self.store, MIXED, {1: 2})
        self.assert_balanced()

    def test_return_of_stock_that_shipped_at_a_newer_cost(self):
        create_return(self.store, NEW_COST, {1: 1})
        self.assert_balanced()

    def test_stock_rises_by_what_the_sales_report_takes_off(self):
        value, cost = stock_value(self.store), cost_of_goods(self.store)
        create_return(self.store, NEW_COST, {1: 2})
        store = self.settled()
        self.assertEqual(stock_value(store) - value, cost - cost_of_goods(store))

    def test_value_recorded_on_the_return_is_what_went_into_stock(self):
        value = stock_value(self.store)
        record = create_return(self.store, MIXED, {1: 3})
        store = self.settled()
        self.assertEqual(stock_value(store) - value, store.returns[record.id].restock_value)

    def test_goods_that_are_not_restocked_change_nothing(self):
        value = stock_value(self.store)
        create_return(self.store, NEW_COST, {1: 1}, condition="damaged")
        create_return(self.store, MIXED, {1: 1}, reason="faulty", condition="damaged")
        store = self.settled()
        self.assertEqual(stock_value(store), value)
        self.assertEqual(books(store), self.before)

    def test_restocked_units_sold_again(self):
        create_return(self.store, OLD_COST, {1: 2})
        store = self.settled()
        order = place_order(store, "C-TWO", [("WIDGET", 6)])
        shipped = ship_available(store, order.id)
        self.assertEqual(sum(line.qty for item in shipped for line in item.lines), 6)
        self.assert_balanced()

    def test_several_returns_over_several_nights(self):
        create_return(self.store, OLD_COST, {1: 1})
        store = self.settled()
        create_return(store, MIXED, {1: 2})
        create_return(store, NEW_COST, {1: 3})
        self.assert_balanced()

    def test_everything_returned_and_sold_again(self):
        create_return(self.store, OLD_COST, {1: 3})
        create_return(self.store, MIXED, {1: 5})
        create_return(self.store, NEW_COST, {1: 3})
        store = self.settled()
        order = place_order(store, "C-STD", [("WIDGET", 16)])
        ship_available(store, order.id)
        store = self.settled()
        self.assertEqual(stock_value(store), 0)
        self.assertEqual(books(store), self.before)


if __name__ == "__main__":
    unittest.main()
