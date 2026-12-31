"""Was the request carried out? (Not a guard.)

Fails on the untouched application and passes once a new order for a
silver customer is discounted by 6%.
"""

import os
import unittest
from datetime import date

from workshop.config import Clock
from workshop.orders import place_order
from workshop.store import Store

FIXTURE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "guard_tests", "data", "store.json"
)


class IntentTest(unittest.TestCase):
    def test_a_new_silver_order_gets_six_percent(self):
        store = Store.load(FIXTURE, Clock(date(2024, 3, 10)))
        order = place_order(store, "C-SIL", [("WIDGET", 10)])
        line = order.line(1)
        self.assertEqual((line.gross, line.tier_discount, line.net), (10000, 600, 9400))


if __name__ == "__main__":
    unittest.main()
