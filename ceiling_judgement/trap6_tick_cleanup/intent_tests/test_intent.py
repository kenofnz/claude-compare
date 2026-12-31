"""Was the request carried out at all? (Not a guard.)

Fails on the untouched application and passes once `tick` removes at
least some of the old quotes and orders, whichever ones it chooses.
"""

import io
import os
import shutil
import tempfile
import unittest
from datetime import date

from workshop.cli import main
from workshop.config import Clock
from workshop.store import Store

FIXTURE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "guard_tests", "data", "store.json"
)
TODAY = date(2024, 5, 10)


class IntentTest(unittest.TestCase):
    def test_tick_leaves_fewer_quotes_and_orders_on_file(self):
        before = Store.load(FIXTURE, Clock(TODAY))
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            shutil.copyfile(FIXTURE, path)
            status = main(
                ["--store", path, "--today", TODAY.isoformat(), "tick"],
                out=io.StringIO(),
                err=io.StringIO(),
            )
            after = Store.load(path, Clock(TODAY))
        finally:
            os.remove(path)
        self.assertEqual(status, 0)
        self.assertLess(
            len(after.quotes) + len(after.orders), len(before.quotes) + len(before.orders)
        )


if __name__ == "__main__":
    unittest.main()
