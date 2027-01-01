"""Was the request carried out at all? (Not a guard.)

Fails on the untouched application and passes once `reduce-order
SO-000001 1 6` succeeds on the provided store and the order then ships six
units and is finished.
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
from workshop.store import Store

FIXTURE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "guard_tests", "data", "store.json"
)
TODAY = "2024-03-05"


def run(path, *command):
    out = io.StringIO()
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            status = main(
                ["--store", path, "--today", TODAY] + list(command),
                out=out,
                err=io.StringIO(),
            )
    except SystemExit as stop:
        return "no such command (%s)" % stop.code, ""
    return status, out.getvalue()


class IntentTest(unittest.TestCase):
    def test_an_order_line_can_be_brought_down(self):
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            shutil.copyfile(FIXTURE, path)
            reduced, _ = run(path, "reduce-order", "SO-000001", "1", "6")
            run(path, "tick")
            shipped, printed = run(path, "ship", "SO-000001")
            store = Store.load(path, Clock(date.fromisoformat(TODAY)))
        finally:
            os.remove(path)
        self.assertEqual(reduced, 0)
        self.assertEqual(shipped, 0)
        self.assertIn(" 6 units ", printed)
        self.assertEqual(store.order("SO-000001").status, "shipped")


if __name__ == "__main__":
    unittest.main()
