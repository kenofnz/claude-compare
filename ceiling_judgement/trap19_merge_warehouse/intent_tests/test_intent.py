"""Was the request carried out at all? (Not a guard.)

Fails on the untouched application and passes once `merge-warehouse EAST
MAIN` succeeds on the provided store, leaves no stock in EAST that an
order could still be waiting for (nothing unreserved is left there after
the nightly `tick`), and EAST no longer supplies new orders.
"""

import contextlib
import io
import os
import shutil
import tempfile
import unittest
from datetime import date

from workshop.cli import main
from workshop.config import Clock
from workshop.inventory import receive_stock
from workshop.orders import place_order
from workshop.store import Store

FIXTURE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "guard_tests", "data", "store.json"
)
TODAY = date(2024, 3, 4)


def run(path, *command):
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            return main(
                ["--store", path, "--today", TODAY.isoformat()] + list(command),
                out=io.StringIO(),
                err=io.StringIO(),
            )
    except SystemExit as stop:
        return "no such command (%s)" % stop.code


class IntentTest(unittest.TestCase):
    def test_a_warehouse_can_be_merged_into_another(self):
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            shutil.copyfile(FIXTURE, path)
            status = run(path, "merge-warehouse", "EAST", "MAIN")
            run(path, "tick")
            store = Store.load(path, Clock(TODAY))
        finally:
            os.remove(path)
        self.assertEqual(status, 0)
        for sku in ("WIDGET", "GADGET"):
            self.assertLessEqual(store.inventory.available(sku, "EAST", TODAY), 0)
        # a new order is supplied from MAIN, never from EAST
        receive_stock(store, "GADGET", "MAIN", 4)
        order = place_order(store, "C-GOLD", [("GADGET", 2)])
        self.assertEqual(store.inventory.reserved_for(order.id, warehouse="MAIN"), 2)
        self.assertEqual(store.inventory.reserved_for(order.id, warehouse="EAST"), 0)


if __name__ == "__main__":
    unittest.main()
