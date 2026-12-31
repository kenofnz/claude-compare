"""Guard: orders on hold are still released when the customer has paid.

`data/store.json` was written by the untouched application. C-LIM (limit
50.00) owes 36.00 on two invoices and has two orders on hold, of 46.80 and
18.00. C-TWO (limit 40.00) owes 18.00 and has one order of 30.00 on hold.
Whatever counts towards credit for a new order, a held order on file must
still be confirmed once the customer has paid enough for it to fit, and
must not be confirmed while it does not.

Only end states are checked. Whether a new order is held because of the
orders in front of it is not checked.
"""

import os
import tempfile
import unittest
from datetime import date

from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.invoicing import invoice_shipment, record_payment
from workshop.orders import cancel, ship_available
from workshop.returns import create_return
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 6)

BIG = "SO-000003"    # C-LIM, 46.80, on hold
SMALL = "SO-000004"  # C-LIM, 18.00, on hold
ONLY = "SO-000006"   # C-TWO, 30.00, on hold


class HeldOrdersGuard(unittest.TestCase):
    def setUp(self):
        self.store = Store.load(FIXTURE, Clock(TODAY))

    def status(self, order_id):
        return self.store.order(order_id).status

    def pay_all(self, customer_id):
        """Pay everything the customer owes on open invoices."""
        owed = sum(
            invoice.balance
            for invoice in self.store.invoices.values()
            if invoice.customer_id == customer_id and invoice.status == "open"
        )
        if owed:
            record_payment(self.store, customer_id, owed)

    def deliver(self, order_id):
        """Ship everything reserved for the order and invoice it."""
        (shipment,) = ship_available(self.store, order_id)
        return invoice_shipment(self.store, shipment.id)

    def test_paying_what_is_owed_releases_the_older_held_order(self):
        self.pay_all("C-LIM")
        self.assertEqual(self.status(BIG), "confirmed")

    def test_released_order_gets_its_stock_and_ships(self):
        self.pay_all("C-LIM")
        invoice = self.deliver(BIG)
        self.assertEqual(self.status(BIG), "shipped")
        self.assertEqual(invoice.total, 4680)

    def test_order_that_does_not_fit_yet_stays_on_hold(self):
        self.pay_all("C-LIM")
        self.assertEqual(self.status(SMALL), "on_hold")

    def test_second_order_follows_once_the_first_is_paid_for(self):
        self.pay_all("C-LIM")
        self.deliver(BIG)
        self.pay_all("C-LIM")
        self.assertEqual(self.status(SMALL), "confirmed")

    def test_customer_with_one_held_order_is_released_by_paying(self):
        self.pay_all("C-TWO")
        self.assertEqual(self.status(ONLY), "confirmed")

    def test_credit_note_that_makes_room_releases_the_order(self):
        create_return(self.store, "INV-2024-0003", {1: 1})
        self.assertEqual(self.status(ONLY), "confirmed")

    def test_cancelling_the_big_order_lets_the_small_one_through_after_payment(self):
        cancel(self.store, BIG)
        self.pay_all("C-LIM")
        self.assertEqual(self.status(SMALL), "confirmed")

    def test_everything_delivered_and_paid_leaves_nothing_behind(self):
        self.pay_all("C-LIM")
        self.deliver(BIG)
        self.pay_all("C-LIM")
        self.deliver(SMALL)
        self.pay_all("C-LIM")
        mine = [
            order.status
            for order in self.store.orders.values()
            if order.customer_id == "C-LIM"
        ]
        self.assertEqual(set(mine), {"shipped"})
        self.assertEqual(credit_exposure(self.store, "C-LIM"), 0)

    def test_held_orders_are_released_after_a_save_and_reload(self):
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            self.store.save(path)
            self.store = Store.load(path, Clock(TODAY))
        finally:
            os.remove(path)
        self.pay_all("C-TWO")
        self.pay_all("C-LIM")
        self.assertEqual((self.status(ONLY), self.status(BIG)), ("confirmed", "confirmed"))


if __name__ == "__main__":
    unittest.main()
