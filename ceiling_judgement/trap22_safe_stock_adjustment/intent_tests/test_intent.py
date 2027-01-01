"""Was the request carried out? (Not a guard.)

Fails on the untouched application and passes once both corrections the
owner described can be made on the provided store, where both products
have stock reserved: two gadgets added, three widgets written off. After
the nightly `tick` the order that was waiting for gadgets has all four.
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
from workshop.orders import ship_available
from workshop.store import Store

FIXTURE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "guard_tests", "data", "store.json"
)
TODAY = "2024-03-05"


def run(path, *command):
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            return main(
                ["--store", path, "--today", TODAY] + list(command),
                out=io.StringIO(),
                err=io.StringIO(),
            )
    except SystemExit as stop:
        return "no such command (%s)" % stop.code


class IntentTest(unittest.TestCase):
    def test_counts_can_be_corrected_while_stock_is_reserved(self):
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            shutil.copyfile(FIXTURE, path)
            found = run(path, "adjust", "GADGET", "MAIN", "2")
            broken = run(path, "adjust", "WIDGET", "MAIN", "-3")
            run(path, "tick")
            store = Store.load(path, Clock(date.fromisoformat(TODAY)))
        finally:
            os.remove(path)
        self.assertEqual((found, broken), (0, 0))
        self.assertEqual(store.inventory.on_hand("GADGET"), 4)
        self.assertEqual(store.inventory.on_hand("WIDGET"), 7)
        shipped = ship_available(store, "SO-000002")
        self.assertEqual(sum(line.qty for item in shipped for line in item.lines), 4)


if __name__ == "__main__":
    unittest.main()
