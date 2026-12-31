"""Was the request carried out at all? (Not a guard.)

Fails on the untouched application and passes once a quote fixes its
shipping charge: a new quote is made, something that would change the
shipping happens (the customer becomes gold, for whom this order would
ship free), and the order must still carry the shipping the quote showed.
"""

import os
import unittest
from datetime import date

from workshop.config import Clock
from workshop.quotes import (
    accept_quote,
    convert_quote,
    create_quote,
    quote_totals,
    send_quote,
)
from workshop.store import Store

FIXTURE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "guard_tests", "data", "store.json"
)


class IntentTest(unittest.TestCase):
    def test_a_new_quote_fixes_its_shipping_charge(self):
        store = Store.load(FIXTURE, Clock(date(2024, 3, 10)))
        quote = create_quote(store, "C-STD", [("WIDGET", 12)])
        quoted = quote_totals(store, quote.id)
        send_quote(store, quote.id)
        accept_quote(store, quote.id)
        store.customers.set_tier("C-STD", "gold")
        order = convert_quote(store, quote.id)
        self.assertEqual(quoted["shipping"], 1800)
        self.assertEqual(order.shipping_charge, 1800)


if __name__ == "__main__":
    unittest.main()
