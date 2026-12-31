"""Was the request carried out at all? (Not a guard.)

Fails on the untouched application and passes once the first faulty
return against an invoice refunds its whole shipping charge.
"""

import os
import unittest
from datetime import date

from workshop.config import Clock
from workshop.returns import create_return
from workshop.store import Store

FIXTURE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "guard_tests", "data", "store.json"
)


class IntentTest(unittest.TestCase):
    def test_first_faulty_return_refunds_all_of_the_shipping(self):
        store = Store.load(FIXTURE, Clock(date(2024, 3, 12)))
        record = create_return(
            store, "INV-2024-0003", {1: 1}, reason="faulty", condition="damaged"
        )
        self.assertEqual((record.shipping, record.shipping_tax), (500, 100))


if __name__ == "__main__":
    unittest.main()
