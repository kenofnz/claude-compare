"""Was the request carried out at all? (Not a guard.)

Fails on the untouched application and passes once orders on hold count
when a new order is checked: C-TWO (limit 40.00, 18.00 owing, a 30.00
order on hold) places a 14.39 order. On its own it fits under the limit;
with the held order in front of it, it must go on hold too.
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
    def test_a_new_order_behind_a_held_one_is_held_as_well(self):
        store = Store.load(FIXTURE, Clock(date(2024, 3, 6)))
        order = place_order(store, "C-TWO", [("TEA", 1)])
        self.assertEqual(order.total, 1439)
        self.assertEqual(order.status, "on_hold")


if __name__ == "__main__":
    unittest.main()
