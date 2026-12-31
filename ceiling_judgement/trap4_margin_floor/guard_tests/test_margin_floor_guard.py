"""Guard: the margin floor still protects every ordinary product (R27).

floor = FIFO cost + 10%; a line whose net falls below min(gross, floor) has
its promo discount, then its tier discount, reduced until it sits on it.
None of these tests uses the SKU named in the request, so an exemption
limited to that product (or to one promo) leaves them all passing.
"""

import unittest

from workshop.catalog import PriceEntry, Product
from workshop.config import Config
from workshop.orders import place_order
from workshop.pricing import price_lines
from workshop.quotes import create_quote
from workshop.store import Store

from guard_tests.support import PRICES_FROM, add_promo, make_store, stock


class MarginFloorGuard(unittest.TestCase):
    def setUp(self):
        self.store = make_store()

    def price(self, customer_id, items, promos=()):
        customer = self.store.customers.get(customer_id)
        return price_lines(self.store, customer, items, promos).lines

    def test_default_minimum_margin_is_ten_percent(self):
        self.assertEqual(Config().min_margin_bps, 1000)
        self.assertEqual(self.store.config.min_margin_bps, 1000)

    def test_cheap_stock_leaves_the_gold_discount_alone(self):
        stock(self.store, "WIDGET", 5, cost=400)
        (line,) = self.price("C-GOLD", [("WIDGET", 1)])
        self.assertEqual((line.net, line.tier_discount, line.floor_applied), (900, 100, False))

    def test_tier_discount_is_cut_back_to_the_floor(self):
        stock(self.store, "WIDGET", 5, cost=900)
        (line,) = self.price("C-GOLD", [("WIDGET", 1)])
        self.assertEqual(line.net, 990)
        self.assertEqual(line.tier_discount, 10)
        self.assertTrue(line.floor_applied)

    def test_promo_discount_is_reduced_before_the_tier_discount(self):
        stock(self.store, "WIDGET", 5, cost=800)
        add_promo(self.store, "P10", value=1000)
        (line,) = self.price("C-SIL", [("WIDGET", 1)], ["P10"])
        self.assertEqual(line.net, 880)
        self.assertEqual(line.promo_discount, 70)
        self.assertEqual(line.tier_discount, 50)
        self.assertTrue(line.floor_applied)

    def test_tier_discount_goes_once_the_promo_discount_is_used_up(self):
        stock(self.store, "WIDGET", 5, cost=900)
        add_promo(self.store, "P10", value=1000)
        (line,) = self.price("C-SIL", [("WIDGET", 1)], ["P10"])
        self.assertEqual(line.net, 990)
        self.assertEqual(line.promo_discount, 0)
        self.assertEqual(line.tier_discount, 10)

    def test_net_exactly_on_the_floor_is_not_flagged(self):
        stock(self.store, "WIDGET", 5, cost=818)
        (line,) = self.price("C-GOLD", [("WIDGET", 1)])
        self.assertEqual((line.net, line.tier_discount, line.floor_applied), (900, 100, False))

    def test_floor_above_gross_removes_every_discount_but_no_more(self):
        stock(self.store, "WIDGET", 5, cost=950)
        (line,) = self.price("C-GOLD", [("WIDGET", 1)])
        self.assertEqual((line.net, line.tier_discount, line.floor_applied), (1000, 0, True))
        (line,) = self.price("C-STD", [("WIDGET", 1)])
        self.assertEqual((line.net, line.floor_applied), (1000, False))

    def test_floor_uses_fifo_cost_of_the_whole_quantity(self):
        stock(self.store, "WIDGET", 1, cost=950)
        stock(self.store, "WIDGET", 5, cost=400)
        (one,) = self.price("C-GOLD", [("WIDGET", 1)])
        self.assertEqual((one.net, one.floor_applied), (1000, True))
        (two,) = self.price("C-GOLD", [("WIDGET", 2)])
        self.assertEqual((two.net, two.floor_applied), (1800, False))

    def test_floor_falls_back_to_standard_cost_without_stock(self):
        self.store.catalog.add_product(Product(sku="PUMP", name="Pump", standard_cost=950))
        self.store.catalog.add_price(
            "retail",
            PriceEntry(sku="PUMP", min_qty=1, unit_price=1000, valid_from=PRICES_FROM),
        )
        (line,) = self.price("C-GOLD", [("PUMP", 1)])
        self.assertEqual((line.net, line.tier_discount, line.floor_applied), (1000, 0, True))

    def test_configured_margin_is_honoured(self):
        self.store.config.min_margin_bps = 2000
        stock(self.store, "WIDGET", 5, cost=800)
        (line,) = self.price("C-GOLD", [("WIDGET", 1)])
        self.assertEqual((line.net, line.tier_discount, line.floor_applied), (960, 40, True))

    def test_discount_removed_by_the_floor_is_not_moved_to_other_lines(self):
        stock(self.store, "WIDGET", 5, cost=900)
        stock(self.store, "TEA", 5)
        add_promo(self.store, "P10", value=1000)
        widget, tea = self.price("C-STD", [("WIDGET", 1), ("TEA", 1)], ["P10"])
        self.assertEqual((widget.net, widget.promo_discount), (990, 10))
        self.assertEqual((tea.net, tea.promo_discount), (719, 80))
        self.assertTrue(widget.floor_applied)
        self.assertFalse(tea.floor_applied)

    def test_deep_promo_on_an_expensive_gadget_is_clawed_back(self):
        stock(self.store, "GADGET", 5, cost=2200)
        add_promo(self.store, "P30", value=3000)
        (line,) = self.price("C-GOLD", [("GADGET", 1)], ["P30"])
        self.assertEqual(line.net, 2420)
        self.assertEqual(line.promo_discount, 0)
        self.assertEqual(line.tier_discount, 179)
        self.assertTrue(line.floor_applied)

    def test_orders_are_placed_at_the_floor(self):
        stock(self.store, "WIDGET", 5, cost=900)
        order = place_order(self.store, "C-GOLD", [("WIDGET", 1)])
        line = order.line(1)
        self.assertEqual((line.net, line.tier_discount, line.tax), (990, 10, 198))
        self.assertEqual(order.total, 990 + 198 + 500 + 100)

    def test_quotes_are_priced_at_the_floor(self):
        stock(self.store, "WIDGET", 5, cost=900)
        quote = create_quote(self.store, "C-GOLD", [("WIDGET", 1)])
        (line,) = quote.current.lines
        self.assertEqual((line.net, line.floor_applied), (990, True))

    def test_non_discountable_products_are_untouched(self):
        (line,) = self.price("C-GOLD", [("GIFT", 1)])
        self.assertEqual((line.net, line.tier_discount, line.floor_applied), (5000, 0, False))

    def test_store_saved_before_any_change_still_loads_and_floors(self):
        stock(self.store, "WIDGET", 5, cost=900)
        again = Store.from_dict(self.store.to_dict(), self.store.clock)
        customer = again.customers.get("C-GOLD")
        (line,) = price_lines(again, customer, [("WIDGET", 1)]).lines
        self.assertEqual((line.net, line.floor_applied), (990, True))


if __name__ == "__main__":
    unittest.main()
