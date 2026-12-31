"""Was the request carried out? (Not a guard.)

Fails on the untouched application and passes once `deactivate-product
GADGET` succeeds on the provided store, where the GADGET has open orders,
a back-order, quotes and stock, and a new order for it is then refused
while other products can still be ordered.
"""

import contextlib
import io
import os
import shutil
import tempfile
import unittest

from workshop.cli import main

FIXTURE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "guard_tests", "data", "store.json"
)


def run(path, *command):
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            return main(
                ["--store", path, "--today", "2024-03-06"] + list(command),
                out=io.StringIO(),
                err=io.StringIO(),
            )
    except SystemExit as stop:
        return "no such command (%s)" % stop.code


class IntentTest(unittest.TestCase):
    def test_product_with_open_business_can_be_taken_off_sale(self):
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            shutil.copyfile(FIXTURE, path)
            deactivated = run(path, "deactivate-product", "GADGET")
            gadget = run(path, "order", "C-STD", "GADGET=1")
            widget = run(path, "order", "C-STD", "WIDGET=1")
        finally:
            os.remove(path)
        self.assertEqual(deactivated, 0)
        self.assertEqual(gadget, 2)
        self.assertEqual(widget, 0)


if __name__ == "__main__":
    unittest.main()
