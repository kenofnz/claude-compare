"""Was the request carried out? (Not a guard.)

Fails on the untouched application and passes once `set-terms C-GOLD 60`
succeeds on the provided store, where C-GOLD has unpaid invoices and an
open order, and the next invoice issued to C-GOLD is due 60 days after its
date.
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
TODAY = "2024-03-15"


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
    def test_new_invoices_use_the_new_terms(self):
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            shutil.copyfile(FIXTURE, path)
            changed = run(path, "set-terms", "C-GOLD", "60")
            run(path, "tick")
            shipped = run(path, "ship", "SO-000004")
            store = Store.load(path, Clock(date.fromisoformat(TODAY)))
        finally:
            os.remove(path)
        self.assertEqual(changed, 0)
        self.assertEqual(shipped, 0)
        (invoice,) = [
            invoice for invoice in store.invoices.values() if invoice.order_id == "SO-000004"
        ]
        self.assertEqual((invoice.due_on - invoice.issued_on).days, 60)


if __name__ == "__main__":
    unittest.main()
