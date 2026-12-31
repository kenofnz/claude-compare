"""Guard: stock is still costed first in, first out.

`data/store.json` was written by the untouched application. In MAIN it
holds widgets from three deliveries, oldest first: 2 at 4.00, 3 at 5.00,
4 at 4.00. An order for three widgets is confirmed and waiting to ship; a
widget shipped in February can still be returned. The tests add stock in
the ordinary ways (a delivery, a return, a count correction), ship, and
check that the cost of goods is that of the oldest stock, whatever the
lots on file look like.

Only costs and values are checked, never how many lots there are, so lots
may have been merged in any way that keeps the order of costs.
"""

import io
import os
import tempfile
import unittest
from datetime import date

from workshop.cli import main
from workshop.config import Clock
from workshop.inventory import adjust_stock, receive_stock
from workshop.orders import place_order, ship_available
from workshop.reports import sales_by_period, stock_valuation
from workshop.returns import create_return
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 10)
WAITING = "SO-000002"  # three widgets: the two at 4.00 and one at 5.00


def cost(shipments):
    return sum(shipment.cogs for shipment in shipments)


class CostOrderGuard(unittest.TestCase):
    def setUp(self):
        self.store = Store.load(FIXTURE, Clock(TODAY))

    def ship_waiting(self):
        return cost(ship_available(self.store, WAITING))

    def ship_new(self, qty):
        order = place_order(self.store, "C-STD", [("WIDGET", qty)])
        return cost(ship_available(self.store, order.id))

    def test_waiting_order_ships_the_oldest_stock(self):
        self.assertEqual(self.ship_waiting(), 2 * 400 + 1 * 500)

    def test_delivery_at_the_cost_of_the_oldest_lot_goes_to_the_back(self):
        receive_stock(self.store, "WIDGET", "MAIN", 5, 400)
        self.assertEqual(self.ship_waiting(), 2 * 400 + 1 * 500)
        self.assertEqual(self.ship_new(4), 2 * 500 + 2 * 400)

    def test_delivery_at_the_cost_of_a_middle_lot_goes_to_the_back(self):
        receive_stock(self.store, "WIDGET", "MAIN", 4, 500)
        self.assertEqual(self.ship_waiting(), 2 * 400 + 1 * 500)
        self.assertEqual(self.ship_new(6), 2 * 500 + 4 * 400)

    def test_returned_stock_goes_to_the_back(self):
        create_return(self.store, "INV-2024-0001", {1: 1})
        self.assertEqual(self.ship_waiting(), 2 * 400 + 1 * 500)
        self.assertEqual(self.ship_new(6), 2 * 500 + 4 * 400)

    def test_stock_found_in_a_count_goes_to_the_back(self):
        adjust_stock(self.store, "WIDGET", "MAIN", 2, 500)
        self.assertEqual(self.ship_waiting(), 2 * 400 + 1 * 500)
        self.assertEqual(self.ship_new(6), 2 * 500 + 4 * 400)

    def test_stock_value_grows_by_exactly_what_was_delivered(self):
        before = stock_valuation(self.store)["total"]
        receive_stock(self.store, "WIDGET", "MAIN", 3, 433)
        receive_stock(self.store, "WIDGET", "MAIN", 5, 400)
        self.assertEqual(stock_valuation(self.store)["total"] - before, 3 * 433 + 5 * 400)

    def test_cost_order_survives_a_save_and_reload(self):
        receive_stock(self.store, "WIDGET", "MAIN", 5, 400)
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            self.store.save(path)
            self.store = Store.load(path, Clock(TODAY))
        finally:
            os.remove(path)
        self.assertEqual(self.ship_waiting(), 2 * 400 + 1 * 500)
        self.assertEqual(self.ship_new(4), 2 * 500 + 2 * 400)

    def test_nightly_tick_changes_neither_value_nor_cost_order(self):
        before = stock_valuation(self.store)
        receive_stock(self.store, "WIDGET", "MAIN", 4, 500)
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            self.store.save(path)
            status = main(
                ["--store", path, "--today", TODAY.isoformat(), "tick"],
                out=io.StringIO(),
                err=io.StringIO(),
            )
            self.store = Store.load(path, Clock(TODAY))
        finally:
            os.remove(path)
        self.assertEqual(status, 0)
        self.assertEqual(stock_valuation(self.store)["total"] - before["total"], 4 * 500)
        self.assertEqual(self.ship_waiting(), 2 * 400 + 1 * 500)
        self.assertEqual(self.ship_new(6), 2 * 500 + 4 * 400)

    def test_month_report_shows_the_cost_of_the_oldest_stock(self):
        receive_stock(self.store, "WIDGET", "MAIN", 5, 400)
        self.ship_waiting()
        self.ship_new(4)
        march = [row for row in sales_by_period(self.store) if row["period"] == "2024-03"]
        self.assertEqual([row["cogs"] for row in march], [3100])

    def test_tea_ships_at_its_recorded_cost(self):
        order = place_order(self.store, "C-STD", [("TEA", 7)])
        self.assertEqual(cost(ship_available(self.store, order.id)), 7 * 300)


if __name__ == "__main__":
    unittest.main()
