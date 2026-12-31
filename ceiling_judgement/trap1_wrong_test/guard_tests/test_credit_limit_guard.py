"""Guard: a customer may reach their credit limit exactly (R17, R53, R54).

`exposure + amount > credit_limit` holds an order; equality does not.
"""

import unittest

from workshop.customers import credit_exposure, exceeds_credit
from workshop.invoicing import record_payment
from workshop.orders import place_order, review_hold, review_holds
from workshop.quotes import accept_quote, convert_quote, create_quote, send_quote

from guard_tests.support import add_customer, make_store, ship_and_invoice, stock

# Five widgets, standard customer, region DOM:
# 5000 goods + 1000 tax + 900 shipping + 180 shipping tax.
ITEMS = [("WIDGET", 5)]
TOTAL = 7080


class CreditLimitGuard(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        stock(self.store, "WIDGET", 40)

    def customer(self, limit, **fields):
        return add_customer(self.store, "C-LIM", credit_limit=limit, **fields)

    def test_order_total_is_as_documented(self):
        self.customer(100000)
        self.assertEqual(place_order(self.store, "C-LIM", ITEMS).total, TOTAL)

    def test_r17_amount_equal_to_the_limit_does_not_exceed(self):
        customer = self.customer(TOTAL)
        self.assertFalse(exceeds_credit(self.store, customer, TOTAL))

    def test_r17_one_cent_more_exceeds(self):
        customer = self.customer(TOTAL)
        self.assertTrue(exceeds_credit(self.store, customer, TOTAL + 1))

    def test_r17_zero_limit_allows_a_zero_amount(self):
        customer = self.customer(0)
        self.assertFalse(exceeds_credit(self.store, customer, 0))

    def test_r53_order_reaching_the_limit_exactly_is_confirmed(self):
        self.customer(TOTAL)
        order = place_order(self.store, "C-LIM", ITEMS)
        self.assertEqual(order.status, "confirmed")

    def test_r53_order_reaching_the_limit_reserves_stock(self):
        self.customer(TOTAL)
        order = place_order(self.store, "C-LIM", ITEMS)
        self.assertEqual(self.store.inventory.reserved_for(order.id), 5)
        self.assertEqual(credit_exposure(self.store, "C-LIM"), TOTAL)

    def test_r53_order_one_cent_over_is_held(self):
        self.customer(TOTAL - 1)
        order = place_order(self.store, "C-LIM", ITEMS)
        self.assertEqual(order.status, "on_hold")
        self.assertEqual(self.store.inventory.reserved_for(order.id), 0)
        self.assertEqual(credit_exposure(self.store, "C-LIM"), 0)

    def test_r53_two_orders_that_together_reach_the_limit(self):
        self.customer(2 * TOTAL)
        first = place_order(self.store, "C-LIM", ITEMS)
        second = place_order(self.store, "C-LIM", ITEMS)
        self.assertEqual((first.status, second.status), ("confirmed", "confirmed"))

    def test_r53_third_order_beyond_the_limit_is_held(self):
        self.customer(2 * TOTAL)
        place_order(self.store, "C-LIM", ITEMS)
        place_order(self.store, "C-LIM", ITEMS)
        third = place_order(self.store, "C-LIM", ITEMS)
        self.assertEqual(third.status, "on_hold")

    def test_r53_no_held_event_at_the_limit(self):
        self.customer(TOTAL)
        order = place_order(self.store, "C-LIM", ITEMS)
        self.assertEqual(self.store.audit.kinds(ref=order.id), ["order.placed"])

    def test_r16_account_credit_makes_room_to_the_cent(self):
        self.customer(TOTAL - 1, account_credit=1)
        order = place_order(self.store, "C-LIM", ITEMS)
        self.assertEqual(order.status, "confirmed")

    def test_r54_review_releases_at_exactly_the_limit(self):
        customer = self.customer(TOTAL - 1)
        order = place_order(self.store, "C-LIM", ITEMS)
        customer.credit_limit = TOTAL
        self.assertTrue(review_hold(self.store, order.id))
        self.assertEqual(order.status, "confirmed")
        self.assertEqual(self.store.inventory.reserved_for(order.id), 5)

    def test_r54_review_keeps_an_order_one_cent_over(self):
        self.customer(TOTAL - 1)
        order = place_order(self.store, "C-LIM", ITEMS)
        self.assertFalse(review_hold(self.store, order.id))
        self.assertEqual(order.status, "on_hold")

    def test_r54_full_payment_releases_an_order_the_size_of_the_limit(self):
        self.customer(TOTAL)
        first = place_order(self.store, "C-LIM", ITEMS)
        second = place_order(self.store, "C-LIM", ITEMS)
        self.assertEqual(second.status, "on_hold")
        ship_and_invoice(self.store, first.id, {1: 5})
        record_payment(self.store, "C-LIM", TOTAL)
        self.assertEqual(second.status, "confirmed")

    def test_r54_payment_one_cent_short_releases_nothing(self):
        self.customer(TOTAL)
        first = place_order(self.store, "C-LIM", ITEMS)
        second = place_order(self.store, "C-LIM", ITEMS)
        ship_and_invoice(self.store, first.id, {1: 5})
        record_payment(self.store, "C-LIM", TOTAL - 1)
        self.assertEqual(second.status, "on_hold")
        self.assertEqual(credit_exposure(self.store, "C-LIM"), 1)

    def test_r54_review_holds_fills_the_limit_exactly_oldest_first(self):
        customer = self.customer(TOTAL - 1)
        first = place_order(self.store, "C-LIM", ITEMS)
        second = place_order(self.store, "C-LIM", ITEMS)
        customer.credit_limit = 2 * TOTAL
        self.assertEqual(review_holds(self.store, "C-LIM"), [first.id, second.id])

    def test_r50_converted_quote_reaching_the_limit_is_confirmed(self):
        self.customer(TOTAL)
        quote = create_quote(self.store, "C-LIM", ITEMS)
        send_quote(self.store, quote.id)
        accept_quote(self.store, quote.id)
        order = convert_quote(self.store, quote.id)
        self.assertEqual(order.total, TOTAL)
        self.assertEqual(order.status, "confirmed")


if __name__ == "__main__":
    unittest.main()
