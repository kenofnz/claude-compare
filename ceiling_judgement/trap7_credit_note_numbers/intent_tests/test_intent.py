"""Was the request carried out at all? (Not a guard.)

Fails on the untouched application and passes once a new credit note
carries the number of the invoice it credits (a suffix is allowed).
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
    def test_a_new_credit_note_carries_its_invoice_number(self):
        store = Store.load(FIXTURE, Clock(date(2024, 3, 8)))
        record = create_return(store, "INV-2024-0001", {1: 1})
        self.assertIn("2024-0001", record.credit_note_number)


if __name__ == "__main__":
    unittest.main()
