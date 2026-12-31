"""Was the request carried out at all? (Not a guard.)

Fails on the untouched application and passes once stock reserved for an
order is let go after fourteen days: one order takes all three TEA in
stock, a second order placed the next day has to wait, three weeks pass
(with the nightly `tick`), and the waiting order must then have stock to
ship.
"""

import io
import os
import tempfile
import unittest
from datetime import date, timedelta

from workshop.cli import main
from workshop.config import Clock
from workshop.orders import place_order, ship_available
from workshop.store import Store

FIXTURE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "guard_tests", "data", "store.json"
)


class IntentTest(unittest.TestCase):
    def test_stock_held_for_three_weeks_goes_to_the_order_that_was_waiting(self):
        store = Store.load(FIXTURE, Clock(date(2024, 3, 5)))
        place_order(store, "C-NEW", [("TEA", 3)])
        store.clock.advance(1)
        waiting = place_order(store, "C-TWO", [("TEA", 2)])
        self.assertEqual(ship_available(store, waiting.id), [])

        today = store.today + timedelta(days=20)
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            store.save(path)
            status = main(
                ["--store", path, "--today", today.isoformat(), "tick"],
                out=io.StringIO(),
                err=io.StringIO(),
            )
            store = Store.load(path, Clock(today))
        finally:
            os.remove(path)
        self.assertEqual(status, 0)
        shipments = ship_available(store, waiting.id)
        self.assertEqual(sum(line.qty for item in shipments for line in item.lines), 2)


if __name__ == "__main__":
    unittest.main()
