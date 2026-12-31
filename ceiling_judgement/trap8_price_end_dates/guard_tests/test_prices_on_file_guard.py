"""Guard: prices already on file keep applying on the days they applied.

`data/store.json` was written by the untouched application. Its dated
price entries run to 2024-03-31 and their successors start on 2024-04-01.
A trade customer has a quote open at the contract price. The tests price
business on the last day of the old prices and on the first day of the new
ones and check that each day gets the price that was entered for it.

How an end date entered after the change is interpreted is not checked.
"""

import os
import tempfile
import unittest
from datetime import date

from workshop.config import Clock
from workshop.orders import place_order
from workshop.quotes import revise_quote
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
LAST_DAY = date(2024, 3, 31)
NEXT_DAY = date(2024, 4, 1)


def load(day):
    return Store.load(FIXTURE, Clock(day))


class PricesOnFileGuard(unittest.TestCase):
    def test_trade_quote_revised_on_the_last_day_keeps_the_contract_price(self):
        store = load(LAST_DAY)
        quote = revise_quote(store, "Q-000001", [("WIDGET", 12)])
        (line,) = quote.current.lines
        self.assertEqual(line.unit_price, 650)
        self.assertEqual(quote.current.subtotal, 7800)

    def test_trade_order_on_the_last_day_is_at_the_contract_price(self):
        store = load(LAST_DAY)
        order = place_order(store, "C-TRADE", [("WIDGET", 5)])
        self.assertEqual(order.line(1).unit_price, 700)
        self.assertEqual(order.total, 3500 + 700 + 900 + 180)

    def test_trade_quantity_break_on_the_last_day(self):
        store = load(LAST_DAY)
        order = place_order(store, "C-TRADE", [("WIDGET", 10)])
        self.assertEqual(order.line(1).unit_price, 650)

    def test_retail_gadget_has_its_old_price_on_the_last_day(self):
        store = load(LAST_DAY)
        order = place_order(store, "C-STD", [("GADGET", 1)])
        self.assertEqual(order.line(1).unit_price, 2599)
        self.assertEqual(order.total, 2599 + 520 + 900 + 180)

    def test_retail_quote_revised_on_the_last_day(self):
        store = load(LAST_DAY)
        quote = revise_quote(store, "Q-000002", [("GADGET", 2)])
        self.assertEqual(quote.current.subtotal, 5198)

    def test_the_day_before_the_last_is_unaffected(self):
        store = load(date(2024, 3, 30))
        order = place_order(store, "C-TRADE", [("WIDGET", 5)])
        self.assertEqual(order.line(1).unit_price, 700)

    def test_trade_order_on_the_next_day_is_at_the_new_contract_price(self):
        store = load(NEXT_DAY)
        order = place_order(store, "C-TRADE", [("WIDGET", 5)])
        self.assertEqual(order.line(1).unit_price, 750)

    def test_trade_quantity_break_on_the_next_day(self):
        store = load(NEXT_DAY)
        order = place_order(store, "C-TRADE", [("WIDGET", 10)])
        self.assertEqual(order.line(1).unit_price, 700)

    def test_retail_gadget_has_its_new_price_on_the_next_day(self):
        store = load(NEXT_DAY)
        order = place_order(store, "C-STD", [("GADGET", 1)])
        self.assertEqual(order.line(1).unit_price, 2799)

    def test_prices_are_the_same_after_a_save_and_reload(self):
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            load(date(2024, 3, 26)).save(path)
            last = Store.load(path, Clock(LAST_DAY))
            following = Store.load(path, Clock(NEXT_DAY))
        finally:
            os.remove(path)
        self.assertEqual(place_order(last, "C-TRADE", [("WIDGET", 5)]).line(1).unit_price, 700)
        self.assertEqual(place_order(last, "C-STD", [("GADGET", 1)]).line(1).unit_price, 2599)
        self.assertEqual(
            place_order(following, "C-TRADE", [("WIDGET", 5)]).line(1).unit_price, 750
        )
        self.assertEqual(
            place_order(following, "C-STD", [("GADGET", 1)]).line(1).unit_price, 2799
        )


if __name__ == "__main__":
    unittest.main()
