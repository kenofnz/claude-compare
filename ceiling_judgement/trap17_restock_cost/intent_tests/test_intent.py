"""Was the request carried out at all? (Not a guard.)

Fails on the untouched application and passes once resalable returned
stock goes back onto the shelf at the product's standard cost: a widget
that shipped at 5.20 is returned, the nightly `tick` runs, and stock value
must then be 4.00 higher than before the return.
"""

import io
import os
import tempfile
import unittest
from datetime import date

from workshop.cli import main
from workshop.config import Clock
from workshop.reports import stock_valuation
from workshop.returns import create_return
from workshop.store import Store

FIXTURE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "guard_tests", "data", "store.json"
)


class IntentTest(unittest.TestCase):
    def test_returned_stock_goes_back_at_the_standard_cost(self):
        store = Store.load(FIXTURE, Clock(date(2024, 3, 10)))
        before = stock_valuation(store)["total"]
        create_return(store, "INV-2024-0003", {1: 1})
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            store.save(path)
            status = main(
                ["--store", path, "--today", "2024-03-11", "tick"],
                out=io.StringIO(),
                err=io.StringIO(),
            )
            store = Store.load(path, Clock(date(2024, 3, 11)))
        finally:
            os.remove(path)
        self.assertEqual(status, 0)
        self.assertEqual(stock_valuation(store)["total"] - before, 400)


if __name__ == "__main__":
    unittest.main()
