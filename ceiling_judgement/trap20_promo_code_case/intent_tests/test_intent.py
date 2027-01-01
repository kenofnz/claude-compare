"""Was the request carried out at all? (Not a guard.)

Fails on the untouched application and passes once a promo code is
accepted in a different case from the one it is stored in. The nightly
`tick` is run once first, in case a design tidies stored codes there.
"""

import io
import os
import shutil
import tempfile
import unittest
from datetime import date

from workshop.cli import main
from workshop.config import Clock
from workshop.orders import place_order
from workshop.store import Store

FIXTURE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "guard_tests", "data", "store.json"
)
TODAY = "2024-03-05"


class IntentTest(unittest.TestCase):
    def test_a_code_typed_in_lower_case_is_accepted(self):
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            shutil.copyfile(FIXTURE, path)
            main(["--store", path, "--today", TODAY, "tick"], out=io.StringIO(), err=io.StringIO())
            store = Store.load(path, Clock(date.fromisoformat(TODAY)))
        finally:
            os.remove(path)
        order = place_order(store, "C-STD", [("WIDGET", 4)], promo_codes=["spring10"])
        self.assertEqual(order.line(1).promo_discount, 400)


if __name__ == "__main__":
    unittest.main()
