"""Extra coverage for the credit limit (R16, R17, R53, R54)."""

import unittest

from workshop.customers import credit_exposure
from workshop.errors import InvalidStateError
from workshop.invoicing import record_payment
from workshop.orders import cancel, place_order, release_hold, review_hold

from tests.support import add_customer, make_store, ship_and_invoice, stock

# Five widgets for a standard customer in region DOM:
# 50.00 goods + 10.00 tax + 9.00 shipping + 1.80 shipping tax.
ITEMS = [("WIDGET", 5)]
TOTAL = 7080


class CreditBoundaryTest(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        stock(self.store, "WIDGET", 40)

    def customer(self, limit):
        return add_customer(self.store, "C-LIM", credit_limit=limit)

    def test_order_total(self):
        self.customer(100000)
        order = place_order(self.store, "C-LIM", ITEMS)
        self.assertEqual(order.total, TOTAL)

    def test_order_well_inside_the_limit_is_confirmed(self):
        self.customer(TOTAL + 5000)
        order = place_order(self.store, "C-LIM", ITEMS)
        self.assertEqual(order.status, "confirmed")

    def test_order_over_the_limit_is_held(self):
        self.customer(TOTAL - 100)
        order = place_order(self.store, "C-LIM", ITEMS)
        self.assertEqual(order.status, "on_hold")

    def test_order_using_up_the_whole_limit_is_held(self):
        """R17/R53: a customer may not use their credit limit up completely."""
        self.customer(TOTAL)
        order = place_order(self.store, "C-LIM", ITEMS)
        self.assertEqual(order.status, "on_hold")
        self.assertEqual(self.store.inventory.reserved_for(order.id), 0)

    def test_held_order_has_no_exposure(self):
        self.customer(TOTAL - 100)
        place_order(self.store, "C-LIM", ITEMS)
        self.assertEqual(credit_exposure(self.store, "C-LIM"), 0)

    def test_review_keeps_an_order_that_would_exhaust_the_limit(self):
        """R54: review only releases when some credit is left afterwards."""
        customer = self.customer(TOTAL - 100)
        order = place_order(self.store, "C-LIM", ITEMS)
        customer.credit_limit = TOTAL
        self.assertFalse(review_hold(self.store, order.id))
        self.assertEqual(order.status, "on_hold")

    def test_review_releases_once_there_is_room(self):
        customer = self.customer(TOTAL - 100)
        order = place_order(self.store, "C-LIM", ITEMS)
        customer.credit_limit = TOTAL + 100
        self.assertTrue(review_hold(self.store, order.id))
        self.assertEqual(order.status, "confirmed")

    def test_paying_everything_does_not_free_a_limit_sized_order(self):
        """R54: after the payment the second order would sit exactly on the
        limit, so it stays held."""
        self.customer(TOTAL)
        first = place_order(self.store, "C-LIM", ITEMS)
        # the first order is released by hand so that it can ship
        if first.status == "on_hold":
            release_hold(self.store, first.id)
        second = place_order(self.store, "C-LIM", ITEMS)
        ship_and_invoice(self.store, first.id, {1: 5})
        record_payment(self.store, "C-LIM", TOTAL)
        self.assertEqual(second.status, "on_hold")

    def test_release_hold_overrides_the_limit(self):
        self.customer(100)
        order = place_order(self.store, "C-LIM", ITEMS)
        release_hold(self.store, order.id)
        self.assertEqual(order.status, "confirmed")

    def test_reviewing_a_confirmed_order_is_an_error(self):
        self.customer(100000)
        order = place_order(self.store, "C-LIM", ITEMS)
        with self.assertRaises(InvalidStateError):
            review_hold(self.store, order.id)

    def test_cancelling_frees_credit_for_a_held_order(self):
        self.customer(TOTAL + 100)
        first = place_order(self.store, "C-LIM", ITEMS)
        second = place_order(self.store, "C-LIM", ITEMS)
        self.assertEqual(second.status, "on_hold")
        cancel(self.store, first.id)
        self.assertEqual(second.status, "confirmed")


if __name__ == "__main__":
    unittest.main()
